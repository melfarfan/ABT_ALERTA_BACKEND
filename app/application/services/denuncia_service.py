"""Servicio de denuncias: consultas y seguimiento del ticket."""
import hashlib
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import DenunciaNoEncontradaError
from app.domain.schemas import (
    ComentarioSalida, DenunciaEstadoActualizar, DenunciaSalida,
    DerivacionSalida,
)
from app.infrastructure.db.models import ComentarioDB
from app.infrastructure.db.repositories.denuncia_repository import (
    DenunciaRepository,
)


class DenunciaService:
    def __init__(self, db: Session):
        self._repo = DenunciaRepository(db)

    def obtener(self, ticket_id: str) -> DenunciaSalida:
        denuncia = self._repo.por_ticket(ticket_id)
        if not denuncia:
            raise DenunciaNoEncontradaError(f"Ticket {ticket_id} no existe")
        return DenunciaSalida.model_validate(denuncia)

    def listar(self, categoria: Optional[str] = None,
               estado: Optional[str] = None) -> list[DenunciaSalida]:
        return [
            DenunciaSalida.model_validate(d)
            for d in self._repo.listar(categoria=categoria, estado=estado)
        ]

    def actualizar_estado(
        self, ticket_id: str, cambio: DenunciaEstadoActualizar, autor: str
    ) -> DenunciaSalida:
        denuncia = self._repo.por_ticket(ticket_id)
        if not denuncia:
            raise DenunciaNoEncontradaError(f"Ticket {ticket_id} no existe")
        denuncia.estado = cambio.estado.value
        self._repo.guardar(denuncia)
        if cambio.comentario:
            self.comentar(ticket_id, autor, cambio.comentario)
        return DenunciaSalida.model_validate(denuncia)

    def comentar(self, ticket_id: str, autor: str,
                 contenido: str) -> ComentarioSalida:
        if not self._repo.por_ticket(ticket_id):
            raise DenunciaNoEncontradaError(f"Ticket {ticket_id} no existe")
        comentario = self._repo.guardar_comentario(ComentarioDB(
            ticket_id=ticket_id, autor=autor, contenido=contenido,
        ))
        return ComentarioSalida.model_validate(comentario)

    def comentarios(self, ticket_id: str) -> list[ComentarioSalida]:
        return [
            ComentarioSalida.model_validate(c)
            for c in self._repo.comentarios_de(ticket_id)
        ]

    def derivaciones(self) -> list[DerivacionSalida]:
        return [
            DerivacionSalida.model_validate(d)
            for d in self._repo.listar_derivaciones()
        ]

    def verificar_integridad(self, ticket_id: str) -> dict:
        """Recalcula el hash de custodia y lo compara con el guardado."""
        denuncia = self._repo.por_ticket(ticket_id)
        if not denuncia:
            raise DenunciaNoEncontradaError(f"Ticket {ticket_id} no existe")
        datos = (f"{denuncia.ticket_id}{denuncia.descripcion}"
                 f"{denuncia.latitud}{denuncia.longitud}")
        recalculado = hashlib.sha256(datos.encode()).hexdigest()
        return {
            "ticket_id": ticket_id,
            "hash_guardado": denuncia.hash_evidencia,
            "hash_recalculado": recalculado,
            "integro": denuncia.hash_evidencia == recalculado,
        }

    def estadisticas(self) -> dict:
        return self._repo.estadisticas()
