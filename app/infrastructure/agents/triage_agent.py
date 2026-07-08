"""Agente de triage: clasifica la denuncia y asigna prioridad base.

Núcleo determinista por palabras clave (siempre disponible y testeable);
el resultado del agente de visión tiene prioridad si es concluyente.
"""
import logging
from typing import Optional

from app.domain.enums import Categoria, Prioridad
from app.domain.interfaces import AgenteTriage, ResultadoTriage

logger = logging.getLogger(__name__)

PALABRAS_DESMONTE = (
    "desmonte", "desmontando", "desmontaron", "deforestacion", "deforestación",
    "tala", "talando", "talaron", "motosierra", "tronco", "troncos",
    "maquinaria", "topadora", "bulldozer", "chaqueo", "despeje", "despejado",
)
PALABRAS_INCENDIO = (
    "incendio", "fuego", "humo", "quema", "quemando", "llama", "llamas",
    "ardiendo", "incendiando", "fogata",
)
PALABRAS_URGENCIA = (
    "urgente", "emergencia", "casas", "viviendas", "personas", "comunidad",
    "escuela", "grande", "descontrolado", "rapido", "rápido",
)


class TriageAgentKeywords(AgenteTriage):
    def clasificar(
        self, descripcion: str, categoria_imagen: Optional[Categoria] = None
    ) -> ResultadoTriage:
        texto = (descripcion or "").lower()

        detectadas_desmonte = [p for p in PALABRAS_DESMONTE if p in texto]
        detectadas_incendio = [p for p in PALABRAS_INCENDIO if p in texto]

        categoria = self._resolver_categoria(
            categoria_imagen, detectadas_desmonte, detectadas_incendio
        )
        prioridad = self._prioridad_base(categoria, texto)

        return ResultadoTriage(
            categoria=categoria,
            prioridad=prioridad,
            resumen=self._resumen(categoria, detectadas_desmonte + detectadas_incendio),
            palabras_detectadas=detectadas_desmonte + detectadas_incendio,
        )

    @staticmethod
    def _resolver_categoria(
        categoria_imagen: Optional[Categoria],
        desmonte: list[str],
        incendio: list[str],
    ) -> Categoria:
        # La evidencia visual concluyente manda sobre el texto
        if categoria_imagen in (Categoria.DESMONTE, Categoria.INCENDIO):
            return categoria_imagen
        if not desmonte and not incendio:
            return Categoria.OTRO
        return Categoria.DESMONTE if len(desmonte) >= len(incendio) else Categoria.INCENDIO

    @staticmethod
    def _prioridad_base(categoria: Categoria, texto: str) -> Prioridad:
        if categoria == Categoria.OTRO:
            return Prioridad.BAJA
        if any(p in texto for p in PALABRAS_URGENCIA):
            return Prioridad.ALTA
        return Prioridad.ALTA if categoria == Categoria.INCENDIO else Prioridad.MEDIA

    @staticmethod
    def _resumen(categoria: Categoria, palabras: list[str]) -> str:
        if categoria == Categoria.OTRO:
            return "No clasificable como desmonte ni incendio"
        detalle = f" (palabras clave: {', '.join(palabras)})" if palabras else ""
        return f"Clasificada como {categoria.value}{detalle}"
