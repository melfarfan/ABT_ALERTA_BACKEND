"""Servicio de auditoría: registra toda acción relevante del sistema."""
from typing import Optional

from sqlalchemy.orm import Session

from app.domain.enums import AccionAuditoria
from app.domain.schemas import AuditoriaSalida
from app.infrastructure.db.models import AuditoriaDB
from app.infrastructure.db.repositories.auditoria_repository import (
    AuditoriaRepository,
)


class AuditoriaService:
    def __init__(self, db: Session):
        self._repo = AuditoriaRepository(db)

    def registrar(
        self,
        usuario: str,
        accion: AccionAuditoria,
        recurso: str,
        detalle: Optional[str] = None,
        ip: Optional[str] = None,
    ) -> None:
        self._repo.registrar(AuditoriaDB(
            usuario=usuario,
            accion=accion.value,
            recurso=recurso,
            detalle=detalle,
            ip=ip,
        ))

    def listar(self, usuario: Optional[str] = None) -> list[AuditoriaSalida]:
        return [
            AuditoriaSalida.model_validate(r)
            for r in self._repo.listar(usuario=usuario)
        ]
