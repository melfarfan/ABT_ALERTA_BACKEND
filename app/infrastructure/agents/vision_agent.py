"""Agente de visión.

Responsabilidades (en orden):
1. Verificar que la foto sea REAL (forense EXIF + heurísticas de descarga/IA).
2. Si es real, detectar el tipo de evento (incendio / desmonte / otro).

Solo si la imagen es auténtica Y muestra un evento relevante, el pipeline
la persiste en MinIO (decisión del orquestador, no de este agente - SRP).
"""
import base64
import io
import json
import logging
import re
from typing import Optional

from PIL import Image
from PIL.ExifTags import TAGS

from app.core.config import settings
from app.domain.enums import Categoria
from app.domain.interfaces import AgenteVision, ResultadoVision

logger = logging.getLogger(__name__)

_PATRONES_DESCARGA = (
    "screenshot", "download", "descarga", "whatsapp", "telegram",
    "facebook", "instagram", "twitter", "AgACag",
)
_PATRONES_IA = ("generated", "midjourney", "dalle", "stable-diffusion", "ai_")
_SOFTWARE_EDICION = ("photoshop", "gimp", "canva", "picsart", "snapseed")


class VisionAgentOllama(AgenteVision):
    """Implementación con forense EXIF determinista + LLM de visión (Ollama)."""

    def __init__(self, usar_llm: bool = True):
        self._llm_vision = self._crear_llm_vision() if usar_llm else None

    # ------------------------------------------------------------ público
    def analizar(self, imagen: bytes, metadata: dict) -> ResultadoVision:
        score, razones = self._score_fraude(imagen, metadata)
        es_autentica = score < settings.UMBRAL_AUTENTICIDAD

        if not es_autentica:
            return ResultadoVision(
                es_autentica=False,
                score_fraude=score,
                razon_autenticidad="; ".join(razones),
                tipo_evento=Categoria.OTRO,
                confianza=0.0,
                descripcion="Imagen rechazada: no se analizó el contenido",
            )

        tipo, confianza, descripcion = self._detectar_evento(imagen)
        return ResultadoVision(
            es_autentica=True,
            score_fraude=score,
            razon_autenticidad="; ".join(razones) or "Sin indicios de fraude",
            tipo_evento=tipo,
            confianza=confianza,
            descripcion=descripcion,
        )

    # ------------------------------------------- 1. forense de autenticidad
    def _score_fraude(self, imagen: bytes, metadata: dict) -> tuple[int, list[str]]:
        """Score 0-100: más alto = más sospecha de imagen descargada/generada."""
        score, razones = 0, []
        filename = (metadata.get("filename") or "").lower()

        for patron in _PATRONES_IA:
            if patron in filename:
                score += 60
                razones.append(f"Nombre sugiere imagen generada por IA ('{patron}')")
                break
        for patron in _PATRONES_DESCARGA:
            if patron.lower() in filename:
                score += 25
                razones.append(f"Nombre sugiere descarga/captura ('{patron}')")
                break

        exif = self._leer_exif(imagen)
        if exif is None:
            score += 15
            razones.append("No se pudo leer la imagen")
        elif not exif:
            # Telegram re-comprime y elimina EXIF: sospecha leve, no concluyente
            score += 15
            razones.append("Sin metadatos EXIF (posible re-compresión o descarga)")
        else:
            software = str(exif.get("Software", "")).lower()
            if any(s in software for s in _SOFTWARE_EDICION):
                score += 40
                razones.append(f"Editada con software: {exif.get('Software')}")
            if exif.get("Make") or exif.get("Model"):
                score -= 20  # cámara nativa: fuerte señal de autenticidad
                razones.append(
                    f"Cámara: {exif.get('Make', '')} {exif.get('Model', '')}".strip()
                )

        if (metadata.get("file_size") or 0) < 10_000:
            score += 20
            razones.append("Archivo demasiado pequeño (posible miniatura)")

        return max(0, min(score, 100)), razones

    @staticmethod
    def _leer_exif(imagen: bytes) -> Optional[dict]:
        try:
            img = Image.open(io.BytesIO(imagen))
            exif_raw = img.getexif()
            return {TAGS.get(k, k): v for k, v in exif_raw.items()}
        except Exception:
            return None

    # ------------------------------------------- 2. detección del evento
    def _detectar_evento(self, imagen: bytes) -> tuple[Categoria, float, str]:
        if self._llm_vision is None:
            return Categoria.OTRO, 0.3, "Modelo de visión no disponible"
        try:
            respuesta = self._invocar_llm(imagen)
            return self._parsear_respuesta(respuesta)
        except Exception as exc:  # el pipeline decide con el texto del usuario
            logger.error("Error en modelo de visión: %s", exc)
            return Categoria.OTRO, 0.0, f"Error de análisis: {str(exc)[:80]}"

    def _invocar_llm(self, imagen: bytes) -> str:
        from langchain_core.messages import HumanMessage

        prompt = (
            "Analiza la imagen y responde SOLO JSON válido:\n"
            '{"tipo_evento": "incendio|desmonte|otro", "confianza": 0.0-1.0, '
            '"descripcion": "que se observa"}\n'
            "INCENDIO: fuego activo, llamas, humo denso.\n"
            "DESMONTE: tala, troncos, maquinaria, tierra despejada.\n"
            "OTRO: cualquier otra cosa."
        )
        b64 = base64.b64encode(self._optimizar(imagen)).decode()
        mensaje = HumanMessage(content=[
            {"type": "text", "text": prompt},
            {"type": "image_url",
             "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ])
        return self._llm_vision.invoke([mensaje]).content

    @staticmethod
    def _parsear_respuesta(contenido: str) -> tuple[Categoria, float, str]:
        match = re.search(r"\{.*\}", contenido, re.DOTALL)
        datos = json.loads(match.group()) if match else {}
        tipo_raw = str(datos.get("tipo_evento", "otro")).lower()
        tipo = {
            "incendio": Categoria.INCENDIO,
            "desmonte": Categoria.DESMONTE,
            "tala": Categoria.DESMONTE,
        }.get(tipo_raw, Categoria.OTRO)
        return (
            tipo,
            float(datos.get("confianza", 0.5)),
            str(datos.get("descripcion", "Sin descripción")),
        )

    @staticmethod
    def _optimizar(imagen: bytes) -> bytes:
        img = Image.open(io.BytesIO(imagen)).convert("RGB")
        img.thumbnail((settings.MAX_IMAGE_SIZE, settings.MAX_IMAGE_SIZE))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=settings.IMAGE_QUALITY)
        return buffer.getvalue()

    @staticmethod
    def _crear_llm_vision():
        try:
            from langchain_ollama import ChatOllama
            return ChatOllama(
                model=settings.OLLAMA_VISION_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=0.2,
                num_predict=512,
            )
        except Exception as exc:
            logger.warning("Modelo de visión no disponible: %s", exc)
            return None
