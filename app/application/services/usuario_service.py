"""Servicio de gestión de usuarios."""
from sqlalchemy.orm import Session

from app.core.exceptions import UsuarioError, UsuarioYaExisteError
from app.core.security import hash_password
from app.domain.schemas import UsuarioActualizar, UsuarioCrear, UsuarioSalida
from app.infrastructure.db.models import UsuarioDB
from app.infrastructure.db.repositories.usuario_repository import UsuarioRepository


class UsuarioService:
    def __init__(self, db: Session):
        self._repo = UsuarioRepository(db)

    def crear(self, datos: UsuarioCrear) -> UsuarioSalida:
        if self._repo.por_username(datos.username):
            raise UsuarioYaExisteError(f"Username '{datos.username}' ya existe")
        if self._repo.por_email(datos.email):
            raise UsuarioYaExisteError(f"Email '{datos.email}' ya registrado")

        usuario = UsuarioDB(
            username=datos.username,
            email=datos.email,
            password_hash=hash_password(datos.password),
            nombre_completo=datos.nombre_completo,
            rol=datos.rol.value,
            telefono=datos.telefono,
            institucion=datos.institucion,
        )
        return UsuarioSalida.model_validate(self._repo.guardar(usuario))

    def listar(self) -> list[UsuarioSalida]:
        return [UsuarioSalida.model_validate(u) for u in self._repo.listar()]

    def actualizar(self, usuario_id: int, cambios: UsuarioActualizar) -> UsuarioSalida:
        usuario = self._repo.por_id(usuario_id)
        if not usuario:
            raise UsuarioError(f"Usuario {usuario_id} no encontrado")

        for campo, valor in cambios.model_dump(exclude_none=True).items():
            setattr(usuario, campo, valor.value if hasattr(valor, "value") else valor)
        return UsuarioSalida.model_validate(self._repo.guardar(usuario))
