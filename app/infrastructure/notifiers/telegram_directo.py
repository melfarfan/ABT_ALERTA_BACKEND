"""Notificador Telegram DIRECTO a un número de teléfono (Telethon/MTProto).

Es el canal principal de derivación: envía un mensaje REAL de Telegram al
número del responsable (p.ej. +59170940008 para desmonte). Requiere:
  - TELETHON_API_ID / TELETHON_API_HASH (gratis en https://my.telegram.org)
  - Sesión iniciada una vez con scripts/telethon_login.py
"""
import logging

from app.core.config import settings
from app.domain.enums import ModoEnvio
from app.domain.interfaces import Notificador

logger = logging.getLogger(__name__)


class NotificadorTelegramDirecto(Notificador):
    @property
    def modo(self) -> str:
        return ModoEnvio.TELEGRAM_DIRECTO.value

    def enviar(self, destino: dict, mensaje: str) -> bool:
        telefono = destino.get("telefono", "")
        if not self._configurado() or not telefono.startswith("+"):
            return False
        try:
            return self._enviar_telethon(telefono, mensaje)
        except Exception as exc:
            logger.error("Telethon a %s falló: %s", telefono, exc)
            return False

    @staticmethod
    def _configurado() -> bool:
        return bool(settings.TELETHON_API_ID and settings.TELETHON_API_HASH)

    @staticmethod
    def _enviar_telethon(telefono: str, mensaje: str) -> bool:
        from telethon.sync import TelegramClient
        from telethon.tl.functions.contacts import ImportContactsRequest
        from telethon.tl.types import InputPhoneContact

        with TelegramClient(settings.TELETHON_SESSION,
                            int(settings.TELETHON_API_ID),
                            settings.TELETHON_API_HASH) as client:
            if not client.is_user_authorized():
                logger.error(
                    "Telethon sin sesión: ejecutar scripts/telethon_login.py"
                )
                return False
            resultado = client(ImportContactsRequest([
                InputPhoneContact(client_id=0, phone=telefono,
                                  first_name="ABT", last_name="Derivación")
            ]))
            if not resultado.users:
                logger.warning("%s no tiene Telegram visible por número", telefono)
                return False
            client.send_message(resultado.users[0], mensaje)
            logger.info("Telegram directo enviado a %s", telefono)
            return True
