"""Repositorio de auditoría."""
from typing import Optional

from sqlalchemy.orm import Session

from app.infrastructure.db.models import AuditoriaDB


class AuditoriaRepository:
    def __init__(self, db: Session):
        self._db = db

    def registrar(self, registro: AuditoriaDB) -> AuditoriaDB:
        self._db.add(registro)
        self._db.commit()
        return registro

    def listar(
        self, usuario: Optional[str] = None, limit: int = 200
    ) -> list[AuditoriaDB]:
        query = self._db.query(AuditoriaDB)
        if usuario:
            query = query.filter(AuditoriaDB.usuario == usuario)
        return query.order_by(AuditoriaDB.creado_en.desc()).limit(limit).all()
