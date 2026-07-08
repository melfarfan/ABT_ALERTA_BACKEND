"""Notificador de derivación por correo (fallback SMTP)."""
import logging
import smtplib
from email.mime.text import MIMEText

from app.core.config import settings
from app.domain.enums import ModoEnvio
from app.domain.interfaces import Notificador

logger = logging.getLogger(__name__)


class NotificadorCorreo(Notificador):
    @property
    def modo(self) -> str:
        return ModoEnvio.CORREO.value

    def enviar(self, destino: dict, mensaje: str) -> bool:
        correo = destino.get("correo")
        if not correo or not settings.SMTP_HOST:
            return False
        try:
            msg = MIMEText(mensaje, "plain", "utf-8")
            msg["Subject"] = "Derivación automática ABT"
            msg["From"] = settings.SMTP_FROM
            msg["To"] = correo
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT,
                              timeout=20) as smtp:
                smtp.starttls()
                if settings.SMTP_USER:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.sendmail(settings.SMTP_FROM, [correo], msg.as_string())
            logger.info("Derivación enviada por correo a %s", correo)
            return True
        except Exception as exc:
            logger.error("Error SMTP a %s: %s", correo, exc)
            return False
