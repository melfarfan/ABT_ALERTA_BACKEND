# ABT Alerta — Backend

Sistema multi-agente de IA para gestión de denuncias ambientales (desmonte ilegal e incendios forestales) en Bolivia. FastAPI + LangGraph + PostgreSQL + MinIO.

Frontend: [ABT_ALERTA_FRONTEND](https://github.com/melfarfan/ABT_ALERTA_FRONTEND)

## Pipeline multi-agente (LangGraph)

```
foto ──► AGENTE VISIÓN ──► AGENTE TRIAGE ──► AGENTE GEOESPACIAL ──► TICKET ──► EVIDENCIA ──► DERIVACIÓN
         ¿es real?          desmonte /        NASA FIRMS +           BD +      MinIO solo    Telegram REAL
         ¿hay fuego?        incendio +        áreas protegidas       SHA-256   si es real    al responsable
                            prioridad         (eleva prioridad)
```

- **Agente de visión**: forense EXIF + modelo de visión local (Ollama) — rechaza imágenes descargadas o generadas por IA; solo las auténticas con evento relevante se guardan en MinIO.
- **Agente de triage**: clasifica la denuncia y asigna prioridad.
- **Agente geoespacial**: verifica focos de calor con **NASA FIRMS** (VIIRS/MODIS) y consulta la geobase local de áreas protegidas (SERNAP). Área protegida + FIRMS confirmado ⇒ prioridad CRÍTICA.
- **Agente de derivación**: envía Telegram REAL al número del responsable según la categoría (desmonte/incendio) vía Telethon, con fallback a Bot API y correo (Chain of Responsibility).

## Arquitectura (Clean Architecture / SOLID)

```
app/
├── core/            configuración, BD, seguridad JWT, excepciones
├── domain/          enums, esquemas Pydantic e interfaces (puertos)
├── application/     pipeline multi-agente y servicios (casos de uso)
├── infrastructure/  agentes, repositorios, MinIO, Telegram, geobase
└── api/             rutas FastAPI + control de acceso por rol
```

Roles: ADMIN, OPERADOR, INSTITUCION (líneas 800), AUDITOR. Módulos: autenticación JWT, usuarios, denuncias/tickets, derivaciones, auditoría, integridad SHA-256.

## Puesta en marcha

```bash
docker compose up -d postgres minio    # infraestructura (ver repo raíz)
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env                 # completar credenciales
python scripts/create_admin.py admin MiPassword123
python scripts/telethon_login.py       # sesión Telegram (una vez)
uvicorn app.main:app --reload          # http://localhost:8000/docs
python run_bot.py                      # bot de Telegram (otra terminal)
```

## Tests

```bash
pytest tests/ -v
```

23 tests (SQLite + notificadores fake: nunca envían mensajes reales).

## Stack

Python 3.12 · FastAPI · LangGraph · LangChain + Ollama · SQLAlchemy · PostgreSQL · MinIO · Telethon · python-telegram-bot · NASA FIRMS API · JWT (PyJWT + bcrypt)
