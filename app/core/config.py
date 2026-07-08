"""Configuración centralizada del sistema ABT (12-factor: todo por .env)."""
from functools import lru_cache

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuración única del backend. Los valores reales viven en .env."""

    # --- Aplicación ---
    APP_NAME: str = "ABT Bolivia - Sistema de Gestion de Denuncias"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # --- Base de datos (PostgreSQL en docker-compose / producción) ---
    DATABASE_URL: str = "postgresql+psycopg2://abt:abt123@localhost:5432/abt"

    # --- Seguridad / JWT ---
    JWT_SECRET_KEY: str = "cambiar-en-produccion"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    # --- Ollama (LLM local) ---
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_VISION_MODEL: str = "bakllava"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_TEMPERATURE: float = 0.0

    # --- MinIO (evidencias) ---
    MINIO_URL: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minio123"
    MINIO_BUCKET_NAME: str = "evidencias"
    MINIO_SECURE: bool = False

    # --- Telegram (bot de entrada) ---
    TELEGRAM_TOKEN: str = ""

    # --- Derivación: responsables por categoría ---
    TELEGRAM_DESMONTE_PHONE: str = "+59170940008"
    TELEGRAM_INCENDIO_PHONE: str = "+59172114499"
    TELEGRAM_DESMONTE_CHAT_ID: str = ""
    TELEGRAM_INCENDIO_CHAT_ID: str = ""

    # --- Derivación: correo (fallback) ---
    EMAIL_DESMONTE: str = "mfarfan@abt.gob.bo"
    EMAIL_INCENDIO: str = "resp-usi@abt.gob.bo"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "denuncias-abt@abt.gob.bo"

    # --- Telethon (envío REAL de Telegram a números de teléfono) ---
    TELETHON_API_ID: str = ""
    TELETHON_API_HASH: str = ""
    TELETHON_SESSION: str = "abt_derivacion"

    # --- NASA FIRMS (verificación geoespacial de incendios) ---
    NASA_FIRMS_API_KEY: str = ""
    FIRMS_RADIO_KM: float = 15.0
    FIRMS_DIAS: int = 3

    # --- Áreas protegidas (geobase local, GeoJSON) ---
    AREAS_PROTEGIDAS_GEOJSON: str = "data/areas_protegidas_bolivia.geojson"

    # --- Agente de visión ---
    MAX_IMAGE_SIZE: int = 1024
    IMAGE_QUALITY: int = 85
    UMBRAL_AUTENTICIDAD: int = 50  # score >= umbral -> imagen rechazada

    model_config = ConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
