"""Enumeraciones del dominio."""
from enum import Enum


class Rol(str, Enum):
    ADMIN = "admin"            # gestión total
    OPERADOR = "operador"      # gestiona tickets
    INSTITUCION = "institucion"  # números 800: ven y actualizan sus derivados
    AUDITOR = "auditor"        # solo lectura + auditoría


class Canal(str, Enum):
    TELEGRAM = "telegram"
    EMAIL = "email"
    WEB = "web"


class Categoria(str, Enum):
    DESMONTE = "desmonte"
    INCENDIO = "incendio"
    OTRO = "otro"


class Prioridad(str, Enum):
    CRITICA = "critica"
    ALTA = "alta"
    MEDIA = "media"
    BAJA = "baja"


class EstadoTicket(str, Enum):
    RECIBIDA = "recibida"
    DERIVADA = "derivada"
    EN_ATENCION = "en_atencion"
    RESUELTA = "resuelta"
    RECHAZADA = "rechazada"


class ModoEnvio(str, Enum):
    TELEGRAM_DIRECTO = "telegram-directo"  # Telethon al número de teléfono
    TELEGRAM_BOT = "telegram-bot"          # Bot API a chat_id
    CORREO = "correo"
    NO_ENVIADO = "no-enviado"


class AccionAuditoria(str, Enum):
    LOGIN = "login"
    CREAR = "crear"
    LEER = "leer"
    ACTUALIZAR = "actualizar"
    ELIMINAR = "eliminar"
    DERIVAR = "derivar"
