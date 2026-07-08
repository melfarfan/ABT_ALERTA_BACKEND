"""Inicia sesión Telethon (una sola vez) para derivación REAL por Telegram.

1. Consigue api_id y api_hash gratis en https://my.telegram.org
2. Colócalos en .env: TELETHON_API_ID / TELETHON_API_HASH
3. Ejecuta:  python scripts/telethon_login.py
   (pedirá tu número y el código que llega por Telegram; guarda la sesión)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402


def main():
    if not (settings.TELETHON_API_ID and settings.TELETHON_API_HASH):
        print("❌ Configura TELETHON_API_ID y TELETHON_API_HASH en .env")
        return

    from telethon.sync import TelegramClient
    with TelegramClient(settings.TELETHON_SESSION,
                        int(settings.TELETHON_API_ID),
                        settings.TELETHON_API_HASH) as client:
        yo = client.get_me()
        print(f"✅ Sesión Telegram activa: {yo.first_name} (+{yo.phone})")
        print(f"   Archivo de sesión: {settings.TELETHON_SESSION}.session")


if __name__ == "__main__":
    main()
