"""Esquemas Pydantic (contratos de entrada/salida de la API)."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import Canal, Categoria, EstadoTicket, Prioridad, Rol

# ---------------------------------------------------------------- usuarios
class UsuarioCrear(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)
    nombre_completo: str
    rol: Rol = Rol.OPERADOR
    telefono: Optional[str] = None
    institucion: Optional[str] = None  # p.ej. "COEM 800-12-5700"


class UsuarioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    nombre_completo: str
    rol: Rol
    telefono: Optional[str]
    institucion: Optional[str]
    activo: bool
    creado_en: datetime


class UsuarioActualizar(BaseModel):
    nombre_completo: Optional[str] = None
    rol: Optional[Rol] = None
    telefono: Optional[str] = None
    institucion: Optional[str] = None
    activo: Optional[bool] = None


class LoginEntrada(BaseModel):
    username: str
    password: str


class TokenSalida(BaseModel):
    access_token: str
    token_type: str = "bearer"
    rol: Rol
    username: str


# ---------------------------------------------------------------- denuncias
class DenunciaCrear(BaseModel):
    canal: Canal = Canal.WEB
    descripcion: str = Field(min_length=5)
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    nombre_denunciante: str = "Anónimo"
    telefono_denunciante: Optional[str] = None


class VerificacionFirms(BaseModel):
    verificado: bool = False
    confirmado: bool = False
    focos_cercanos: int = 0
    distancia_km: Optional[float] = None
    detalle: str = ""


class AreaProtegidaInfo(BaseModel):
    en_area_protegida: bool = False
    nombre_area: Optional[str] = None


class DenunciaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    canal: Canal
    categoria: Categoria
    estado: EstadoTicket
    prioridad: Prioridad
    descripcion: str
    latitud: float
    longitud: float
    nombre_denunciante: str
    resumen_ia: Optional[str]
    en_area_protegida: bool
    nombre_area_protegida: Optional[str]
    firms_confirmado: Optional[bool]
    firms_detalle: Optional[str]
    hash_evidencia: Optional[str]
    creado_en: datetime


class DenunciaEstadoActualizar(BaseModel):
    estado: EstadoTicket
    comentario: Optional[str] = None


class ComentarioCrear(BaseModel):
    contenido: str = Field(min_length=1)


class ComentarioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: str
    autor: str
    contenido: str
    creado_en: datetime


# ---------------------------------------------------------------- pipeline
class ResultadoPipeline(BaseModel):
    """Respuesta al denunciante tras procesar la denuncia."""
    ticket_id: str
    categoria: Categoria
    prioridad: Prioridad
    mensaje: str
    derivado_a: Optional[str] = None       # teléfono del responsable
    modo_envio: Optional[str] = None
    firms: Optional[VerificacionFirms] = None
    area_protegida: Optional[AreaProtegidaInfo] = None
    evidencia_guardada: bool = False
    evidencia_rechazada: Optional[str] = None  # razón del rechazo


# ---------------------------------------------------------------- derivación
class DerivacionSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: str
    categoria: Categoria
    telefono_destino: str
    modo_envio: str
    exitoso: bool
    mensaje: str
    creado_en: datetime


# ---------------------------------------------------------------- auditoría
class AuditoriaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario: str
    accion: str
    recurso: str
    detalle: Optional[str]
    ip: Optional[str]
    creado_en: datetime
