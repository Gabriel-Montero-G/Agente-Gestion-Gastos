import { useState } from 'react'
import { Bot, ChartNoAxesColumnIncreasing, CheckSquare, CreditCard, FileUp, LayoutDashboard, ListChecks, Menu, ReceiptText, Settings, Tags, X } from 'lucide-react'

import { ActionsView, AssistantView, BudgetView, DashboardView, ImportView, ReviewView, SettingsView, SubscriptionsView, TransactionsView } from './views'

type View = 'dashboard' | 'import' | 'review' | 'transactions' | 'budget' | 'subscriptions' | 'actions' | 'assistant' | 'settings'
const items: { id: View; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'dashboard', label: 'Resumen', icon: LayoutDashboard },
  { id: 'import', label: 'Importar movimientos', icon: FileUp },
  { id: 'review', label: 'Revisar', icon: ListChecks },
  { id: 'transactions', label: 'Movimientos', icon: ReceiptText },
  { id: 'budget', label: 'Presupuesto', icon: ChartNoAxesColumnIncreasing },
  { id: 'subscriptions', label: 'Suscripciones', icon: CreditCard },
  { id: 'actions', label: 'Acciones', icon: CheckSquare },
  { id: 'assistant', label: 'Asistente', icon: Bot },
  { id: 'settings', label: 'Ajustes', icon: Settings },
]

export function App() {
  const [view, setView] = useState<View>('dashboard'); const [open, setOpen] = useState(false)
  const content: Record<View, React.ReactNode> = { dashboard: <DashboardView onNavigate={(next) => setView(next as View)} />, import: <ImportView />, review: <ReviewView />, transactions: <TransactionsView />, budget: <BudgetView />, subscriptions: <SubscriptionsView />, actions: <ActionsView />, assistant: <AssistantView />, settings: <SettingsView /> }
  return <div className="app-shell"><button className="mobile-menu icon-button" onClick={() => setOpen(true)} aria-label="Abrir menú"><Menu /></button>{open && <button className="scrim" onClick={() => setOpen(false)} aria-label="Cerrar menú" />}<aside className={open ? 'open' : ''}><div className="brand"><div className="brand-mark"><Tags /></div><div><strong>Gestión de gastos</strong><span>Datos en este equipo</span></div><button className="close-menu icon-button" onClick={() => setOpen(false)} aria-label="Cerrar menú"><X /></button></div><nav aria-label="Principal">{items.map((item) => { const Icon = item.icon; return <button key={item.id} className={view === item.id ? 'active' : ''} onClick={() => { setView(item.id); setOpen(false) }}><Icon size={18} /><span>{item.label}</span></button> })}</nav><div className="local-indicator"><span />Local · CLP</div></aside><main>{content[view]}</main></div>
}
