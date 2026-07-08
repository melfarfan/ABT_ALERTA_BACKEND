"""Repositorio de denuncias, evidencias, derivaciones y comentarios."""
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.infrastructure.db.models import (
    ComentarioDB, DenunciaDB, DerivacionDB, EvidenciaDB,
)


class DenunciaRepository:
    def __init__(self, db: Session):
        self._db = db

    # --- denuncias ---
    def guardar(self, denuncia: DenunciaDB) -> DenunciaDB:
        self._db.add(denuncia)
        self._db.commit()
        self._db.refresh(denuncia)
        return denuncia

    def por_ticket(self, ticket_id: str) -> Optional[DenunciaDB]:
        return self._db.get(DenunciaDB, ticket_id)

    def listar(
        self,
        categoria: Optional[str] = None,
        estado: Optional[str] = None,
        limit: int = 100,
    ) -> list[DenunciaDB]:
        query = self._db.query(DenunciaDB)
        if categoria:
            query = query.filter(DenunciaDB.categoria == categoria)
        if estado:
            query = query.filter(DenunciaDB.estado == estado)
        return query.order_by(DenunciaDB.creado_en.desc()).limit(limit).all()

    def estadisticas(self) -> dict:
        total = self._db.query(func.count(DenunciaDB.ticket_id)).scalar() or 0
        por_categoria = dict(
            self._db.query(DenunciaDB.categoria, func.count())
            .group_by(DenunciaDB.categoria).all()
        )
        por_estado = dict(
            self._db.query(DenunciaDB.estado, func.count())
            .group_by(DenunciaDB.estado).all()
        )
        por_prioridad = dict(
            self._db.query(DenunciaDB.prioridad, func.count())
            .group_by(DenunciaDB.prioridad).all()
        )
        return {
            "total": total,
            "por_categoria": por_categoria,
            "por_estado": por_estado,
            "por_prioridad": por_prioridad,
        }

    # --- evidencias ---
    def guardar_evidencia(self, evidencia: EvidenciaDB) -> EvidenciaDB:
        self._db.add(evidencia)
        self._db.commit()
        self._db.refresh(evidencia)
        return evidencia

    # --- derivaciones ---
    def guardar_derivacion(self, derivacion: DerivacionDB) -> DerivacionDB:
        self._db.add(derivacion)
        self._db.commit()
        self._db.refresh(derivacion)
        return derivacion

    def listar_derivaciones(self, limit: int = 100) -> list[DerivacionDB]:
        return (
            self._db.query(DerivacionDB)
            .order_by(DerivacionDB.creado_en.desc())
            .limit(limit).all()
        )

    # --- comentarios ---
    def guardar_comentario(self, comentario: ComentarioDB) -> ComentarioDB:
        self._db.add(comentario)
        self._db.commit()
        self._db.refresh(comentario)
        return comentario

    def comentarios_de(self, ticket_id: str) -> list[ComentarioDB]:
        return (
            self._db.query(ComentarioDB)
            .filter(ComentarioDB.ticket_id == ticket_id)
            .order_by(ComentarioDB.creado_en.asc()).all()
        )
