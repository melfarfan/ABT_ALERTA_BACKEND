"""Repositorio de usuarios."""
from typing import Optional

from sqlalchemy.orm import Session

from app.infrastructure.db.models import UsuarioDB


class UsuarioRepository:
    def __init__(self, db: Session):
        self._db = db

    def guardar(self, usuario: UsuarioDB) -> UsuarioDB:
        self._db.add(usuario)
        self._db.commit()
        self._db.refresh(usuario)
        return usuario

    def por_username(self, username: str) -> Optional[UsuarioDB]:
        return self._db.query(UsuarioDB).filter(
            UsuarioDB.username == username
        ).first()

    def por_email(self, email: str) -> Optional[UsuarioDB]:
        return self._db.query(UsuarioDB).filter(UsuarioDB.email == email).first()

    def por_id(self, usuario_id: int) -> Optional[UsuarioDB]:
        return self._db.get(UsuarioDB, usuario_id)

    def listar(self) -> list[UsuarioDB]:
        return self._db.query(UsuarioDB).order_by(UsuarioDB.creado_en.desc()).all()
