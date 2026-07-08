"""Rutas de auditoría (ADMIN y AUDITOR)."""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.application.services.auditoria_service import AuditoriaService
from app.core.database import get_db
from app.domain.enums import Rol
from app.domain.schemas import AuditoriaSalida
from app.infrastructure.db.models import UsuarioDB

router = APIRouter(prefix="/auditoria", tags=["Auditoría"])


@router.get("/", response_model=list[AuditoriaSalida])
def listar_auditoria(
    usuario: Optional[str] = None,
    db: Session = Depends(get_db),
    _: UsuarioDB = Depends(require_roles(Rol.ADMIN, Rol.AUDITOR)),
):
    return AuditoriaService(db).listar(usuario=usuario)
