# 💰 Agente personal de gastos

**Tu copiloto financiero local: importa, clasifica y entiende tus movimientos sin que tus datos salgan de tu equipo.**

Aplicación web local para importar movimientos CSV/XLSX, clasificarlos automáticamente, revisar
excepciones, controlar presupuestos, detectar suscripciones y explicar variaciones de gasto con
ayuda de un LLM que solo recibe datos agregados y anonimizados.

![Resumen mensual del agente de gastos](docs/assets/screenshot-resumen.jpg)

## ✨ Características

- 📥 **Importación CSV/XLSX** — sube tus movimientos bancarios y el agente valida, normaliza y
  detecta duplicados antes de confirmar cualquier cambio.
- 🏷️ **Clasificación automática** — cada movimiento se categoriza con reglas explicables; las
  excepciones quedan en cola de revisión, nunca se confirman solas.
- 📊 **Presupuesto y proyección mensual** — visualiza gasto vs. límite por categoría y una
  proyección de cierre de mes a partir del ritmo actual.
- 🔁 **Detección de suscripciones** — identifica cargos recurrentes, cambios de precio y ahorro
  potencial, separando lo recurrente de lo puntual.
- 🤖 **Asistente conversacional** — responde preguntas como "¿cuánto puedo gastar hoy?" usando
  solo datos calculados y anonimizados; nunca ejecuta pagos, cancelaciones ni transferencias.
- 🔒 **Privacidad por diseño** — todo corre en local, la base de datos vive en tu equipo y las
  claves de API nunca se guardan ni se registran en logs.

## 🖥️ Requisitos

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Node.js 24 LTS y npm

## 🚀 Instalación

**Windows**

```powershell
.\scripts\bootstrap.ps1
.\scripts\run.ps1
```

**macOS / Linux**

```bash
./scripts/bootstrap.sh
./scripts/run.sh
```

Abre [`http://127.0.0.1:8765`](http://127.0.0.1:8765). El backend sirve el bundle de React y
escucha únicamente en `127.0.0.1` (loopback), sin exponer la app a la red.

## 🧠 Configuración del asistente LLM

La aplicación funciona completamente sin LLM. Para habilitar el asistente, copia los nombres de
variables de `.env.example` a un archivo `.env` local y define `LLM_API_KEY` con tu API key de
[OpenRouter](https://openrouter.ai/keys). La clave nunca se persiste en SQLite ni se devuelve por
la API.

Los ajustes no secretos del proveedor se administran desde la propia aplicación. Por defecto se
usa OpenRouter (`LLM_PROVIDER=compatible`, `LLM_BASE_URL=https://openrouter.ai/api/v1`) sobre
`/chat/completions`; también se admiten la OpenAI Responses API y cualquier otro proveedor
compatible con `/chat/completions` cambiando `LLM_PROVIDER`, `LLM_BASE_URL` y `LLM_MODEL`.

## 💾 Datos y recuperación

La base SQLite, los logs y el backup se guardan en el directorio de datos de usuario resuelto por
`platformdirs`. Antes de confirmar una importación se reemplaza `backup/last.sqlite3`. Los
archivos originales y el staging temporal se eliminan al finalizar el procesamiento.

Para una recuperación manual, detén la aplicación, conserva una copia de la base actual y
reemplaza `app.sqlite3` por `backup/last.sqlite3`. No existe restauración desde la interfaz en
este piloto.

## ✅ Verificación

```powershell
uv run ruff check backend alembic
uv run mypy backend/src
uv run pytest backend/tests --cov=expense_agent --cov-fail-under=85
npm --prefix frontend run lint
npm --prefix frontend run test -- --run
npm --prefix frontend run build
```

## ⚠️ Alcance

La herramienta entrega análisis informativo y no ejecuta pagos, cancelaciones ni transferencias.
No sustituye asesoría financiera, tributaria ni de inversión personalizada.
