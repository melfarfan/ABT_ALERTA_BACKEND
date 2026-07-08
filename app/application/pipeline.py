"""Pipeline multi-agente de procesamiento de denuncias (LangGraph).

Flujo:

    [vision]* ──► triage ──► geo ──► crear_ticket ──► guardar_evidencia* ──► derivar
        * solo si la denuncia trae imagen / la imagen fue aceptada

  - vision:   ¿la foto es real? ¿muestra fuego o desmonte?
  - triage:   clasifica desmonte/incendio y prioridad base
  - geo:      NASA FIRMS (incendios) + geobase de áreas protegidas
  - ticket:   persiste la denuncia con hash de custodia (SHA-256)
  - evidencia: SOLO se guarda en MinIO si la imagen es auténtica y relevante
  - derivar:  Telegram directo al responsable según categoría
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import Optional, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.domain.enums import Canal, Categoria, EstadoTicket, Prioridad
from app.domain.interfaces import (
    AgenteGeoespacial, AgenteTriage, AgenteVision, AlmacenEvidencias,
    ResultadoGeo, ResultadoTriage, ResultadoVision,
)
from app.domain.schemas import DenunciaCrear, ResultadoPipeline
from app.infrastructure.agents.derivation_agent import (
    DerivationAgent, ResultadoDerivacion,
)
from app.infrastructure.db.models import DenunciaDB, DerivacionDB, EvidenciaDB
from app.infrastructure.db.repositories.denuncia_repository import (
    DenunciaRepository,
)

logger = logging.getLogger(__name__)

_PRIORIDAD_ORDEN = {
    Prioridad.BAJA: 0, Prioridad.MEDIA: 1, Prioridad.ALTA: 2, Prioridad.CRITICA: 3,
}


class EstadoPipeline(TypedDict, total=False):
    entrada: DenunciaCrear
    imagen: Optional[bytes]
    imagen_metadata: dict
    vision: Optional[ResultadoVision]
    triage: ResultadoTriage
    geo: ResultadoGeo
    prioridad_final: Prioridad
    ticket_id: str
    evidencia_guardada: bool
    derivacion: Optional[ResultadoDerivacion]


class DenunciaPipeline:
    """Orquestador: recibe denuncia (texto + imagen opcional), ejecuta los
    agentes y devuelve el resultado consolidado."""

    def __init__(
        self,
        db: Session,
        agente_vision: AgenteVision,
        agente_triage: AgenteTriage,
        agente_geo: AgenteGeoespacial,
        agente_derivacion: DerivationAgent,
        almacen: AlmacenEvidencias,
    ):
        self._repo = DenunciaRepository(db)
        self._vision = agente_vision
        self._triage = agente_triage
        self._geo = agente_geo
        self._derivador = agente_derivacion
        self._almacen = almacen
        self._graph = self._construir_grafo()

    # ------------------------------------------------------------ público
    def procesar(
        self,
        denuncia: DenunciaCrear,
        imagen: Optional[bytes] = None,
        imagen_metadata: Optional[dict] = None,
    ) -> ResultadoPipeline:
        estado: EstadoPipeline = self._graph.invoke({
            "entrada": denuncia,
            "imagen": imagen,
            "imagen_metadata": imagen_metadata or {},
        })
        return self._a_respuesta(estado)

    # -------------------------------------------------------------- nodos
    def _nodo_vision(self, estado: EstadoPipeline) -> dict:
        imagen = estado.get("imagen")
        if not imagen:
            return {"vision": None}
        resultado = self._vision.analizar(imagen, estado.get("imagen_metadata", {}))
        logger.info(
            "[vision] autentica=%s evento=%s (score fraude %d)",
            resultado.es_autentica, resultado.tipo_evento.value,
            resultado.score_fraude,
        )
        return {"vision": resultado}

    def _nodo_triage(self, estado: EstadoPipeline) -> dict:
        vision = estado.get("vision")
        categoria_imagen = (
            vision.tipo_evento if vision and vision.es_autentica else None
        )
        triage = self._triage.clasificar(
            estado["entrada"].descripcion, categoria_imagen
        )
        logger.info("[triage] categoria=%s prioridad=%s",
                    triage.categoria.value, triage.prioridad.value)
        return {"triage": triage}

    def _nodo_geo(self, estado: EstadoPipeline) -> dict:
        entrada = estado["entrada"]
        geo = self._geo.verificar(
            entrada.latitud, entrada.longitud, estado["triage"].categoria
        )
        prioridad = self._max_prioridad(
            estado["triage"].prioridad, geo.prioridad_sugerida
        )
        logger.info(
            "[geo] firms_confirmado=%s area_protegida=%s prioridad=%s",
            geo.firms.confirmado, geo.area_protegida.nombre_area, prioridad.value,
        )
        return {"geo": geo, "prioridad_final": prioridad}

    def _nodo_crear_ticket(self, estado: EstadoPipeline) -> dict:
        entrada, triage, geo = estado["entrada"], estado["triage"], estado["geo"]
        ticket_id = self._generar_ticket_id(entrada)
        denuncia = DenunciaDB(
            ticket_id=ticket_id,
            canal=entrada.canal.value,
            categoria=triage.categoria.value,
            estado=EstadoTicket.RECIBIDA.value,
            prioridad=estado["prioridad_final"].value,
            descripcion=entrada.descripcion,
            latitud=entrada.latitud,
            longitud=entrada.longitud,
            nombre_denunciante=entrada.nombre_denunciante,
            telefono_denunciante=entrada.telefono_denunciante,
            resumen_ia=triage.resumen,
            en_area_protegida=geo.area_protegida.en_area_protegida,
            nombre_area_protegida=geo.area_protegida.nombre_area,
            firms_confirmado=geo.firms.confirmado if geo.firms.verificado else None,
            firms_detalle=geo.firms.detalle,
            hash_evidencia=self._hash_custodia(ticket_id, entrada),
        )
        self._repo.guardar(denuncia)
        logger.info("[ticket] %s creado", ticket_id)
        return {"ticket_id": ticket_id}

    def _nodo_evidencia(self, estado: EstadoPipeline) -> dict:
        """Guarda la imagen en MinIO SOLO si es auténtica y muestra un evento."""
        vision, imagen = estado.get("vision"), estado.get("imagen")
        if not (imagen and vision and vision.es_autentica
                and vision.tipo_evento != Categoria.OTRO):
            return {"evidencia_guardada": False}
        try:
            nombre = (f"{estado['ticket_id']}/"
                      f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg")
            uri = self._almacen.guardar(nombre, imagen, "image/jpeg")
            self._repo.guardar_evidencia(EvidenciaDB(
                ticket_id=estado["ticket_id"],
                uri=uri,
                sha256=hashlib.sha256(imagen).hexdigest(),
                es_autentica=True,
                analisis_vision=json.dumps(vision.model_dump(), default=str,
                                           ensure_ascii=False),
            ))
            logger.info("[evidencia] guardada en %s", uri)
            return {"evidencia_guardada": True}
        except Exception as exc:
            logger.error("[evidencia] no se pudo guardar: %s", exc)
            return {"evidencia_guardada": False}

    def _nodo_derivar(self, estado: EstadoPipeline) -> dict:
        entrada, triage, geo = estado["entrada"], estado["triage"], estado["geo"]
        vision = estado.get("vision")
        derivacion = self._derivador.derivar(
            categoria=triage.categoria,
            descripcion=entrada.descripcion,
            latitud=entrada.latitud,
            longitud=entrada.longitud,
            denunciante=entrada.nombre_denunciante,
            ticket_id=estado["ticket_id"],
            firms=geo.firms,
            area_protegida=geo.area_protegida,
            descripcion_imagen=vision.descripcion if vision else "",
        )
        if derivacion:
            self._repo.guardar_derivacion(DerivacionDB(
                ticket_id=estado["ticket_id"],
                categoria=derivacion.categoria.value,
                telefono_destino=derivacion.telefono_destino,
                modo_envio=derivacion.modo_envio,
                exitoso=derivacion.exitoso,
                mensaje=derivacion.mensaje,
                firms_confirmado=geo.firms.confirmado if geo.firms.verificado else None,
            ))
            denuncia = self._repo.por_ticket(estado["ticket_id"])
            denuncia.estado = EstadoTicket.DERIVADA.value
            self._repo.guardar(denuncia)
            logger.info("[derivar] %s -> %s (%s)", derivacion.categoria.value,
                        derivacion.telefono_destino, derivacion.modo_envio)
        return {"derivacion": derivacion}

    # -------------------------------------------------------------- grafo
    def _construir_grafo(self):
        grafo = StateGraph(EstadoPipeline)
        grafo.add_node("agente_vision", self._nodo_vision)
        grafo.add_node("agente_triage", self._nodo_triage)
        grafo.add_node("agente_geo", self._nodo_geo)
        grafo.add_node("crear_ticket", self._nodo_crear_ticket)
        grafo.add_node("guardar_evidencia", self._nodo_evidencia)
        grafo.add_node("derivar", self._nodo_derivar)

        grafo.set_entry_point("agente_vision")
        grafo.add_edge("agente_vision", "agente_triage")
        grafo.add_edge("agente_triage", "agente_geo")
        grafo.add_edge("agente_geo", "crear_ticket")
        grafo.add_edge("crear_ticket", "guardar_evidencia")
        grafo.add_conditional_edges(
            "guardar_evidencia", self._ruta_derivacion,
            {"derivar": "derivar", "fin": END},
        )
        grafo.add_edge("derivar", END)
        return grafo.compile()

    @staticmethod
    def _ruta_derivacion(estado: EstadoPipeline) -> str:
        derivable = estado["triage"].categoria in (
            Categoria.DESMONTE, Categoria.INCENDIO
        )
        return "derivar" if derivable else "fin"

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _max_prioridad(base: Prioridad,
                       sugerida: Optional[Prioridad]) -> Prioridad:
        if sugerida is None:
            return base
        return max(base, sugerida, key=lambda p: _PRIORIDAD_ORDEN[p])

    @staticmethod
    def _generar_ticket_id(entrada: DenunciaCrear) -> str:
        payload = (f"{entrada.canal}{entrada.latitud}{entrada.longitud}"
                   f"{datetime.now().isoformat()}")
        return f"ABT-{hashlib.sha256(payload.encode()).hexdigest()[:8].upper()}"

    @staticmethod
    def _hash_custodia(ticket_id: str, entrada: DenunciaCrear) -> str:
        datos = (f"{ticket_id}{entrada.descripcion}"
                 f"{entrada.latitud}{entrada.longitud}")
        return hashlib.sha256(datos.encode()).hexdigest()

    def _a_respuesta(self, estado: EstadoPipeline) -> ResultadoPipeline:
        triage = estado["triage"]
        geo = estado["geo"]
        vision = estado.get("vision")
        derivacion = estado.get("derivacion")

        mensaje = f"Denuncia registrada. {triage.resumen}."
        if derivacion and derivacion.exitoso:
            mensaje += f" Derivada a {derivacion.telefono_destino}."

        return ResultadoPipeline(
            ticket_id=estado["ticket_id"],
            categoria=triage.categoria,
            prioridad=estado["prioridad_final"],
            mensaje=mensaje,
            derivado_a=derivacion.telefono_destino if derivacion else None,
            modo_envio=derivacion.modo_envio if derivacion else None,
            firms=geo.firms,
            area_protegida=geo.area_protegida,
            evidencia_guardada=estado.get("evidencia_guardada", False),
            evidencia_rechazada=(
                vision.razon_autenticidad
                if vision and not vision.es_autentica else None
            ),
        )
