"""Rutas de derivaciones (historial de envíos a responsables)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.application.services.denuncia_service import DenunciaService
from app.core.database import get_db
from app.domain.schemas import DerivacionSalida
from app.infrastructure.db.models import UsuarioDB

router = APIRouter(prefix="/derivaciones", tags=["Derivaciones"])


@router.get("/", response_model=list[DerivacionSalida])
def listar_derivaciones(db: Session = Depends(get_db),
                        _: UsuarioDB = Depends(get_current_user)):
    return DenunciaService(db).derivaciones()
