"""Fábrica del pipeline multi-agente (composición de dependencias)."""
from sqlalchemy.orm import Session

from app.application.pipeline import DenunciaPipeline
from app.infrastructure.agents.derivation_agent import DerivationAgent
from app.infrastructure.agents.geo_agent import GeoAgentFirms
from app.infrastructure.agents.triage_agent import TriageAgentKeywords
from app.infrastructure.agents.vision_agent import VisionAgentOllama
from app.infrastructure.storage.minio_storage import MinIOStorage


def crear_pipeline(db: Session) -> DenunciaPipeline:
    """Punto único de composición: aquí se eligen las implementaciones."""
    return DenunciaPipeline(
        db=db,
        agente_vision=VisionAgentOllama(),
        agente_triage=TriageAgentKeywords(),
        agente_geo=GeoAgentFirms(),
        agente_derivacion=DerivationAgent(),
        almacen=MinIOStorage(),
    )
