"""Tests de la geobase de áreas protegidas y prioridad geoespacial."""
from app.domain.enums import Prioridad
from app.domain.schemas import AreaProtegidaInfo, VerificacionFirms
from app.infrastructure.agents.geo_agent import GeoAgentFirms
from app.infrastructure.geo.protected_areas import AreasProtegidasGeobase

geobase = AreasProtegidasGeobase("data/areas_protegidas_bolivia.geojson")


def test_punto_dentro_de_madidi():
    assert geobase.buscar(-13.5, -68.5) == "PN ANMI Madidi"


def test_punto_fuera_de_areas_protegidas():
    # Santa Cruz de la Sierra (ciudad)
    assert geobase.buscar(-17.7833, -63.1821) is None


def test_prioridad_critica_con_firms_y_area_protegida():
    prioridad = GeoAgentFirms._prioridad(
        VerificacionFirms(verificado=True, confirmado=True, focos_cercanos=3),
        AreaProtegidaInfo(en_area_protegida=True, nombre_area="PN Test"),
    )
    assert prioridad == Prioridad.CRITICA


def test_prioridad_alta_solo_area_protegida():
    prioridad = GeoAgentFirms._prioridad(
        VerificacionFirms(),
        AreaProtegidaInfo(en_area_protegida=True, nombre_area="PN Test"),
    )
    assert prioridad == Prioridad.ALTA


def test_sin_hallazgos_no_sugiere_prioridad():
    assert GeoAgentFirms._prioridad(
        VerificacionFirms(), AreaProtegidaInfo()
    ) is None
