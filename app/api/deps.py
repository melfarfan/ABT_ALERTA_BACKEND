"""Dependencias FastAPI: sesión de BD, usuario actual y control por rol."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import CredencialesInvalidasError
from app.core.security import decode_access_token
from app.domain.enums import Rol
from app.infrastructure.db.models import UsuarioDB
from app.infrastructure.db.repositories.usuario_repository import UsuarioRepository

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> UsuarioDB:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Token de autenticación requerido")
    try:
        payload = decode_access_token(credentials.credentials)
    except CredencialesInvalidasError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc

    usuario = UsuarioRepository(db).por_username(payload.get("sub", ""))
    if not usuario or not usuario.activo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Usuario inactivo o inexistente")
    return usuario


def require_roles(*roles: Rol):
    """Factory de dependencia: exige que el usuario tenga uno de los roles."""
    permitidos = {r.value for r in roles}

    def _verificar(usuario: UsuarioDB = Depends(get_current_user)) -> UsuarioDB:
        if usuario.rol not in permitidos:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Rol '{usuario.rol}' sin permiso para esta acción",
            )
        return usuario

    return _verificar
