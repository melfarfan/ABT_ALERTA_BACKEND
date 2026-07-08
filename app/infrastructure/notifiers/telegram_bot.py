"""Notificador vía Bot API de Telegram (requiere chat_id del responsable)."""
import logging

import httpx

from app.core.config import settings
from app.domain.enums import ModoEnvio
from app.domain.interfaces import Notificador

logger = logging.getLogger(__name__)


class NotificadorTelegramBot(Notificador):
    @property
    def modo(self) -> str:
        return ModoEnvio.TELEGRAM_BOT.value

    def enviar(self, destino: dict, mensaje: str) -> bool:
        chat_id = destino.get("chat_id")
        if not chat_id or not settings.TELEGRAM_TOKEN:
            return False
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_TOKEN}/sendMessage"
        try:
            resp = httpx.post(url, json={"chat_id": chat_id, "text": mensaje},
                              timeout=20)
            if resp.status_code == 200:
                logger.info("Derivación enviada por Bot API a chat_id %s", chat_id)
                return True
            logger.error("Bot API %s: %s", resp.status_code, resp.text[:120])
        except httpx.HTTPError as exc:
            logger.error("Error Bot API: %s", exc)
        return False
