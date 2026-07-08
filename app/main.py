"""Punto de entrada FastAPI del Sistema de Gestión de Denuncias ABT."""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auditoria, auth, denuncias, derivaciones, usuarios
from app.core.config import settings
from app.core.database import Base, engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Sistema multi-agente de gestión de denuncias ambientales: "
            "clasificación IA, verificación NASA FIRMS, áreas protegidas y "
            "derivación automática por Telegram."
        ),
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(usuarios.router)
    app.include_router(denuncias.router)
    app.include_router(derivaciones.router)
    app.include_router(auditoria.router)

    @app.get("/", tags=["Salud"])
    def health():
        return {
            "status": "ok",
            "sistema": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    return app


app = create_app()
