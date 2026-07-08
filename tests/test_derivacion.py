"""Tests del agente de derivación: enrutamiento al número correcto."""
from app.core.config import settings
from app.domain.enums import Categoria
from app.domain.interfaces import Notificador
from app.infrastructure.agents.derivation_agent import DerivationAgent


class NotificadorFake(Notificador):
    """Captura el envío sin tocar la red."""

    def __init__(self, exito: bool = True):
        self.exito = exito
        self.enviados: list[tuple[dict, str]] = []

    @property
    def modo(self) -> str:
        return "fake"

    def enviar(self, destino: dict, mensaje: str) -> bool:
        self.enviados.append((destino, mensaje))
        return self.exito


def test_desmonte_se_deriva_al_numero_de_desmonte():
    fake = NotificadorFake()
    resultado = DerivationAgent(notificadores=[fake]).derivar(
        categoria=Categoria.DESMONTE,
        descripcion="Desmonte ilegal con maquinaria",
        latitud=-16.36, longitud=-60.95,
        denunciante="Test", ticket_id="ABT-TEST01",
    )
    assert resultado.exitoso
    assert resultado.telefono_destino == settings.TELEGRAM_DESMONTE_PHONE
    assert fake.enviados[0][0]["telefono"] == settings.TELEGRAM_DESMONTE_PHONE
    assert "DESMONTE" in resultado.mensaje


def test_incendio_se_deriva_al_numero_de_incendio():
    fake = NotificadorFake()
    resultado = DerivationAgent(notificadores=[fake]).derivar(
        categoria=Categoria.INCENDIO,
        descripcion="Incendio forestal con llamas",
        latitud=-16.5, longitud=-62.0,
        denunciante="Test", ticket_id="ABT-TEST02",
    )
    assert resultado.telefono_destino == settings.TELEGRAM_INCENDIO_PHONE
    assert "INCENDIO" in resultado.mensaje


def test_categoria_otro_no_se_deriva():
    resultado = DerivationAgent(notificadores=[NotificadorFake()]).derivar(
        categoria=Categoria.OTRO, descripcion="consulta",
        latitud=0, longitud=0, denunciante="T", ticket_id="X",
    )
    assert resultado is None


def test_sin_canales_disponibles_marca_no_enviado():
    resultado = DerivationAgent(
        notificadores=[NotificadorFake(exito=False)]
    ).derivar(
        categoria=Categoria.DESMONTE, descripcion="desmonte",
        latitud=-16.0, longitud=-61.0, denunciante="T", ticket_id="ABT-X",
    )
    assert not resultado.exitoso
    assert resultado.modo_envio == "no-enviado"
