"""Configuración de tests.

Fuerza un entorno aislado ANTES de importar la app:
  - SQLite en memoria de archivo (sin PostgreSQL)
  - Sin credenciales externas (Telethon/Telegram/SMTP/FIRMS):
    ningún test envía mensajes reales ni toca la red.
"""
import os

os.environ.update({
    "DATABASE_URL": "sqlite:///./test_abt.db",
    "TELEGRAM_TOKEN": "",
    "TELEGRAM_DESMONTE_CHAT_ID": "",
    "TELEGRAM_INCENDIO_CHAT_ID": "",
    "TELETHON_API_ID": "",
    "TELETHON_API_HASH": "",
    "SMTP_HOST": "",
    "NASA_FIRMS_API_KEY": "",
    "JWT_SECRET_KEY": "secreto-de-test",
})

import pytest  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture()
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def token_admin(client, db):
    """Crea un admin y devuelve su token."""
    from app.application.services.usuario_service import UsuarioService
    from app.domain.enums import Rol
    from app.domain.schemas import UsuarioCrear

    UsuarioService(db).crear(UsuarioCrear(
        username="admin", email="admin@abt.gob.bo", password="admin12345",
        nombre_completo="Admin Test", rol=Rol.ADMIN,
    ))
    resp = client.post("/auth/login",
                       json={"username": "admin", "password": "admin12345"})
    assert resp.status_code == 200
    return resp.json()["access_token"]
