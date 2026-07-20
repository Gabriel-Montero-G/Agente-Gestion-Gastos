import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, ArrowRight, Plus, ReceiptText, Send, Sparkles } from 'lucide-react'
import { FormEvent, lazy, ReactNode, Suspense, useState } from 'react'

import { buildSlices } from './categoryPalette'
import { api, clp, json } from './api/client'
import type { Account, ActionItem, Category, Dashboard, ReviewQueue, Subscription, Transaction } from './types'

const currentMonth = new Date().toISOString().slice(0, 7)
const CategoryDonut = lazy(() => import('./CategoryDonut'))
const MONTH_NAMES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']

function monthLabel(month: string): string {
  const [year, index] = month.split('-')
  return `${MONTH_NAMES[Number(index) - 1] ?? month} ${year}`
}

function daysRemaining(month: string): number {
  const now = new Date()
  if (now.toISOString().slice(0, 7) !== month) return 0
  const [year, index] = month.split('-').map(Number)
  return new Date(year, index, 0).getDate() - now.getDate()
}

type ChatMessage = { role: 'user' | 'assistant'; content: string }

function useAssistantChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [error, setError] = useState<string | null>(null)
  const mutation = useMutation({
    mutationFn: (question: string) => api<{ answer_markdown: string; disclaimer: string | null }>('/api/assistant/query', json('POST', { question, messages })),
    onSuccess: (answer, question) => { setMessages((current) => [...current, { role: 'user', content: question }, { role: 'assistant', content: answer.answer_markdown + (answer.disclaimer ? `\n${answer.disclaimer}` : '') }]); setError(null) },
    onError: (reason) => setError(reason instanceof Error && reason.message === 'PROVIDER_NOT_CONFIGURED' ? 'Configura LLM_API_KEY en el entorno para habilitar el asistente.' : 'El proveedor no está disponible. Tus cálculos locales siguen funcionando.'),
  })
  return { messages, error, mutation }
}

function Empty({ children }: { children: string }) {
  return <div className="empty">{children}</div>
}

function ErrorNotice({ error }: { error: Error | null }) {
  return error ? <div className="notice error">No fue posible cargar: {error.message}</div> : null
}

type Insight = { id: string; tone: 'good' | 'warning' | 'info'; text: ReactNode; action?: { label: string; view: string } }

function deriveInsights(data: Dashboard, actions: ActionItem[], month: string): Insight[] {
  const insights: Insight[] = []
  const budgetTotal = data.budget.total_limit_clp
  if (budgetTotal > 0) {
    const delta = budgetTotal - data.spent_clp
    const days = daysRemaining(month)
    const under = delta >= 0
    const pace = data.projected_clp === null ? '' : ` A este ritmo cerrarás en ${clp(data.projected_clp)}.`
    insights.push({
      id: 'budget',
      tone: under ? 'good' : 'warning',
      text: <>Vas <strong>{clp(Math.abs(delta))}</strong> {under ? 'por debajo' : 'por encima'} del presupuesto{days > 0 ? ` con ${days} días restantes.` : '.'}{pace}</>,
    })
  }
  const pending = actions.filter((item) => item.status === 'pending')
  const recurring = pending.filter((item) => item.saving_type === 'recurring')
  if (recurring.length) {
    const saving = recurring.reduce((sum, item) => sum + (item.saving_amount_clp ?? 0), 0)
    insights.push({
      id: 'subs',
      tone: 'warning',
      text: <>{recurring.length} {recurring.length === 1 ? 'servicio con ahorro recurrente' : 'servicios con ahorro recurrente'} estimado de <strong>{clp(saving)}/mes</strong>.</>,
      action: { label: 'Revisar acciones', view: 'actions' },
    })
  } else if (pending.length) {
    insights.push({ id: 'pending', tone: 'info', text: <>{pending.length} {pending.length === 1 ? 'acción pendiente' : 'acciones pendientes'} por revisar.</>, action: { label: 'Ver acciones', view: 'actions' } })
  }
  const growth = data.comparison?.contributions.filter((item) => item.delta_clp > 0).sort((a, b) => b.delta_clp - a.delta_clp)[0]
  if (growth) {
    insights.push({ id: 'growth', tone: 'info', text: <>El gasto en <strong>{growth.category}</strong> subió <strong>{clp(growth.delta_clp)}</strong> frente al mes anterior.</> })
  }
  return insights.slice(0, 3)
}

const SUGGESTED = ['¿Cuánto puedo gastar hoy?', '¿Por qué gasté más este mes?', 'Resume mis suscripciones']

function AssistantRail({ month, insights, onNavigate }: { month: string; insights: Insight[]; onNavigate?: (view: string) => void }) {
  const { messages, error, mutation } = useAssistantChat()
  function ask(question: string) { if (question.trim()) mutation.mutate(question.trim()) }
  function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); const form = event.currentTarget; ask(String(new FormData(form).get('question') ?? '')); form.reset() }
  return (
    <div className="assistant-rail" role="complementary" aria-label="Asistente">
      <div className="rail-header"><div className="rail-avatar"><Sparkles size={18} /></div><div><strong>Asistente</strong><span className="rail-status">Analizando {monthLabel(month)}</span></div></div>
      <div className="rail-body">
        {insights.map((insight) => (
          <div key={insight.id} className={`insight-card ${insight.tone}`}>
            {insight.tone === 'warning' && <span className="insight-flag"><AlertTriangle size={14} /></span>}
            <p>{insight.text}</p>
            {insight.action && <button type="button" className="insight-action" onClick={() => onNavigate?.(insight.action!.view)}>{insight.action.label}</button>}
          </div>
        ))}
        {messages.map((item, index) => <div key={index} className={`message ${item.role}`}>{item.content}</div>)}
        {mutation.isPending && <div className="message assistant typing">Pensando…</div>}
        {error && <div className="notice warning">{error}</div>}
      </div>
      <div className="chip-row">{SUGGESTED.map((chip) => <button key={chip} type="button" className="chip" onClick={() => ask(chip)} disabled={mutation.isPending}>{chip}</button>)}</div>
      <form className="rail-form" onSubmit={submit}>
        <label className="sr-only" htmlFor="rail-question">Pregunta al asistente</label>
        <input id="rail-question" name="question" placeholder="Pregunta sobre tus gastos…" autoComplete="off" required />
        <button className="primary icon-send" type="submit" disabled={mutation.isPending} aria-label="Enviar"><Send size={16} /></button>
      </form>
    </div>
  )
}

export function DashboardView({ onNavigate }: { onNavigate?: (view: string) => void }) {
  const [month, setMonth] = useState(currentMonth)
  const previous = `${month.slice(0, 5)}${String(Math.max(Number(month.slice(5)) - 1, 1)).padStart(2, '0')}`
  const query = useQuery({ queryKey: ['dashboard', month], queryFn: () => api<Dashboard>(`/api/dashboard/${month}?compare_to=${previous}`) })
  const recent = useQuery({ queryKey: ['recent', month], queryFn: () => api<{ items: Transaction[] }>(`/api/transactions?month=${month}&limit=5`) })
  const actions = useQuery({ queryKey: ['actions'], queryFn: () => api<ActionItem[]>('/api/actions') })
  const data = query.data
  const slices = data ? buildSlices(data.categories) : []
  const budgetTotal = data?.budget.total_limit_clp ?? 0
  const insights = data ? deriveInsights(data, actions.data ?? [], month) : []
  return (
    <section className="summary-page">
      <header className="page-header">
        <div><p className="eyebrow">Finanzas personales</p><h1>Resumen mensual</h1></div>
        <div className="header-actions">
          <label className="month-picker">Período<input type="month" value={month} onChange={(event) => setMonth(event.target.value)} /></label>
          <button className="primary" type="button" onClick={() => onNavigate?.('import')}><Plus size={16} /> Movimiento</button>
        </div>
      </header>
      <ErrorNotice error={query.error} />
      {query.isLoading && <div className="loading">Calculando resumen…</div>}
      {data && (
        <div className="summary-layout">
          <div className="summary-main">
            {data.stale && <div className="notice warning">Los datos tienen más de 7 días. Importa movimientos para actualizar la proyección.</div>}
            <div className="kpi-grid">
              <article className="kpi"><span>Gastos</span><strong>{clp(data.spent_clp)}</strong><small>{(data.consumed_bp / 100).toFixed(0)}% del presupuesto</small></article>
              <article className="kpi positive"><span>Ingresos</span><strong>{clp(data.income_clp)}</strong><small>Movimientos del período</small></article>
              <article className="kpi"><span>Disponible</span><strong>{clp(data.available_clp)}</strong><small>Sin rollover</small></article>
              <article className="kpi forecast"><span>Proyección</span><strong>{data.projected_clp === null ? 'Sin datos' : clp(data.projected_clp)}</strong><small>Al cierre del mes</small></article>
            </div>
            <div className="panel">
              <div className="panel-heading"><div><h2>Presupuesto del mes</h2><p>Distribución del gasto sobre el límite</p></div>
                {budgetTotal > 0 && <div className="budget-figure"><strong>{clp(data.spent_clp)}</strong><span>de {clp(budgetTotal)} · quedan {clp(Math.max(budgetTotal - data.spent_clp, 0))}</span></div>}
              </div>
              {budgetTotal > 0 ? <>
                <div className="budget-bar">{slices.map((slice) => { const width = Math.min((slice.spent_clp / budgetTotal) * 100, 100); return width > 0 ? <span key={slice.category} style={{ width: `${width}%`, background: slice.color }} title={`${slice.category}: ${clp(slice.spent_clp)}`} /> : null })}</div>
                <ul className="budget-legend">{slices.map((slice) => <li key={slice.category}><span className="dot" style={{ background: slice.color }} /><span className="legend-name">{slice.category}</span><strong>{clp(slice.spent_clp)}</strong></li>)}</ul>
              </> : <Empty>Define un presupuesto mensual para ver la distribución.</Empty>}
            </div>
            <div className="panel">
              <div className="panel-heading"><div><h2>Gasto por categoría</h2><p>Datos hasta {data.data_through ?? 'sin movimientos'}</p></div></div>
              {slices.length ? <Suspense fallback={<div className="loading">Preparando gráfico…</div>}><CategoryDonut slices={slices} /></Suspense> : <Empty>Aún no hay gastos para este período.</Empty>}
            </div>
            <div className="panel">
              <div className="panel-heading"><div><h2>Movimientos recientes</h2><p>Últimas cargas de {monthLabel(month)}</p></div><button type="button" className="link-button" onClick={() => onNavigate?.('transactions')}>Ver todos <ArrowRight size={14} /></button></div>
              {recent.data?.items?.length ? <ul className="recent-list">{recent.data.items.map((item) => <li key={item.id} className="recent-item"><span className="recent-icon"><ReceiptText size={16} /></span><div className="recent-info"><strong>{item.description ?? item.original_description}</strong><span>{item.date}</span></div><span className={`number ${item.direction === 'income' ? 'positive-text' : ''}`}>{item.direction === 'income' ? '+' : '-'}{clp(item.amount_clp)}</span></li>)}</ul> : <Empty>Aún no hay movimientos en este período.</Empty>}
            </div>
          </div>
          <AssistantRail month={month} insights={insights} onNavigate={onNavigate} />
        </div>
      )}
    </section>
  )
}

type Preview = { import_session_id: string; preview: Transaction[]; errors: { source_row: number; code: string; message: string }[]; counts: { valid: number; invalid: number; exact_duplicates: number } }

export function ImportView() {
  const accounts = useQuery({ queryKey: ['accounts'], queryFn: () => api<Account[]>('/api/accounts') })
  const [preview, setPreview] = useState<Preview | null>(null)
  const [result, setResult] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  async function validate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(null); setResult(null)
    const form = new FormData(event.currentTarget)
    form.set('mapping_json', JSON.stringify({ date: form.get('date_column'), description: form.get('description_column'), amount: form.get('amount_column') }))
    try { setPreview(await api<Preview>('/api/imports/validate', { method: 'POST', body: form })) } catch (reason) { setError(reason instanceof Error ? reason.message : 'IMPORT_FAILED') }
  }
  async function commit() {
    if (!preview) return
    try { const response = await api<{ imported: number; excluded: number; rejected: number }>(`/api/imports/${preview.import_session_id}/commit`, { method: 'POST' }); setResult(`${response.imported} importados, ${response.excluded} duplicados excluidos y ${response.rejected} rechazados.`); setPreview(null) } catch (reason) { setError(reason instanceof Error ? reason.message : 'IMPORT_FAILED') }
  }
  return <section><header className="page-header"><div><p className="eyebrow">Carga semanal</p><h1>Importar movimientos</h1></div></header>
    <div className="panel form-panel"><form onSubmit={validate} className="form-grid">
      <label>Cuenta<select name="account_id" required defaultValue=""><option value="" disabled>Selecciona una cuenta</option>{accounts.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label>Archivo bancario<input aria-label="Archivo bancario" name="file" type="file" accept=".csv,.xlsx" required /></label>
      <label>Columna fecha<input name="date_column" defaultValue="Fecha" required /></label><label>Columna descripción<input name="description_column" defaultValue="Descripcion" required /></label><label>Columna monto<input name="amount_column" defaultValue="Monto" required /></label>
      <label>Formato de fecha<select name="date_format" defaultValue="%d-%m-%Y"><option value="%d-%m-%Y">DD-MM-AAAA</option><option value="%d/%m/%Y">DD/MM/AAAA</option><option value="%Y-%m-%d">AAAA-MM-DD</option></select></label>
      <label className="check"><input type="checkbox" name="save_profile" value="true" /> Recordar este formato</label><button className="primary" type="submit">Validar archivo</button>
    </form></div>
    {error && <div className="notice error">{error}</div>}{result && <div className="notice success">{result}</div>}
    {preview && <div className="panel"><div className="panel-heading"><div><h2>Vista previa</h2><p>{preview.counts.valid} válidos · {preview.counts.invalid} con error · {preview.counts.exact_duplicates} duplicados exactos</p></div><button className="primary" onClick={commit}>Confirmar importación</button></div><TransactionTable items={preview.preview} /></div>}
  </section>
}

function TransactionTable({ items }: { items: Transaction[] }) {
  if (!items.length) return <Empty>No hay movimientos para mostrar.</Empty>
  return <div className="table-wrap"><table><thead><tr><th>Fecha</th><th>Descripción</th><th>Categoría</th><th>Estado</th><th className="number">Monto</th></tr></thead><tbody>{items.map((item) => <tr key={item.id ?? `${item.date}-${item.description}`}><td>{item.date}</td><td>{item.description ?? item.original_description}</td><td>{item.category_id ?? 'Por revisar'}</td><td><span className={`status ${item.status}`}>{item.status}</span></td><td className={`number ${item.direction === 'income' ? 'positive-text' : ''}`}>{item.direction === 'income' ? '+' : '-'}{clp(item.amount_clp)}</td></tr>)}</tbody></table></div>
}

export function ReviewView() {
  const queryClient = useQueryClient(); const queue = useQuery({ queryKey: ['review'], queryFn: () => api<ReviewQueue>('/api/review') }); const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/api/categories') })
  const decide = useMutation({ mutationFn: ({ path, version, decision }: { path: string; version: number; decision: string }) => api(path, json('POST', { decision, expected_version: version })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['review'] }) })
  const classify = useMutation({ mutationFn: ({ id, category, version }: { id: string; category: string; version: number }) => api(`/api/transactions/${id}`, json('PATCH', { category_id: category, expected_version: version, create_rule: true })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['review'] }) })
  const data = queue.data
  return <section><header className="page-header"><div><p className="eyebrow">Excepciones</p><h1>Bandeja de revisión</h1></div><span className="count-badge">{data ? data.transactions.length + data.duplicate_candidates.length + data.transfer_candidates.length + data.subscription_candidates.length : 0}</span></header><ErrorNotice error={queue.error} />
    {data && !data.transactions.length && !data.duplicate_candidates.length && !data.transfer_candidates.length && !data.subscription_candidates.length && <Empty>No hay elementos pendientes. Todo está al día.</Empty>}
    {data?.transactions.map((item) => <article className="review-row" key={item.id}><div><strong>{item.description}</strong><span>{item.date} · {clp(item.amount_clp)} · confianza {(item.confidence_bp / 100).toFixed(0)}%</span></div><select aria-label={`Categoría para ${item.description}`} defaultValue="" onChange={(event) => event.target.value && classify.mutate({ id: item.id, category: event.target.value, version: item.version })}><option value="" disabled>Elegir categoría</option>{categories.data?.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></article>)}
    {data?.duplicate_candidates.map((item) => <DecisionRow key={item.id} title="Posible cobro duplicado" detail="Dos movimientos coinciden en comercio, monto y fecha cercana." onConfirm={() => decide.mutate({ path: `/api/duplicates/${item.id}/decision`, version: item.version, decision: 'confirm' })} onDiscard={() => decide.mutate({ path: `/api/duplicates/${item.id}/decision`, version: item.version, decision: 'discard' })} />)}
    {data?.transfer_candidates.map((item) => <DecisionRow key={item.id} title="Posible transferencia" detail="El débito y el abono coinciden entre cuentas." onConfirm={() => decide.mutate({ path: `/api/transfers/${item.id}/decision`, version: item.version, decision: 'confirm' })} onDiscard={() => decide.mutate({ path: `/api/transfers/${item.id}/decision`, version: item.version, decision: 'discard' })} />)}
    {data?.subscription_candidates.map((item) => <DecisionRow key={item.id} title={item.merchant_key} detail={`${item.cadence} · ${clp(item.expected_amount_clp)}`} onConfirm={() => decide.mutate({ path: `/api/subscriptions/${item.id}/decision`, version: item.version, decision: 'confirm' })} onDiscard={() => decide.mutate({ path: `/api/subscriptions/${item.id}/decision`, version: item.version, decision: 'discard' })} />)}
  </section>
}

function DecisionRow({ title, detail, onConfirm, onDiscard }: { title: string; detail: string; onConfirm: () => void; onDiscard: () => void }) { return <article className="review-row"><div><strong>{title}</strong><span>{detail}</span></div><div className="actions"><button className="secondary" onClick={onDiscard}>Descartar</button><button className="primary" onClick={onConfirm}>Confirmar</button></div></article> }

export function TransactionsView() {
  const [month, setMonth] = useState(currentMonth); const query = useQuery({ queryKey: ['transactions', month], queryFn: () => api<{ items: Transaction[]; total: number }>(`/api/transactions?month=${month}`) })
  return <section><header className="page-header"><div><p className="eyebrow">Historial local</p><h1>Movimientos</h1></div><input type="month" value={month} onChange={(event) => setMonth(event.target.value)} /></header><ErrorNotice error={query.error} /><div className="panel"><div className="panel-heading"><h2>{query.data?.total ?? 0} movimientos</h2></div><TransactionTable items={query.data?.items ?? []} /></div></section>
}

export function BudgetView() {
  const queryClient = useQueryClient(); const [month, setMonth] = useState(currentMonth); const dashboard = useQuery({ queryKey: ['dashboard', month], queryFn: () => api<Dashboard>(`/api/dashboard/${month}`) }); const mutation = useMutation({ mutationFn: (limit: number) => api(`/api/budgets/${month}`, json('PUT', { total_limit_clp: limit, category_limits: [] })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['dashboard', month] }) })
  function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); mutation.mutate(Number(new FormData(event.currentTarget).get('limit'))) }
  return <section><header className="page-header"><div><p className="eyebrow">Límites mensuales</p><h1>Presupuesto</h1></div><input type="month" value={month} onChange={(event) => setMonth(event.target.value)} /></header><div className="panel form-panel"><form onSubmit={submit} className="inline-form"><label>Presupuesto total CLP<input name="limit" type="number" min="0" defaultValue={dashboard.data?.budget.total_limit_clp ?? 0} key={dashboard.data?.budget.total_limit_clp} /></label><button className="primary" type="submit">Guardar presupuesto</button></form>{mutation.isSuccess && <p className="success-text">Presupuesto actualizado.</p>}</div></section>
}

export function SubscriptionsView() {
  const queryClient = useQueryClient(); const query = useQuery({ queryKey: ['subscriptions'], queryFn: () => api<Subscription[]>('/api/subscriptions') }); const mutation = useMutation({ mutationFn: ({ item, decision }: { item: Subscription; decision: string }) => api(`/api/subscriptions/${item.id}/decision`, json('POST', { decision, expected_version: item.version })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['subscriptions'] }) })
  return <section><header className="page-header"><div><p className="eyebrow">Cobros recurrentes</p><h1>Suscripciones</h1></div></header>{query.data?.length ? <div className="item-list">{query.data.map((item) => <article className="list-item" key={item.id}><div><strong>{item.merchant_key}</strong><span>{item.cadence} · próxima revisión {item.next_review_at?.slice(0, 10) ?? 'pendiente'}</span></div><div className="item-amount"><strong>{clp(item.expected_amount_clp)}</strong><span className={`status ${item.status}`}>{item.status}</span></div><div className="actions"><button className="secondary" onClick={() => mutation.mutate({ item, decision: 'used' })}>Aún la uso</button><button className="danger" onClick={() => mutation.mutate({ item, decision: 'unused' })}>Ya no la uso</button></div></article>)}</div> : <Empty>Se necesitan al menos tres cobros compatibles para detectar una suscripción.</Empty>}</section>
}

export function ActionsView() {
  const queryClient = useQueryClient(); const query = useQuery({ queryKey: ['actions'], queryFn: () => api<ActionItem[]>('/api/actions') }); const mutation = useMutation({ mutationFn: ({ item, status }: { item: ActionItem; status: string }) => api(`/api/actions/${item.id}`, json('PATCH', { status, expected_version: item.version, snoozed_until: status === 'snoozed' ? new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10) : null })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['actions'] }) })
  return <section><header className="page-header"><div><p className="eyebrow">Seguimiento personal</p><h1>Acciones pendientes</h1></div></header>{query.data?.length ? <div className="item-list">{query.data.map((item) => <article className="list-item" key={item.id}><div><strong>{item.title}</strong><span>{item.reason_code}</span></div><div className="item-amount"><strong>{item.saving_amount_clp ? clp(item.saving_amount_clp) : 'Sin monto'}</strong><span className={`status ${item.status}`}>{item.status}</span></div>{item.status === 'pending' && <div className="actions"><button className="secondary" onClick={() => mutation.mutate({ item, status: 'snoozed' })}>Posponer</button><button className="primary" onClick={() => mutation.mutate({ item, status: 'resolved' })}>Resolver</button></div>}</article>)}</div> : <Empty>No hay acciones pendientes.</Empty>}</section>
}

export function AssistantView() {
  const { messages, error, mutation } = useAssistantChat()
  function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); const form = event.currentTarget; const question = String(new FormData(form).get('question') ?? '').trim(); if (question) { mutation.mutate(question); form.reset() } }
  return <section className="assistant-page"><header className="page-header"><div><p className="eyebrow">Explicaciones privadas</p><h1>Asistente</h1></div></header><div className="chat" aria-live="polite">{messages.length ? messages.map((item, index) => <div key={index} className={`message ${item.role}`}>{item.content}</div>) : <Empty>Pregunta por variaciones, categorías o presupuesto. El chat no se guarda.</Empty>}</div>{error && <div className="notice warning">{error}</div>}<form className="chat-form" onSubmit={submit}><label className="sr-only" htmlFor="question">Pregunta</label><textarea id="question" name="question" placeholder="¿Por qué gasté más este mes?" required /><button className="primary" type="submit" disabled={mutation.isPending}>Enviar</button></form></section>
}

export function SettingsView() {
  const queryClient = useQueryClient(); const accounts = useQuery({ queryKey: ['accounts'], queryFn: () => api<Account[]>('/api/accounts') }); const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/api/categories') }); const settings = useQuery({ queryKey: ['settings'], queryFn: () => api<Record<string, string | number>>('/api/settings') }); const createAccount = useMutation({ mutationFn: (form: FormData) => api('/api/accounts', json('POST', { name: form.get('name'), type: form.get('type') })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['accounts'] }) }); const createCategory = useMutation({ mutationFn: (name: string) => api('/api/categories', json('POST', { name })), onSuccess: () => queryClient.invalidateQueries({ queryKey: ['categories'] }) });
  return <section><header className="page-header"><div><p className="eyebrow">Configuración local</p><h1>Ajustes</h1></div></header><div className="settings-grid"><div className="panel"><h2>Cuentas</h2><ul className="simple-list">{accounts.data?.map((item) => <li key={item.id}><span>{item.name}</span><small>{item.type}</small></li>)}</ul><form className="stack-form" onSubmit={(event) => { event.preventDefault(); createAccount.mutate(new FormData(event.currentTarget)); event.currentTarget.reset() }}><label>Nombre<input name="name" required /></label><label>Tipo<select name="type"><option value="checking">Cuenta corriente</option><option value="savings">Ahorro</option><option value="credit_card">Tarjeta de crédito</option><option value="other">Otra</option></select></label><button className="primary" type="submit">Agregar cuenta</button></form></div><div className="panel"><h2>Categorías</h2><ul className="simple-list compact">{categories.data?.map((item) => <li key={item.id}>{item.name}</li>)}</ul><form className="inline-form" onSubmit={(event) => { event.preventDefault(); const form = event.currentTarget; createCategory.mutate(String(new FormData(form).get('category'))); form.reset() }}><label>Nueva categoría<input name="category" required /></label><button className="primary" type="submit">Agregar</button></form></div><div className="panel"><h2>Proveedor LLM</h2><dl className="definition-list"><div><dt>Proveedor</dt><dd>{settings.data?.provider_name ?? 'compatible'}</dd></div><div><dt>Modelo</dt><dd>{settings.data?.model ?? 'configurable'}</dd></div><div><dt>API</dt><dd>{settings.data?.api_mode ?? 'chat_completions'}</dd></div></dl><p className="muted">La clave se lee únicamente desde LLM_API_KEY y nunca se muestra aquí.</p></div></div></section>
}
