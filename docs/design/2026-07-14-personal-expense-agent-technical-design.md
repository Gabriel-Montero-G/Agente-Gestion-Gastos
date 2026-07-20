# Diseño técnico: Agente personal para administrar gastos

**Estado:** Propuesto, listo para revisión técnica  
**Fecha:** 2026-07-14  
**Especificación fuente:** `docs/specs/2026-07-14-personal-expense-agent-spec.md`  
**Alcance:** MVP local, individual y multiplataforma

## 1. Preguntas necesarias para construir el plan técnico

No hay preguntas bloqueantes. El diseño continúa usando las recomendaciones siguientes como supuestos explícitos y reversibles.

| # | Pregunta | Por qué importa | Recomendación por defecto | Clasificación |
|---|---|---|---|---|
| Q-01 | ¿Qué versiones base se usarán? | Define compatibilidad, CI y soporte. | Python 3.13, Node.js 24 LTS y React 19.2; dependencias exactas fijadas en lockfiles. | No bloqueante |
| Q-02 | ¿Cómo se entrega el frontend? | Afecta arranque local y CORS. | Compilar la SPA y servir sus archivos estáticos desde FastAPI; un solo proceso en producción local. | No bloqueante |
| Q-03 | ¿Cómo se administra el esquema local? | El producto tendrá datos persistentes y evolucionará. | SQLite con SQLAlchemy 2 y migraciones Alembic ejecutadas al iniciar. | No bloqueante |
| Q-04 | ¿Dónde se guardan los datos? | Debe ser consistente en Windows, macOS y Linux. | Directorio de datos de usuario resuelto con `platformdirs`; nunca dentro del repositorio. | No bloqueante |
| Q-05 | ¿Cómo se guarda la clave del LLM? | Una clave expuesta puede generar uso no autorizado. | Variable de entorno `LLM_API_KEY`; no persistirla en SQLite ni enviarla al navegador. | No bloqueante |
| Q-06 | ¿Qué contrato se usa con OpenAI? | Responses y Chat Completions no son idénticos. | Adaptador OpenAI con Responses API; adaptador genérico separado para `/v1/chat/completions`. | No bloqueante |
| Q-07 | ¿Qué modelo OpenAI se propone inicialmente? | Cambian costo, latencia y capacidad. | `gpt-5.6-luna` como default configurable por ser la opción actual orientada a costo; no codificar lógica dependiente del modelo. | No bloqueante |
| Q-08 | ¿Qué ocurre si el proveedor no soporta Structured Outputs? | Las APIs compatibles varían. | Permitir respuesta de texto validada; desactivar acciones generadas por LLM y conservar acciones determinísticas. | No bloqueante |
| Q-09 | ¿Se conserva el archivo bancario importado? | Reduce exposición y uso de disco. | Usarlo solo durante validación/commit y eliminarlo después; conservar movimientos normalizados y trazabilidad por fila. | No bloqueante |
| Q-10 | ¿Cómo se distribuye el piloto? | Un instalador multiplataforma agrega trabajo. | Scripts `bootstrap` y `run` para PowerShell y Bash; instaladores nativos quedan para 1.1. | No bloqueante |
| Q-11 | ¿Qué telemetría se permite? | Los datos financieros no deben salir del equipo. | Solo logs y métricas locales sin descripciones, comercios reales, prompts ni claves. | No bloqueante |
| Q-12 | ¿Cuál será el equipo de referencia de rendimiento? | NFR-001 y NFR-002 necesitan medición reproducible. | Validar inicialmente en Windows 11, CPU de 4 núcleos, 16 GB RAM y SSD; revisar después del piloto. | Futura |
| Q-13 | ¿Se incorpora cifrado local o restauración desde UI? | Afecta seguridad y recuperación. | No en MVP, según especificación; preparar límites de módulo para agregarlos en 1.1. | Futura |

## 2. Resumen técnico

La solución será una aplicación web local con una SPA React y una API FastAPI. En uso normal, FastAPI servirá tanto la API REST como los archivos compilados del frontend y escuchará únicamente en `127.0.0.1`.

La arquitectura separará cuatro responsabilidades:

1. Interfaz y flujos de usuario.
2. Casos de uso y reglas financieras determinísticas.
3. Persistencia e importación local.
4. Explicaciones LLM mediante un gateway anonimizado.

El LLM no consultará la base de datos, no recibirá archivos ni descripciones bancarias y no tendrá herramientas para ejecutar acciones. El backend construirá hechos calculados, los anonimizará y validará la respuesta antes de mostrarla.

## 3. Alcance técnico

### Incluido

- Aplicación local para Windows, macOS y Linux.
- API REST local y SPA.
- Persistencia SQLite con migraciones.
- Importación CSV/XLSX y staging temporal.
- Motor determinístico de clasificación, duplicados, transferencias, presupuesto y suscripciones.
- Gateway OpenAI y gateway compatible configurable.
- Anonimización previa a cualquier solicitud externa.
- Logs locales, pruebas automatizadas y scripts de arranque.

### Excluido

- Servicio cloud, multiusuario y autenticación propia.
- Base de datos remota.
- Sincronización bancaria.
- Procesamiento en segundo plano con la aplicación cerrada.
- Modelos locales.
- Pagos, cancelaciones o herramientas de ejecución para el LLM.
- Instaladores nativos, cifrado propio, restore UI y exportaciones.

## 4. Supuestos técnicos

- T-001: Existe una sola instancia de la aplicación escribiendo en la base local.
- T-002: Los montos CLP se almacenan como magnitudes enteras positivas; `direction` representa ingreso o gasto. No se usa punto flotante.
- T-003: Las fechas de movimientos se almacenan como `DATE`; timestamps técnicos en UTC.
- T-004: El navegador y FastAPI se ejecutan en el mismo equipo.
- T-005: El usuario inicia y detiene la aplicación manualmente.
- T-006: El archivo de entrada no supera 50.000 filas ni 50 MB.
- T-007: El frontend mantiene el chat solo en memoria de sesión.
- T-008: El proveedor LLM puede fallar sin afectar los casos de uso determinísticos.
- T-009: La clave API está disponible en el entorno del proceso backend.
- T-010: Los valores exactos de dependencias quedan fijados en `uv.lock` y `package-lock.json`.
- T-011: El directorio de datos se crea para el usuario actual y depende de los permisos de la cuenta del sistema operativo; el MVP no agrega autenticación ni cifrado propios.

## 5. Arquitectura

```mermaid
flowchart LR
    U["Usuario"] --> B["Navegador local"]
    B -->|"HTTP /api"| API["FastAPI en 127.0.0.1"]
    API --> APP["Servicios de aplicación"]
    APP --> DOMAIN["Dominio financiero determinístico"]
    APP --> REPO["Repositorios"]
    REPO --> DB[("SQLite local")]
    APP --> FILES["Importación y staging temporal"]
    FILES --> LOCAL["Archivos locales"]
    APP --> CTX["Context builder + anonimización"]
    CTX --> LLM["LLM Gateway"]
    LLM --> OPENAI["OpenAI Responses API"]
    LLM --> COMPAT["API compatible /chat/completions"]
    OPENAI --> LLM
    COMPAT --> LLM
    LLM --> VALIDATE["Validación de respuesta"]
    VALIDATE --> APP
```

### Principios

- **Backend for frontend:** el navegador solo habla con FastAPI.
- **Dominio puro:** cálculos y decisiones no dependen de HTTP, SQLite ni LLM.
- **Ports and adapters pragmático:** protocolos pequeños para repositorios, archivos y proveedores LLM.
- **Privacidad por construcción:** solo DTOs anonimizados pueden cruzar el gateway externo.
- **Degradación controlada:** el fallo del LLM no afecta importación ni análisis.
- **Transacciones atómicas:** cada commit de importación se aplica completo o no se aplica.
- **API local restringida:** validar `Host`, `Origin` y `Sec-Fetch-Site` para impedir llamadas desde sitios web ajenos aun cuando el servicio escuche solo en loopback.

## 6. Stack

| Área | Selección | Motivo |
|---|---|---|
| Runtime backend | Python 3.13 | Estable, tipado moderno y ecosistema de datos. |
| API | FastAPI + Pydantic 2 | Contratos tipados, OpenAPI y validación. |
| Persistencia | SQLite + SQLAlchemy 2 | Archivo local, transacciones y repositorios explícitos. |
| Migraciones | Alembic | Evolución controlada del esquema. |
| Archivos | `pandas`, `openpyxl`, `python-multipart` | CSV/XLSX, normalización y upload. |
| Cliente HTTP/LLM | SDK oficial `openai` + `httpx` | Responses oficial y proveedor compatible. |
| Paths locales | `platformdirs` | Directorios correctos por sistema operativo. |
| Frontend | React 19.2 + TypeScript + Vite | SPA mantenible y build estático. |
| Datos remotos | TanStack Query | Cache, estados de carga y errores de API. |
| Formularios | React Hook Form + Zod | Validación predecible. |
| UI | Tailwind CSS + componentes Radix/shadcn + Lucide | Controles accesibles, UI utilitaria e iconografía consistente. |
| Gráficos | Recharts | Presupuesto, variaciones y tendencias. |
| Backend tests | pytest, Hypothesis, pytest-cov, respx | Unidad, propiedades, cobertura y mocks HTTP. |
| Frontend tests | Vitest + Testing Library | Componentes y flujos. |
| E2E | Playwright | Importación, revisión, dashboard y asistente. |
| Calidad | Ruff, mypy, ESLint, Prettier | Formato, lint y tipos. |
| Dependencias | `uv` y `npm` | Lockfiles reproducibles. |

Las versiones base se apoyan en Python 3.13, Node 24 LTS y React 19.2. Las dependencias de aplicación se fijarán con lockfiles, no con rangos abiertos.

## 7. Estructura del proyecto

```text
personal-expense-agent/
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── alembic.ini
├── backend/
│   └── src/expense_agent/
│       ├── main.py
│       ├── config.py
│       ├── paths.py
│       ├── api/
│       │   ├── errors.py
│       │   ├── middleware.py
│       │   ├── schemas/
│       │   └── routes/
│       │       ├── health.py
│       │       ├── settings.py
│       │       ├── accounts.py
│       │       ├── imports.py
│       │       ├── review.py
│       │       ├── transactions.py
│       │       ├── categories.py
│       │       ├── budgets.py
│       │       ├── dashboard.py
│       │       ├── subscriptions.py
│       │       ├── actions.py
│       │       └── assistant.py
│       ├── application/
│       │   ├── import_service.py
│       │   ├── review_service.py
│       │   ├── dashboard_service.py
│       │   ├── subscription_service.py
│       │   ├── action_service.py
│       │   └── assistant_service.py
│       ├── domain/
│       │   ├── models.py
│       │   ├── money.py
│       │   ├── import_rules.py
│       │   ├── classification.py
│       │   ├── duplicates.py
│       │   ├── transfers.py
│       │   ├── budgets.py
│       │   └── subscriptions.py
│       └── infrastructure/
│           ├── db/
│           │   ├── base.py
│           │   ├── models.py
│           │   ├── repositories.py
│           │   ├── session.py
│           │   └── backup.py
│           ├── files/
│           │   ├── readers.py
│           │   ├── staging.py
│           │   └── normalization.py
│           └── llm/
│               ├── contracts.py
│               ├── anonymizer.py
│               ├── context_builder.py
│               ├── gateway.py
│               ├── openai_responses.py
│               └── compatible_chat.py
├── backend/tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   └── fixtures/bank_files/
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── app/
│       ├── api/
│       ├── components/
│       ├── features/
│       │   ├── onboarding/
│       │   ├── imports/
│       │   ├── review/
│       │   ├── dashboard/
│       │   ├── budgets/
│       │   ├── subscriptions/
│       │   ├── actions/
│       │   └── assistant/
│       └── test/
├── e2e/
│   ├── onboarding.spec.ts
│   ├── import-review.spec.ts
│   ├── budget-subscriptions.spec.ts
│   └── assistant-privacy.spec.ts
├── scripts/
│   ├── bootstrap.ps1
│   ├── bootstrap.sh
│   ├── run.ps1
│   └── run.sh
└── docs/
    ├── specs/
    └── design/
```

Los datos de usuario se ubican fuera del repositorio:

```text
<user-data>/PersonalExpenseAgent/
├── app.sqlite3
├── backup/last.sqlite3
├── tmp/import-sessions/
└── logs/app.jsonl
```

## 8. Componentes y responsabilidades

| Componente | Responsabilidad | No debe hacer |
|---|---|---|
| React SPA | Flujos, tablas, formularios, gráficos y chat de sesión | Calcular reglas financieras o almacenar claves |
| API routes | Validar requests, invocar casos de uso y mapear errores | Consultar ORM directamente |
| Application services | Orquestar transacciones y secuencia de casos de uso | Contener lógica de presentación |
| Domain services | Clasificación, deduplicación, transferencias, presupuesto y recurrencia | Leer archivos, usar SQLite o llamar LLM |
| File adapters | Leer CSV/XLSX y producir filas canónicas | Clasificar o persistir movimientos |
| Repositories | Persistir y consultar agregados | Ejecutar reglas financieras |
| Backup service | Crear `last.sqlite3` de forma segura antes del commit | Decidir qué filas importar |
| Context builder | Seleccionar hechos calculados necesarios para una pregunta | Incluir descripciones originales |
| Anonymizer | Sustituir cuentas/comercios y validar campos permitidos | Llamar al proveedor |
| LLM gateway | Seleccionar adaptador, manejar timeout/retry y validar output | Acceder a repositorios o ejecutar acciones |
| Provider adapters | Traducir contratos internos a API externa | Cambiar reglas de negocio |

## 9. Modelo de datos físico

### Convenciones

- IDs: UUID como `TEXT`.
- Dinero: `INTEGER` en CLP.
- Porcentajes/confianza: `INTEGER` en basis points (`8500` = 85%).
- Fechas financieras: ISO `YYYY-MM-DD`.
- Timestamps: UTC ISO-8601.
- Banderas: `INTEGER` 0/1.
- Enums: `TEXT` con `CHECK`.
- Foreign keys: activadas.
- Concurrencia optimista: toda entidad mutable expuesta por API incluye `version INTEGER NOT NULL DEFAULT 1`; cada cambio exige `expected_version` y aumenta el valor.
- SQLite: `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`.

### Tablas principales

| Tabla | Campos clave | Índices/restricciones |
|---|---|---|
| `user_settings` | `id=1`, locale, currency, review_baseline_minutes, thresholds, provider_name, base_url, model, api_mode | Singleton; no guarda API key |
| `accounts` | id, name, type, active, created_at | `UNIQUE(name)` |
| `import_profiles` | id, account_id, format_signature, mapping_json, date_format, amount_mode | `UNIQUE(account_id, format_signature)` |
| `import_batches` | id, account_id, filename_hash, imported_at, status, counts_json, duration_ms | Índice por account/imported_at |
| `import_row_results` | id, batch_id, source_row, outcome, error_code, transaction_id, matched_transaction_id | `UNIQUE(batch_id, source_row)` |
| `transactions` | id, batch_id, account_id, date, original_description, normalized_description, merchant_key, amount_clp, direction, category_id, confidence_bp, source, status, fingerprint | `UNIQUE(account_id, fingerprint)`; índices por date/category/merchant |
| `categories` | id, name, active, merged_into_id, system_key | Nombre activo único |
| `classification_rules` | id, priority, match_type, match_value, category_id, active | Índice por active/priority |
| `classification_events` | id, transaction_id, previous_category_id, category_id, source, confidence_bp, created_at | Índice por transaction/created_at |
| `budgets` | id, month, total_limit_clp | `UNIQUE(month)` |
| `category_budgets` | budget_id, category_id, limit_clp | PK compuesta |
| `duplicate_candidates` | id, transaction_a_id, transaction_b_id, match_type, status, created_at | Par único ordenado |
| `transfer_candidates` | id, debit_transaction_id, credit_transaction_id, status, created_at | Par único |
| `subscriptions` | id, merchant_key, cadence, expected_amount_clp, status, last_reviewed_at, next_review_at | Índice único parcial por `merchant_key, cadence` cuando está activa |
| `subscription_transactions` | subscription_id, transaction_id | PK compuesta |
| `alerts` | id, type, severity, period, entity_type, entity_id, status, payload_json, created_at | Índice por status/type |
| `action_items` | id, type, title, reason_code, saving_type, saving_amount_clp, status, snoozed_until, created_at | Índice por status/snoozed_until |
| `review_sessions` | id, started_at, completed_at, active_seconds, completed | Solo completadas alimentan métrica |

### Retención

- No se almacena el archivo bancario original después del commit.
- `original_description` se conserva localmente para revisión.
- El chat no se persiste.
- Solo existe un backup previo a la última importación.
- La API key no se almacena en la base.

## 10. Flujos técnicos

### 10.1 Arranque

1. Resolver directorios con `platformdirs`.
2. Crear carpetas con permisos del usuario actual.
3. Cargar configuración y validar variables de entorno.
4. Abrir SQLite y aplicar pragmas.
5. Ejecutar `alembic upgrade head`.
6. Limpiar sesiones temporales con más de 24 horas.
7. Sembrar categorías iniciales si la base está vacía.
8. Servir `/api` y la SPA en `127.0.0.1`.

### 10.2 Validación de importación

1. `POST /api/imports/validate` recibe archivo, account y mapeo opcional.
2. Validar extensión, tamaño, cabeceras y límite de filas.
3. Leer valores; nunca evaluar fórmulas ni macros.
4. Inferir o aplicar mapeo.
5. Normalizar a `CanonicalImportRow`.
6. Calcular errores, fingerprints, duplicados exactos y muestra.
7. Guardar staging como JSONL en `tmp/import-sessions/<id>/rows.jsonl`.
8. Devolver `import_session_id`, preview, conteos y mapeo propuesto.

### 10.3 Commit de importación

1. `POST /api/imports/{session_id}/commit` valida que la sesión no expiró.
2. Crear backup SQLite mediante la API de backup hacia archivo temporal.
3. Reemplazar atómicamente `backup/last.sqlite3`.
4. Abrir una transacción de base.
5. Insertar batch y movimientos válidos en bloques de 1.000.
6. Registrar resultados por fila y exclusiones exactas.
7. Ejecutar clasificación, posibles duplicados, transferencias y suscripciones.
8. Recalcular alertas del período afectado.
9. Confirmar la transacción.
10. Eliminar la sesión temporal.
11. Si cualquier paso falla, rollback y conservar los datos anteriores.

### 10.4 Revisión

1. `GET /api/review` retorna pendientes paginados y motivo.
2. La decisión se envía con `expected_version` para evitar actualizaciones perdidas.
3. El servicio aplica categoría/estado y registra `classification_event`.
4. Si se solicita, crea o actualiza una regla explícita.
5. Recalcula solo los agregados afectados.

### 10.5 Dashboard

1. Consultar transacciones válidas del mes.
2. Excluir duplicados y transferencias confirmadas.
3. Calcular gastos, ingresos, presupuesto, variaciones y ahorro potencial.
4. Mostrar proyección solo con al menos siete días y datos frescos.
5. Retornar un DTO ya calculado; React solo formatea y grafica.

### 10.6 Asistente

1. Recibir pregunta y últimos mensajes de la sesión.
2. Clasificar alcance localmente mediante reglas simples.
3. Sanitizar nombres de cuentas y comercios mencionados.
4. Construir un conjunto limitado de `FinancialFact` calculados.
5. Anonimizar entidades como `Comercio-01` y `Cuenta-01`.
6. Validar `AnonymizedAssistantContext` con `extra='forbid'`.
7. Invocar gateway con timeout de 20 segundos y máximo dos reintentos para errores transitorios.
8. Validar `AssistantResponse`.
9. Rechazar referencias a facts inexistentes o acciones fuera de alcance.
10. Sustituir tokens anónimos por etiquetas locales solo para visualización.

## 11. Interfaces internas

```python
class TransactionRepository(Protocol):
    def exists_fingerprint(self, account_id: UUID, fingerprint: str) -> UUID | None: ...
    def add_many(self, transactions: Sequence[NewTransaction]) -> list[Transaction]: ...
    def list_for_period(self, period: YearMonth) -> list[Transaction]: ...

class ImportReader(Protocol):
    def inspect(self, path: Path) -> FileInspection: ...
    def read(self, path: Path, mapping: ImportMapping) -> Iterator[CanonicalImportRow]: ...

class ClassificationEngine(Protocol):
    def classify(self, transaction: ClassifiableTransaction, history: MerchantHistory) -> ClassificationDecision: ...

class LLMProvider(Protocol):
    capabilities: ProviderCapabilities
    def generate(self, request: AssistantRequest) -> AssistantResponse: ...
```

DTOs principales:

```python
class CanonicalImportRow(BaseModel):
    source_row: int
    date: date
    original_description: str
    amount_clp: int
    direction: Literal["expense", "income"]

class ClassificationDecision(BaseModel):
    category_id: UUID | None
    confidence_bp: int
    source: Literal["user_rule", "merchant_history", "dictionary", "manual_review"]
    reason_code: str

class FinancialFact(BaseModel):
    id: str
    kind: str
    label: str
    amount_clp: int | None
    period: str | None

class AssistantResponse(BaseModel):
    answer_markdown: str
    referenced_fact_ids: list[str]
    suggested_actions: list[SuggestedAction]
    disclaimer: str | None
```

## 12. API local

| Método y ruta | Uso | Respuesta principal |
|---|---|---|
| `GET /api/health` | Estado y versión de esquema | `HealthResponse` |
| `GET/PUT /api/settings` | Preferencias no secretas | `SettingsResponse` |
| `POST /api/providers/test` | Validar endpoint/modelo | `ProviderTestResponse` |
| `GET/POST/PATCH /api/accounts` | Cuentas lógicas | `AccountResponse` |
| `POST /api/imports/validate` | Validar y crear staging | `ImportPreviewResponse` |
| `POST /api/imports/{id}/commit` | Aplicar importación | `ImportResultResponse` |
| `GET /api/imports/{id}` | Resultado trazable | `ImportBatchResponse` |
| `GET /api/review` | Pendientes paginados | `ReviewPageResponse` |
| `POST /api/review/{id}/decision` | Resolver pendiente | `ReviewDecisionResponse` |
| `GET/PATCH /api/transactions` | Consultar/categorizar | `TransactionPageResponse` |
| `GET/POST/PATCH /api/categories` | Categorías y merge | `CategoryResponse` |
| `GET/POST/PATCH /api/rules` | Reglas personales | `RuleResponse` |
| `GET/PUT /api/budgets/{month}` | Presupuesto mensual | `BudgetResponse` |
| `GET /api/dashboard/{month}` | Agregados calculados | `DashboardResponse` |
| `GET/POST /api/subscriptions` | Candidatos y decisiones | `SubscriptionResponse` |
| `GET/PATCH /api/actions` | Acciones sugeridas | `ActionItemResponse` |
| `POST /api/review-sessions` | Iniciar/finalizar revisión | `ReviewSessionResponse` |
| `POST /api/assistant/query` | Consulta anonimizada | `AssistantResponse` |

Reglas de API:

- Prefijo `/api`; JSON excepto upload multipart.
- Errores con `code`, `message`, `details`, `request_id`.
- Paginación `cursor` + `limit`, máximo 200.
- Cambios sensibles incluyen `expected_version`.
- La OpenAPI local es documentación de contrato, no una API pública.

## 13. Integraciones externas

### 13.1 OpenAI

- Usar el SDK oficial de Python desde el backend.
- Usar Responses API para el adaptador oficial.
- Solicitar Structured Outputs para `AssistantResponse` cuando el modelo lo soporte.
- No usar conversación persistida por el proveedor; cada request contiene contexto mínimo.
- Clave en `LLM_API_KEY`; nunca en frontend, SQLite o logs.
- Default configurable: `LLM_MODEL=gpt-5.6-luna`.

### 13.2 Proveedor compatible

Configuración:

```dotenv
LLM_PROVIDER=openai
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-5.6-luna
LLM_API_MODE=responses
LLM_SUPPORTS_STRUCTURED_OUTPUTS=true
```

Para proveedor genérico:

- `LLM_PROVIDER=compatible`.
- `LLM_API_MODE=chat_completions`.
- Endpoint `${LLM_BASE_URL}/chat/completions`.
- Si no soporta schema estricto, devolver texto y `suggested_actions=[]`.
- `POST /api/providers/test` valida autenticación, modelo y capacidad sin guardar el secreto.
- El endpoint de prueba lee `LLM_API_KEY` desde el entorno; el request y la respuesta nunca contienen la clave.

### 13.3 Archivos

- CSV: delimitador y encoding detectados con muestra; usuario confirma cuando es ambiguo.
- XLSX: solo hojas y celdas; no macros, links externos ni fórmulas ejecutadas.
- Máximo 50 MB y 50.000 filas en MVP.
- Nombre del archivo no se usa como path de destino.

## 14. Reglas técnicas y algoritmos

### 14.1 Normalización

```text
normalized_description = uppercase(trim(collapse_whitespace(remove_control_chars(text))))
merchant_key = normalize_known_bank_tokens(normalized_description)
fingerprint = SHA256(account_id | date | direction | amount_clp | normalized_description)
```

- Mantener la descripción original solo localmente.
- No eliminar números de forma global: pueden distinguir comercios; usar reglas bancarias específicas y probadas.
- Convertir signos o columnas débito/crédito a `direction`; almacenar `amount_clp > 0`.
- Rechazar NaN, infinito, fecha inválida y monto cero salvo regla de fuente explícita.

### 14.2 Clasificación

Orden estricto:

1. Regla activa del usuario: 10.000 bp.
2. Dos o más correcciones consistentes del merchant: 9.500 bp.
3. Una corrección: 9.000 bp.
4. Diccionario validado: 8.500 bp.
5. Sin coincidencia: sin categoría y revisión.

Nunca usar el LLM para asignar categorías en el MVP.

### 14.3 Duplicados

- Exacto: fingerprint ya existente para la cuenta; no insertar una segunda transacción.
- Posible: igual `amount_clp`, igual `merchant_key`, fecha a ±2 días y distinto fingerprint.
- Ordenar el par de IDs antes de crear la clave única del candidato.

### 14.4 Transferencias

- Buscar en otra cuenta el mismo `amount_clp`, dirección opuesta y fecha dentro de ±3 días.
- Excluir movimientos ya emparejados o marcados duplicados.
- Puntuar por diferencia de fecha y similitud de descripción.
- Mostrar candidato, nunca confirmar automáticamente.

### 14.5 Suscripciones

1. Agrupar gastos por `merchant_key`.
2. Requerir al menos tres fechas.
3. Calcular intervalos consecutivos y mediana.
4. Mapear la mediana a semanal `5-9`, mensual `25-35`, trimestral `80-100` o anual `350-380` días.
5. Calcular mediana de montos como esperado.
6. Aceptar candidato si cada monto se desvía máximo 10% de la mediana.
7. Requerir confirmación.
8. Alertar aumento solo si `delta_pct > 5%` y `delta_clp >= 500`.
9. Para una suscripción activa, fijar `next_review_at = last_reviewed_at + 90 días`.
10. Al vencer `next_review_at`, crear una revisión de uso; posponer mueve la fecha sin cambiar el ahorro.
11. Si el usuario indica que ya no usa el servicio, crear una acción pendiente y una oportunidad recurrente; no cancelar ni contactar al proveedor.

### 14.6 Presupuesto y proyección

- Agregar solo `direction=expense` y `status=active`.
- Transferencias confirmadas y duplicados exactos no participan.
- Usar enteros y redondeo solo al mostrar porcentajes.
- Generar alerta preventiva cuando el consumo sea `>= 80%` y `< 100%`; generar alerta de exceso cuando sea `>= 100%`.
- Calcular `proyección = gasto_acumulado / días_transcurridos * días_del_mes`.
- Mostrar proyección solo desde el día 7 y cuando la última importación tenga menos de siete días; en caso contrario mostrar datos insuficientes o desactualizados.
- Los límites por categoría usan las mismas alertas, pero no modifican el KPI general de cumplimiento.

### 14.7 Variación y ahorro potencial

- `variación_total = gasto_mes_actual - gasto_período_comparado`.
- `contribución_categoría = gasto_categoría_actual - gasto_categoría_comparada`.
- Para movimientos, agrupar por `merchant_key` y calcular la misma diferencia entre períodos; ordenar categorías y comercios por valor absoluto de contribución.
- Ahorro recurrente: sumar solo suscripciones confirmadas que el usuario marcó como no utilizadas; mostrar valor mensual y `mensual * 12`.
- Ahorro puntual: sumar solo duplicados confirmados una vez; no anualizar.
- Candidatos no confirmados no cuentan y ningún valor se etiqueta como ahorro realizado.

### 14.8 Anonimización

- Lista permitida, no lista de bloqueo.
- Contexto máximo: totales, deltas, top 20 contribuyentes, hasta 10 alertas y hasta 10 acciones.
- Reemplazar entidades locales por tokens determinísticos dentro de la request.
- Sanitizar también la pregunta y mensajes previos del usuario.
- Validar que el JSON final no contenga campos prohibidos: `original_description`, `account_name`, `merchant_name`, `filename`, `api_key`.
- El adaptador recibe solo `AssistantRequest`; nunca entidades ORM.

## 15. Manejo de errores

| Código | Caso | Respuesta técnica | Respuesta de usuario |
|---|---|---|---|
| `FILE_UNSUPPORTED` | Extensión/formato inválido | HTTP 422 | Indicar CSV/XLSX permitido |
| `FILE_TOO_LARGE` | Más de 50 MB/50k filas | HTTP 413 | Mostrar límites |
| `MAPPING_INVALID` | Campos obligatorios ausentes | HTTP 422 con columnas | Volver al mapeo |
| `IMPORT_SESSION_EXPIRED` | Staging inexistente/expirado | HTTP 409 | Solicitar nueva validación |
| `BACKUP_FAILED` | No se pudo crear backup | HTTP 503; no iniciar transacción | Importación cancelada sin cambios |
| `IMPORT_COMMIT_FAILED` | Error de persistencia | HTTP 500; rollback | Informar que no se aplicaron datos |
| `VERSION_CONFLICT` | Edición desactualizada | HTTP 409 | Recargar elemento |
| `PROVIDER_NOT_CONFIGURED` | Falta configuración | HTTP 424 | Abrir ajustes |
| `PROVIDER_AUTH_FAILED` | 401/403 externo | HTTP 502 normalizado | Revisar clave/endpoint |
| `PROVIDER_RATE_LIMITED` | 429 externo | Reintento con backoff; luego 503 | Reintentar más tarde |
| `PROVIDER_TIMEOUT` | Timeout | Máximo 2 reintentos idempotentes | Núcleo disponible; asistente no |
| `PROVIDER_RESPONSE_INVALID` | No cumple schema | Un reintento correctivo; luego 502 | No se pudo generar explicación |
| `PRIVACY_GUARD_FAILED` | Campo prohibido en payload | Bloquear request y log de código | Consulta no enviada |

No reintentar errores de validación, autenticación o cuota agotada. Para 429 y errores transitorios, usar backoff exponencial con jitter y respetar `Retry-After`.

## 16. Seguridad

- Escuchar únicamente en `127.0.0.1`.
- No habilitar CORS en build local; en desarrollo permitir solo origen Vite local explícito.
- Claves API solo en variables de entorno del backend.
- `.env`, datos, backups, logs y staging fuera de Git.
- Redactar secretos en excepciones y logs.
- Validar extensión, tamaño, filas, MIME y contenido de uploads.
- Usar nombres generados para staging; nunca concatenar nombres suministrados por el usuario.
- Eliminar temporales tras commit/rollback y al arranque si expiraron.
- No renderizar Markdown del LLM con HTML crudo; sanitizar enlaces y etiquetas.
- No exponer endpoint para SQL, archivos arbitrarios o ejecución de comandos.
- El LLM no tiene tools, function calls ejecutables ni acceso a repositorios.
- Una `SuggestedAction` del LLM es solo una propuesta visual tipada. Solo una confirmación explícita del usuario puede crear un `action_item`, y nunca ejecuta la acción externa.
- Mostrar la advertencia de que SQLite y backup no tienen cifrado propio.
- Crear datos, backup, staging y logs en el directorio privado del usuario; depender de permisos del sistema operativo y documentar que otros administradores del equipo podrían acceder.
- Rechazar `Host` distinto de loopback y solicitudes mutables con `Origin` ajeno o `Sec-Fetch-Site: cross-site`.
- Aceptar `LLM_BASE_URL` con HTTPS; permitir HTTP únicamente para loopback en desarrollo y prohibir credenciales embebidas en la URL.

La clave no debe estar en el frontend ni en el repositorio. OpenAI recomienda enrutar solicitudes por backend y usar variables de entorno para evitar exposición.

## 17. Observabilidad

### Logs locales JSONL

Campos permitidos:

- `timestamp`, `level`, `event`, `request_id`, `duration_ms`.
- `import_batch_id`, conteos y error codes.
- `provider`, `model`, HTTP status, latencia y token usage cuando exista.
- Versión de aplicación y esquema.

Campos prohibidos:

- Claves, prompts completos, respuestas completas.
- Descripciones originales, nombres de cuenta/comercio.
- Filas importadas o payloads LLM.

Rotación: 10 MB, tres archivos. Eventos mínimos: startup, migration, import validation/commit, rollback, backup, provider call y privacy guard.

### Métricas funcionales locales

- Tiempo de validación y commit.
- Filas válidas, rechazadas y duplicadas.
- Tasa de clasificación automática y correcciones.
- Candidatos/confirmaciones de duplicados, transferencias y suscripciones.
- Latencia y error rate del LLM.
- Tiempo de revisión finalizada.

No se enviará telemetría externa en el MVP.

## 18. Testing

### Pirámide

| Nivel | Cobertura |
|---|---|
| Unidad | Money, fechas, normalización, clasificación, duplicados, transferencias, presupuesto, recurrencia, anonimización |
| Propiedades | Idempotencia de normalización, no duplicar fingerprints, invariantes de montos y presupuesto |
| Integración | Repositorios SQLite temporal, migraciones, backup/rollback, importación CSV/XLSX |
| Contrato | OpenAI Responses y API compatible simuladas con `respx`; schemas y errores |
| Frontend | Formularios, estados vacíos/error/carga, tablas y accesibilidad básica |
| E2E | Onboarding, importación, revisión, dashboard, suscripciones, fallo LLM y privacidad |
| Rendimiento | 50.000 filas y 250.000 movimientos sintéticos |

### Fixtures mínimas

- CSV con monto firmado.
- CSV con débito/crédito separados.
- CSV con coma decimal y separador `;`.
- XLSX válido.
- Archivo vacío/corrupto.
- Reimportación total y parcial.
- Transferencia entre cuentas y pago de tarjeta.
- Tres recurrencias por cada cadencia.
- Aumento de 5% exacto, CLP 499, CLP 500 y superior.
- Query que contiene nombres reales para probar anonimización.

### Gates

```powershell
uv run ruff check backend
uv run mypy backend/src
uv run pytest backend/tests --cov=expense_agent --cov-fail-under=85
npm --prefix frontend run lint
npm --prefix frontend run test -- --run
npm --prefix frontend run build
npx playwright test
```

La cobertura de 85% aplica al backend total; los módulos `domain/` y `infrastructure/llm/anonymizer.py` deben alcanzar 95% de ramas.

## 19. Plan de implementación

Cada incremento termina con pruebas verdes y un commit independiente. La matriz `FR -> tarea -> prueba` se mantiene en este documento.

### Tarea 1 — Fundación ejecutable

**Archivos:** `pyproject.toml`, `backend/src/expense_agent/main.py`, `config.py`, `paths.py`, `frontend/`, `scripts/bootstrap.*`, `scripts/run.*`.

**Entrega:** API health, SPA vacía servida por FastAPI, configuración y directorios multiplataforma.

**Pruebas:** startup, bind local, config inválida, build frontend.

**Verificación:** `uv run pytest backend/tests/unit/test_config.py -q`; `npm --prefix frontend run build`.

**Requisitos:** NFR-005, NFR-013, NFR-020.

### Tarea 2 — Persistencia y migraciones

**Archivos:** `infrastructure/db/base.py`, `models.py`, `session.py`, `repositories.py`, `alembic/versions/0001_initial.py`.

**Entrega:** esquema completo, pragmas SQLite, migración inicial y categorías seed.

**Pruebas:** upgrade desde vacío, constraints, repositorios y money integer.

**Verificación:** `uv run alembic upgrade head`; `uv run pytest backend/tests/integration/test_migrations.py -q`.

**Requisitos:** FR-001 a FR-005, FR-015, NFR-016 a NFR-018.

### Tarea 3 — Importación vertical

**Archivos:** `infrastructure/files/*`, `application/import_service.py`, `api/routes/imports.py`, `frontend/src/features/imports/*`, `infrastructure/db/backup.py`.

**Entrega:** validate/preview/mapping/commit, backup y resumen trazable.

**Pruebas:** fixtures CSV/XLSX, archivo parcial, sesión expirada, backup fallido, rollback y reimportación.

**Verificación:** `uv run pytest backend/tests/integration/test_import_flow.py -q`; `npx playwright test e2e/import-review.spec.ts`.

**Requisitos:** FR-006 a FR-014, AC-01 a AC-04, NFR-001, NFR-003, NFR-017.

### Tarea 4 — Clasificación y revisión

**Archivos:** `domain/classification.py`, `application/review_service.py`, `api/routes/review.py`, `categories.py`, `frontend/src/features/review/*`.

**Entrega:** confianza, precedencia, corrección, reglas y merge de categorías.

**Pruebas:** cada nivel de confianza, conflicto de reglas, aprendizaje y version conflict.

**Verificación:** `uv run pytest backend/tests/unit/test_classification.py backend/tests/integration/test_review.py -q`.

**Requisitos:** FR-016 a FR-020, AC-05, AC-06, NFR-011, NFR-018.

### Tarea 5 — Duplicados y transferencias

**Archivos:** `domain/duplicates.py`, `domain/transfers.py`, repositorios candidatos y UI de revisión.

**Entrega:** fingerprint exacto, candidatos ±2 días, transferencias ±3 días y pagos de tarjeta.

**Pruebas:** pares ambiguos, cuentas distintas, candidatos ya emparejados e idempotencia.

**Verificación:** `uv run pytest backend/tests/unit/test_duplicates.py backend/tests/unit/test_transfers.py -q`.

**Requisitos:** FR-021 a FR-025, AC-04, AC-07.

### Tarea 6 — Presupuesto y dashboard

**Archivos:** `domain/budgets.py`, `application/dashboard_service.py`, routes `budgets.py`/`dashboard.py`, features `budgets/`/`dashboard/`.

**Entrega:** presupuesto mensual, límites, alertas, proyección, ingresos, variaciones y stale-data notice.

**Pruebas:** 80/100%, día 7, datos desactualizados, mes sin presupuesto, transferencias excluidas.

**Verificación:** `uv run pytest backend/tests/unit/test_budgets.py backend/tests/integration/test_dashboard.py -q`.

**Requisitos:** FR-026 a FR-032, FR-040, FR-053, FR-054, AC-08.

### Tarea 7 — Suscripciones y acciones

**Archivos:** `domain/subscriptions.py`, `application/subscription_service.py`, `action_service.py`, routes y features correspondientes.

**Entrega:** detección por cadencia, confirmación, aumento, revisión a 90 días, ahorro recurrente/puntual y estados de acción.

**Pruebas:** ventanas, tolerancia 10%, límites 5%/CLP 500 y no contabilizar candidatos sin confirmar.

**Verificación:** `uv run pytest backend/tests/unit/test_subscriptions.py backend/tests/integration/test_actions.py -q`.

**Requisitos:** FR-033 a FR-039, FR-041 a FR-043, AC-09, AC-10, AC-13.

### Tarea 8 — Asistente privado y multi-proveedor

**Archivos:** `infrastructure/llm/*`, `application/assistant_service.py`, `api/routes/assistant.py`, `frontend/src/features/assistant/*`.

**Entrega:** context builder, anonymizer, Responses adapter, compatible adapter, schema de respuesta, errores y chat de sesión.

**Pruebas:** no enviar campos prohibidos, Structured Outputs, fallback texto, timeout, 401, 429, respuesta inválida y rechazo de temas regulados.

**Verificación:** `uv run pytest backend/tests/contract backend/tests/unit/test_anonymizer.py -q`; `npx playwright test e2e/assistant-privacy.spec.ts`.

**Requisitos:** FR-044 a FR-050, AC-11, AC-12, NFR-004 a NFR-008, NFR-014, NFR-015, NFR-019.

### Tarea 9 — Métricas y observabilidad

**Archivos:** `api/middleware.py`, logging config, review sessions, UI de métricas y pruebas de redacción.

**Entrega:** request IDs, logs rotativos, métricas locales y tiempo ahorrado.

**Pruebas:** logs sin secretos/datos crudos, sesión no finalizada excluida y rotación.

**Verificación:** `uv run pytest backend/tests/integration/test_observability.py backend/tests/unit/test_review_metrics.py -q`.

**Requisitos:** FR-051, FR-052, AC-14, NFR-005, NFR-017.

### Tarea 10 — Hardening y validación piloto

**Archivos:** e2e, fixtures, scripts, documentación de setup y matriz de trazabilidad.

**Entrega:** flujos completos, accesibilidad, benchmarks y documentación de recuperación manual.

**Pruebas:** suite completa y benchmark en equipo de referencia.

**Verificación:** ejecutar todos los gates de la sección 18; cero fallos y build exitoso.

**Requisitos:** todos los AC; NFR-002, NFR-009, NFR-010, NFR-012 y NFR-016, además de la regresión del resto de NFR.

## 20. Criterios de aceptación técnicos

- **TA-01:** En una base vacía, el proceso aplica migraciones y sirve la SPA en `127.0.0.1` sin intervención manual.
- **TA-02:** Si el backup falla, la importación no abre transacción ni modifica datos.
- **TA-03:** Reimportar el mismo archivo no crea movimientos duplicados.
- **TA-04:** Una falla después de insertar filas provoca rollback completo.
- **TA-05:** Los cálculos de presupuesto usan enteros y producen resultados idénticos en Windows, macOS y Linux.
- **TA-06:** La suite de privacidad demuestra que ningún payload LLM contiene los campos prohibidos.
- **TA-07:** Desconectar el proveedor LLM no rompe importación, dashboard ni revisión.
- **TA-08:** Cambiar de OpenAI Responses a un proveedor compatible no modifica contratos de dominio.
- **TA-09:** Logs y errores no contienen API keys, prompts, descripciones ni comercios reales.
- **TA-10:** El benchmark de 50.000 filas completa en menos de 15 segundos en el equipo de referencia.
- **TA-11:** El dashboard con 250.000 movimientos responde en menos de 2 segundos en el equipo de referencia.
- **TA-12:** Ruff, mypy, pytest, frontend tests, build y Playwright terminan sin errores.

## 21. Riesgos y mitigaciones

| Riesgo | Mitigación técnica |
|---|---|
| SQLite bloqueado o corrupto | Una sola instancia, busy timeout, transacciones cortas, backup API y migration tests |
| Backup inconsistente con WAL | Usar SQLite backup API; nunca copiar solo el archivo principal en caliente |
| Importación consume memoria | Límite 50k/50 MB, staging JSONL y procesamiento por bloques al persistir |
| Normalización causa falsos duplicados | Fingerprint usa descripción normalizada conservadora y cuenta; pruebas por banco |
| Emparejamiento erróneo de transferencias | Solo candidatos, nunca auto-confirmación |
| API compatible no implementa todo | Capability flags y fallback de texto sin acciones LLM |
| Fuga de datos al LLM | DTO allowlist, sanitizer, privacy guard y contract tests negativos |
| Prompt injection en descripción bancaria | Descripciones crudas nunca llegan al LLM |
| API key expuesta | Backend-only, variable de entorno, redacción y `.gitignore` |
| HTML malicioso en respuesta | Markdown sanitizado y HTML deshabilitado |
| Modelo cambia su comportamiento | Schema validado, modelo configurable y pruebas contractuales |
| UI y API divergen | OpenAPI como contrato y tipos frontend generados o validados en CI |
| Rendimiento inferior al objetivo | Índices, consultas agregadas, EXPLAIN y benchmark antes del piloto |

## 22. Decisiones abiertas

No hay decisiones bloqueantes. Permanecen abiertas para validación:

- Ajustar umbrales del dominio según falsos positivos del piloto.
- Confirmar `gpt-5.6-luna` o reemplazarlo por otro modelo configurado.
- Decidir si los tipos TypeScript se generan desde OpenAPI o se mantienen manualmente con contract tests. Recomendación: generación automática.
- Definir instaladores nativos, cifrado, restore UI y borrado total para 1.1.
- Revisar el equipo de referencia y targets de performance tras obtener archivos reales.

## 23. Referencias oficiales

- [OpenAI: modelos disponibles](https://developers.openai.com/api/docs/models)
- [OpenAI: migración a Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses)
- [OpenAI: Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [OpenAI: códigos de error](https://developers.openai.com/api/docs/guides/error-codes)
- [OpenAI: seguridad de API keys](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety)
- [Python 3.13](https://docs.python.org/3.13/)
- [Node.js: ciclo de versiones](https://nodejs.org/en/about/previous-releases)
- [React 19.2](https://react.dev/blog/2025/10/01/react-19-2)
- [FastAPI: bases SQL](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/)
- [Alembic](https://alembic.sqlalchemy.org/en/latest/)
