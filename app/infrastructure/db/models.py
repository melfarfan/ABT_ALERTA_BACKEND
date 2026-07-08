"""Modelos SQLAlchemy (persistencia PostgreSQL)."""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UsuarioDB(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    nombre_completo = Column(String(120), nullable=False)
    rol = Column(String(20), nullable=False, default="operador")
    telefono = Column(String(20))
    institucion = Column(String(120))       # para rol INSTITUCION (líneas 800)
    activo = Column(Boolean, default=True, nullable=False)
    creado_en = Column(DateTime, default=_utcnow, nullable=False)


class DenunciaDB(Base):
    __tablename__ = "denuncias"

    ticket_id = Column(String(20), primary_key=True)
    canal = Column(String(20), nullable=False)
    categoria = Column(String(20), nullable=False, index=True)
    estado = Column(String(20), nullable=False, default="recibida", index=True)
    prioridad = Column(String(10), nullable=False, index=True)
    descripcion = Column(Text, nullable=False)
    latitud = Column(Float, nullable=False)
    longitud = Column(Float, nullable=False)
    nombre_denunciante = Column(String(100), default="Anónimo")
    telefono_denunciante = Column(String(20))
    resumen_ia = Column(Text)
    en_area_protegida = Column(Boolean, default=False, nullable=False)
    nombre_area_protegida = Column(String(200))
    firms_confirmado = Column(Boolean)
    firms_detalle = Column(Text)
    hash_evidencia = Column(String(64))     # cadena de custodia SHA-256
    creado_en = Column(DateTime, default=_utcnow, nullable=False, index=True)

    evidencias = relationship("EvidenciaDB", back_populates="denuncia")
    derivaciones = relationship("DerivacionDB", back_populates="denuncia")
    comentarios = relationship("ComentarioDB", back_populates="denuncia")


class EvidenciaDB(Base):
    __tablename__ = "evidencias"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String(20), ForeignKey("denuncias.ticket_id"), nullable=False)
    uri = Column(String(300), nullable=False)          # minio://bucket/objeto
    content_type = Column(String(50), default="image/jpeg")
    sha256 = Column(String(64), nullable=False)
    es_autentica = Column(Boolean, default=True)
    analisis_vision = Column(Text)                     # JSON del agente de visión
    creado_en = Column(DateTime, default=_utcnow, nullable=False)

    denuncia = relationship("DenunciaDB", back_populates="evidencias")


class DerivacionDB(Base):
    __tablename__ = "derivaciones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String(20), ForeignKey("denuncias.ticket_id"), nullable=False)
    categoria = Column(String(20), nullable=False)
    telefono_destino = Column(String(20), nullable=False)
    modo_envio = Column(String(30), nullable=False)
    exitoso = Column(Boolean, default=False, nullable=False)
    mensaje = Column(Text, nullable=False)
    firms_confirmado = Column(Boolean)
    creado_en = Column(DateTime, default=_utcnow, nullable=False, index=True)

    denuncia = relationship("DenunciaDB", back_populates="derivaciones")


class ComentarioDB(Base):
    __tablename__ = "comentarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String(20), ForeignKey("denuncias.ticket_id"), nullable=False)
    autor = Column(String(50), nullable=False)
    contenido = Column(Text, nullable=False)
    creado_en = Column(DateTime, default=_utcnow, nullable=False)

    denuncia = relationship("DenunciaDB", back_populates="comentarios")


class AuditoriaDB(Base):
    __tablename__ = "auditoria"

    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario = Column(String(50), nullable=False, index=True)
    accion = Column(String(20), nullable=False)
    recurso = Column(String(200), nullable=False)
    detalle = Column(Text)
    ip = Column(String(45))
    creado_en = Column(DateTime, default=_utcnow, nullable=False, index=True)
