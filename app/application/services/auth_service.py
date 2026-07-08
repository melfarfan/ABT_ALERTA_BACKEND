"""Servicio de autenticación (login + emisión de JWT)."""
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.core.exceptions import CredencialesInvalidasError
from app.domain.schemas import LoginEntrada, TokenSalida
from app.infrastructure.db.repositories.usuario_repository import UsuarioRepository


class AuthService:
    def __init__(self, db: Session):
        self._usuarios = UsuarioRepository(db)

    def login(self, credenciales: LoginEntrada) -> TokenSalida:
        usuario = self._usuarios.por_username(credenciales.username)
        if not usuario or not usuario.activo:
            raise CredencialesInvalidasError("Usuario o contraseña incorrectos")
        if not verify_password(credenciales.password, usuario.password_hash):
            raise CredencialesInvalidasError("Usuario o contraseña incorrectos")

        token = create_access_token(subject=usuario.username, rol=usuario.rol)
        return TokenSalida(access_token=token, rol=usuario.rol,
                           username=usuario.username)
