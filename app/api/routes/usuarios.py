"""Rutas de gestión de usuarios (solo ADMIN)."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.application.services.auditoria_service import AuditoriaService
from app.application.services.usuario_service import UsuarioService
from app.core.database import get_db
from app.core.exceptions import UsuarioError, UsuarioYaExisteError
from app.domain.enums import AccionAuditoria, Rol
from app.domain.schemas import UsuarioActualizar, UsuarioCrear, UsuarioSalida
from app.infrastructure.db.models import UsuarioDB

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.post("/", response_model=UsuarioSalida,
             status_code=status.HTTP_201_CREATED)
def crear_usuario(
    datos: UsuarioCrear,
    request: Request,
    db: Session = Depends(get_db),
    actual: UsuarioDB = Depends(require_roles(Rol.ADMIN)),
):
    try:
        usuario = UsuarioService(db).crear(datos)
    except UsuarioYaExisteError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    AuditoriaService(db).registrar(
        usuario=actual.username, accion=AccionAuditoria.CREAR,
        recurso=f"/usuarios/{usuario.id}",
        detalle=f"Usuario '{usuario.username}' rol {usuario.rol.value}",
        ip=request.client.host if request.client else None,
    )
    return usuario


@router.get("/", response_model=list[UsuarioSalida])
def listar_usuarios(
    db: Session = Depends(get_db),
    _: UsuarioDB = Depends(require_roles(Rol.ADMIN, Rol.AUDITOR)),
):
    return UsuarioService(db).listar()


@router.patch("/{usuario_id}", response_model=UsuarioSalida)
def actualizar_usuario(
    usuario_id: int,
    cambios: UsuarioActualizar,
    request: Request,
    db: Session = Depends(get_db),
    actual: UsuarioDB = Depends(require_roles(Rol.ADMIN)),
):
    try:
        usuario = UsuarioService(db).actualizar(usuario_id, cambios)
    except UsuarioError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    AuditoriaService(db).registrar(
        usuario=actual.username, accion=AccionAuditoria.ACTUALIZAR,
        recurso=f"/usuarios/{usuario_id}",
        detalle=str(cambios.model_dump(exclude_none=True)),
        ip=request.client.host if request.client else None,
    )
    return usuario
