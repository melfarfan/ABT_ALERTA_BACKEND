"""Tests del pipeline multi-agente (con agentes fake, sin red ni Ollama)."""
from typing import Optional

from app.application.pipeline import DenunciaPipeline
from app.domain.enums import Canal, Categoria, EstadoTicket, Prioridad
from app.domain.interfaces import (
    AgenteGeoespacial, AgenteVision, AlmacenEvidencias, ResultadoGeo,
    ResultadoVision,
)
from app.domain.schemas import (
    AreaProtegidaInfo, DenunciaCrear, VerificacionFirms,
)
from app.infrastructure.agents.derivation_agent import DerivationAgent
from app.infrastructure.agents.triage_agent import TriageAgentKeywords
from app.infrastructure.db.models import DenunciaDB, EvidenciaDB
from tests.test_derivacion import NotificadorFake


class VisionFake(AgenteVision):
    def __init__(self, es_autentica=True, tipo=Categoria.INCENDIO):
        self._resultado = ResultadoVision(
            es_autentica=es_autentica,
            score_fraude=0 if es_autentica else 90,
            razon_autenticidad="fake" if es_autentica else "imagen descargada",
            tipo_evento=tipo if es_autentica else Categoria.OTRO,
            confianza=0.9,
            descripcion="llamas y humo denso",
        )

    def analizar(self, imagen, metadata):
        return self._resultado


class GeoFake(AgenteGeoespacial):
    def __init__(self, confirmado=True, en_area=True):
        self._geo = ResultadoGeo(
            firms=VerificacionFirms(verificado=True, confirmado=confirmado,
                                    focos_cercanos=2, detalle="fake"),
            area_protegida=AreaProtegidaInfo(
                en_area_protegida=en_area,
                nombre_area="PN Test" if en_area else None,
            ),
            prioridad_sugerida=(
                Prioridad.CRITICA if confirmado and en_area else None
            ),
        )

    def verificar(self, latitud, longitud, categoria):
        return self._geo


class AlmacenFake(AlmacenEvidencias):
    def __init__(self):
        self.guardados = []

    def guardar(self, nombre, datos, content_type="image/jpeg"):
        self.guardados.append(nombre)
        return f"minio://test/{nombre}"

    def disponible(self):
        return True


def _pipeline(db, vision=None, geo=None, almacen=None):
    return DenunciaPipeline(
        db=db,
        agente_vision=vision or VisionFake(),
        agente_triage=TriageAgentKeywords(),
        agente_geo=geo or GeoFake(),
        agente_derivacion=DerivationAgent(notificadores=[NotificadorFake()]),
        almacen=almacen or AlmacenFake(),
    )


DENUNCIA_INCENDIO = DenunciaCrear(
    canal=Canal.TELEGRAM,
    descripcion="Incendio forestal con llamas cerca de la comunidad",
    latitud=-13.5, longitud=-68.5,
)


def test_pipeline_completo_incendio(db):
    resultado = _pipeline(db).procesar(
        DENUNCIA_INCENDIO, imagen=b"fotofake", imagen_metadata={"filename": "f.jpg"}
    )
    assert resultado.ticket_id.startswith("ABT-")
    assert resultado.categoria == Categoria.INCENDIO
    assert resultado.prioridad == Prioridad.CRITICA  # FIRMS + área protegida
    assert resultado.evidencia_guardada
    assert resultado.derivado_a is not None

    denuncia = db.get(DenunciaDB, resultado.ticket_id)
    assert denuncia.estado == EstadoTicket.DERIVADA.value
    assert denuncia.en_area_protegida


def test_imagen_falsa_se_rechaza_y_no_va_a_minio(db):
    almacen = AlmacenFake()
    resultado = _pipeline(
        db, vision=VisionFake(es_autentica=False), almacen=almacen
    ).procesar(DENUNCIA_INCENDIO, imagen=b"descargada",
               imagen_metadata={"filename": "screenshot.jpg"})
    assert resultado.evidencia_rechazada is not None
    assert not resultado.evidencia_guardada
    assert almacen.guardados == []
    assert db.query(EvidenciaDB).count() == 0


def test_imagen_real_con_fuego_se_guarda_en_minio(db):
    almacen = AlmacenFake()
    resultado = _pipeline(db, almacen=almacen).procesar(
        DENUNCIA_INCENDIO, imagen=b"fotoreal", imagen_metadata={}
    )
    assert resultado.evidencia_guardada
    assert len(almacen.guardados) == 1
    evidencia = db.query(EvidenciaDB).one()
    assert evidencia.ticket_id == resultado.ticket_id


def test_denuncia_no_clasificable_no_se_deriva(db):
    resultado = _pipeline(db).procesar(DenunciaCrear(
        canal=Canal.WEB,
        descripcion="Consulta general sobre permisos",
        latitud=-17.78, longitud=-63.18,
    ))
    assert resultado.categoria == Categoria.OTRO
    assert resultado.derivado_a is None
