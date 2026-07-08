"""Arranque del bot de Telegram (polling)."""
import logging

from telegram.ext import Application, CommandHandler, MessageHandler, filters

from app.core.config import settings
from app.infrastructure.telegram.handlers import TelegramHandlers

logger = logging.getLogger(__name__)


def create_bot() -> Application:
    if not settings.TELEGRAM_TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN no configurado en .env")

    application = Application.builder().token(settings.TELEGRAM_TOKEN).build()
    handlers = TelegramHandlers()

    application.add_handler(CommandHandler("start", handlers.start))
    application.add_handler(CommandHandler("help", handlers.help_command))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.recibir_texto)
    )
    application.add_handler(
        MessageHandler(filters.LOCATION, handlers.recibir_ubicacion)
    )
    application.add_handler(MessageHandler(filters.PHOTO, handlers.recibir_foto))

    logger.info("Bot de Telegram configurado (texto, ubicación, fotos)")
    return application


def main():
    logging.basicConfig(level=logging.INFO)
    create_bot().run_polling()


if __name__ == "__main__":
    main()
