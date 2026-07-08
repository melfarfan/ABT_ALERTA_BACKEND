"""Tests del agente de triage (clasificación y prioridad)."""
from app.domain.enums import Categoria, Prioridad
from app.infrastructure.agents.triage_agent import TriageAgentKeywords

agente = TriageAgentKeywords()


def test_clasifica_desmonte():
    r = agente.clasificar("Están desmontando con topadoras sin autorización")
    assert r.categoria == Categoria.DESMONTE


def test_clasifica_incendio():
    r = agente.clasificar("Hay un incendio con mucho humo en el cerro")
    assert r.categoria == Categoria.INCENDIO
    assert r.prioridad == Prioridad.ALTA


def test_no_clasificable():
    r = agente.clasificar("Consulta sobre trámites de licencia")
    assert r.categoria == Categoria.OTRO
    assert r.prioridad == Prioridad.BAJA


def test_imagen_concluyente_manda_sobre_texto():
    r = agente.clasificar("mensaje sin palabras clave",
                          categoria_imagen=Categoria.INCENDIO)
    assert r.categoria == Categoria.INCENDIO


def test_urgencia_eleva_prioridad():
    r = agente.clasificar("Desmonte urgente cerca de la comunidad y la escuela")
    assert r.prioridad == Prioridad.ALTA
