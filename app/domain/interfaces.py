"""Puertos del dominio (Dependency Inversion Principle).

Las capas de aplicación dependen de estas abstracciones; las implementaciones
concretas (Ollama, NASA FIRMS, MinIO, Telethon...) viven en infrastructure.
"""
from abc import ABC, abstractmethod
from typing import Optional

from pydantic import BaseModel

from app.domain.enums import Categoria, Prioridad
from app.domain.schemas import AreaProtegidaInfo, VerificacionFirms


# ------------------------------------------------------------- Agente visión
class ResultadoVision(BaseModel):
    es_autentica: bool
    score_fraude: int              # 0-100 (>= umbral -> rechazada)
    razon_autenticidad: str
    tipo_evento: Categoria
    confianza: float               # 0.0 - 1.0
    descripcion: str


class AgenteVision(ABC):
    """Verifica autenticidad de la imagen y detecta el tipo de evento."""

    @abstractmethod
    def analizar(self, imagen: bytes, metadata: dict) -> ResultadoVision: ...


# ------------------------------------------------------------- Agente triage
class ResultadoTriage(BaseModel):
    categoria: Categoria
    prioridad: Prioridad
    resumen: str
    palabras_detectadas: list[str] = []


class AgenteTriage(ABC):
    """Clasifica la denuncia (desmonte/incendio) y asigna prioridad base."""

    @abstractmethod
    def clasificar(
        self, descripcion: str, categoria_imagen: Optional[Categoria] = None
    ) -> ResultadoTriage: ...


# --------------------------------------------------------- Agente geoespacial
class ResultadoGeo(BaseModel):
    firms: VerificacionFirms
    area_protegida: AreaProtegidaInfo
    prioridad_sugerida: Optional[Prioridad] = None


class AgenteGeoespacial(ABC):
    """Verifica focos de calor (NASA FIRMS) y áreas protegidas."""

    @abstractmethod
    def verificar(self, latitud: float, longitud: float,
                  categoria: Categoria) -> ResultadoGeo: ...


# ------------------------------------------------------------- Notificadores
class Notificador(ABC):
    """Canal de salida para derivar una denuncia a un responsable."""

    @property
    @abstractmethod
    def modo(self) -> str: ...

    @abstractmethod
    def enviar(self, destino: dict, mensaje: str) -> bool:
        """destino: {'telefono': ..., 'chat_id': ..., 'correo': ...}"""


# ------------------------------------------------------------- Almacenamiento
class AlmacenEvidencias(ABC):
    @abstractmethod
    def guardar(self, nombre: str, datos: bytes, content_type: str) -> str:
        """Guarda la evidencia y devuelve su URI."""

    @abstractmethod
    def disponible(self) -> bool: ...
