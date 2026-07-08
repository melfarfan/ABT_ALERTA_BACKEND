"""Agente de derivación.

Envía la denuncia clasificada al responsable correcto:
  - DESMONTE  -> TELEGRAM_DESMONTE_PHONE  (+59170940008)
  - INCENDIO  -> TELEGRAM_INCENDIO_PHONE

Cadena de canales (Chain of Responsibility): Telegram directo al número
(Telethon) -> Bot API (chat_id) -> Correo. Se detiene en el primero que
logra entregar; si ninguno entrega, informa exitoso=False.
"""
import logging
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.core.config import settings
from app.domain.enums import Categoria, ModoEnvio
from app.domain.interfaces import Notificador
from app.domain.schemas import AreaProtegidaInfo, VerificacionFirms
from app.infrastructure.notifiers.correo import NotificadorCorreo
from app.infrastructure.notifiers.telegram_bot import NotificadorTelegramBot
from app.infrastructure.notifiers.telegram_directo import NotificadorTelegramDirecto

logger = logging.getLogger(__name__)


class ResultadoDerivacion(BaseModel):
    categoria: Categoria
    telefono_destino: str
    correo_destino: str
    modo_envio: str
    exitoso: bool
    mensaje: str


class DerivationAgent:
    def __init__(self, notificadores: Optional[list[Notificador]] = None):
        self._notificadores = notificadores or [
            NotificadorTelegramDirecto(),
            NotificadorTelegramBot(),
            NotificadorCorreo(),
        ]

    @property
    def destinos(self) -> dict:
        return {
            Categoria.DESMONTE: {
                "telefono": settings.TELEGRAM_DESMONTE_PHONE,
                "chat_id": settings.TELEGRAM_DESMONTE_CHAT_ID,
                "correo": settings.EMAIL_DESMONTE,
                "etiqueta": "DENUNCIA DE DESMONTE",
            },
            Categoria.INCENDIO: {
                "telefono": settings.TELEGRAM_INCENDIO_PHONE,
                "chat_id": settings.TELEGRAM_INCENDIO_CHAT_ID,
                "correo": settings.EMAIL_INCENDIO,
                "etiqueta": "INCENDIO FORESTAL",
            },
        }

    def derivar(
        self,
        categoria: Categoria,
        descripcion: str,
        latitud: float,
        longitud: float,
        denunciante: str,
        ticket_id: str,
        firms: Optional[VerificacionFirms] = None,
        area_protegida: Optional[AreaProtegidaInfo] = None,
        descripcion_imagen: str = "",
    ) -> Optional[ResultadoDerivacion]:
        if categoria not in self.destinos:
            logger.info("Categoría '%s' no derivable", categoria)
            return None

        destino = self.destinos[categoria]
        mensaje = self._construir_mensaje(
            destino["etiqueta"], descripcion, latitud, longitud,
            denunciante, ticket_id, firms, area_protegida, descripcion_imagen,
        )

        modo, exitoso = ModoEnvio.NO_ENVIADO.value, False
        for notificador in self._notificadores:
            if notificador.enviar(destino, mensaje):
                modo, exitoso = notificador.modo, True
                break

        if not exitoso:
            logger.warning(
                "Ningún canal entregó la derivación %s -> %s",
                categoria.value, destino["telefono"],
            )

        return ResultadoDerivacion(
            categoria=categoria,
            telefono_destino=destino["telefono"],
            correo_destino=destino["correo"],
            modo_envio=modo,
            exitoso=exitoso,
            mensaje=mensaje,
        )

    @staticmethod
    def _construir_mensaje(
        etiqueta: str, descripcion: str, lat: float, lon: float,
        denunciante: str, ticket_id: str,
        firms: Optional[VerificacionFirms],
        area: Optional[AreaProtegidaInfo],
        descripcion_imagen: str,
    ) -> str:
        lineas = [
            f"🚨 {etiqueta} — DERIVACIÓN AUTOMÁTICA ABT",
            "━━━━━━━━━━━━━━━━━━━━━━━━",
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"📌 Ticket: {ticket_id}",
            f"👤 Denunciante: {denunciante}",
            f"📍 GPS: {lat}, {lon}",
            f"🗺️ https://maps.google.com/?q={lat},{lon}",
            f"📝 {descripcion}",
        ]
        if descripcion_imagen:
            lineas.append(f"📸 Análisis de imagen: {descripcion_imagen}")
        if area and area.en_area_protegida:
            lineas.append(f"🌳 ÁREA PROTEGIDA: {area.nombre_area} — PRIORIDAD ELEVADA")
        if firms and firms.verificado:
            estado = "✅ CONFIRMADO" if firms.confirmado else "⚠️ NO CONFIRMADO"
            lineas.append(f"🛰️ NASA FIRMS: {estado} — {firms.detalle}")
        elif firms:
            lineas.append(f"🛰️ NASA FIRMS: ℹ️ No verificable — {firms.detalle}")
        return "\n".join(lineas)
