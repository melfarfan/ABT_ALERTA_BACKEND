"""Rutas de autenticación."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.application.services.auditoria_service import AuditoriaService
from app.application.services.auth_service import AuthService
from app.core.database import get_db
from app.core.exceptions import CredencialesInvalidasError
from app.domain.enums import AccionAuditoria
from app.domain.schemas import LoginEntrada, TokenSalida

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=TokenSalida)
def login(credenciales: LoginEntrada, request: Request,
          db: Session = Depends(get_db)):
    try:
        token = AuthService(db).login(credenciales)
    except CredencialesInvalidasError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc

    AuditoriaService(db).registrar(
        usuario=credenciales.username,
        accion=AccionAuditoria.LOGIN,
        recurso="/auth/login",
        ip=request.client.host if request.client else None,
    )
    return token
