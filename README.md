# Agente personal de gastos

Aplicación web local para importar movimientos CSV/XLSX, clasificarlos, revisar excepciones,
controlar presupuestos, detectar suscripciones y explicar variaciones con un LLM mediante datos
agregados y anonimizados.

## Requisitos

- Python 3.13
- uv
- Node.js 24 LTS y npm

## Instalación

En Windows:

```powershell
.\scripts\bootstrap.ps1
.\scripts\run.ps1
```

En macOS o Linux:

```bash
./scripts/bootstrap.sh
./scripts/run.sh
```

Abre `http://127.0.0.1:8765`. El backend sirve el bundle React y escucha únicamente en loopback.

## Configuración LLM

La aplicación funciona sin LLM. Para habilitar el asistente, copia los nombres de variables de
`.env.example` a un archivo `.env` local y define `LLM_API_KEY` con tu API key de OpenRouter
(https://openrouter.ai/keys). La clave nunca se persiste en SQLite ni se devuelve por la API.

Los ajustes no secretos del proveedor se administran en la aplicación. Por defecto se usa
OpenRouter (`LLM_PROVIDER=compatible`, `LLM_BASE_URL=https://openrouter.ai/api/v1`) sobre
`/chat/completions`; también se admiten la OpenAI Responses API y cualquier otro proveedor
compatible con `/chat/completions` cambiando `LLM_PROVIDER`, `LLM_BASE_URL` y `LLM_MODEL`.

## Datos y recuperación

La base SQLite, los logs y el backup se guardan en el directorio de datos de usuario resuelto por
`platformdirs`. Antes de confirmar una importación se reemplaza `backup/last.sqlite3`. Los archivos
originales y el staging temporal se eliminan al finalizar el procesamiento.

Para una recuperación manual, detén la aplicación, conserva una copia de la base actual y reemplaza
`app.sqlite3` por `backup/last.sqlite3`. No existe restauración desde la interfaz en este piloto.

## Verificación

```powershell
uv run ruff check backend alembic
uv run mypy backend/src
uv run pytest backend/tests --cov=expense_agent --cov-fail-under=85
npm --prefix frontend run lint
npm --prefix frontend run test -- --run
npm --prefix frontend run build
```

La herramienta entrega análisis informativo y no ejecuta pagos, cancelaciones ni transferencias.
