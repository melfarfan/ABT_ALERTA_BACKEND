"""Agente geoespacial.

1. NASA FIRMS (satélites VIIRS/MODIS): confirma focos de calor activos cerca
   de la coordenada reportada — solo para incendios.
2. Geobase local de áreas protegidas: si la denuncia cae dentro de una,
   sugiere elevar la prioridad (CRITICA si además FIRMS confirma).
"""
import csv
import io
import logging
import math
from typing import Optional

import httpx

from app.core.config import settings
from app.domain.enums import Categoria, Prioridad
from app.domain.interfaces import AgenteGeoespacial, ResultadoGeo
from app.domain.schemas import AreaProtegidaInfo, VerificacionFirms
from app.infrastructure.geo.protected_areas import AreasProtegidasGeobase, get_geobase

logger = logging.getLogger(__name__)

FIRMS_AREA_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
FIRMS_FUENTES = ("VIIRS_SNPP_NRT", "VIIRS_NOAA20_NRT", "MODIS_NRT")


class GeoAgentFirms(AgenteGeoespacial):
    def __init__(self, geobase: Optional[AreasProtegidasGeobase] = None):
        self._geobase = geobase or get_geobase()

    # ------------------------------------------------------------ público
    def verificar(self, latitud: float, longitud: float,
                  categoria: Categoria) -> ResultadoGeo:
        area = self._verificar_area_protegida(latitud, longitud)
        firms = (
            self._verificar_firms(latitud, longitud)
            if categoria == Categoria.INCENDIO
            else VerificacionFirms(detalle="No aplica (solo incendios)")
        )
        return ResultadoGeo(
            firms=firms,
            area_protegida=area,
            prioridad_sugerida=self._prioridad(firms, area),
        )

    # ------------------------------------------------- áreas protegidas
    def _verificar_area_protegida(self, lat: float, lon: float) -> AreaProtegidaInfo:
        nombre = self._geobase.buscar(lat, lon)
        return AreaProtegidaInfo(en_area_protegida=nombre is not None,
                                 nombre_area=nombre)

    # ------------------------------------------------------- NASA FIRMS
    def _verificar_firms(self, lat: float, lon: float) -> VerificacionFirms:
        if not settings.NASA_FIRMS_API_KEY:
            return VerificacionFirms(detalle="NASA_FIRMS_API_KEY no configurada")

        radio, dias = settings.FIRMS_RADIO_KM, settings.FIRMS_DIAS
        bbox = self._bbox(lat, lon, radio)
        resultado = VerificacionFirms()

        for fuente in FIRMS_FUENTES:
            url = (f"{FIRMS_AREA_URL}/{settings.NASA_FIRMS_API_KEY}"
                   f"/{fuente}/{bbox}/{dias}")
            try:
                resp = httpx.get(url, timeout=30)
            except httpx.HTTPError as exc:
                resultado.detalle = f"Error de red consultando FIRMS: {exc}"
                continue
            if resp.status_code != 200 or not resp.text.strip():
                continue
            if resp.text.lower().startswith("invalid"):
                resultado.detalle = f"FIRMS: {resp.text.strip()[:80]}"
                return resultado

            resultado.verificado = True
            focos, distancia_min = self._contar_focos(resp.text, lat, lon, radio)
            if focos:
                resultado.confirmado = True
                resultado.focos_cercanos = focos
                resultado.distancia_km = distancia_min
                resultado.detalle = (
                    f"{focos} foco(s) activo(s) en radio de {radio} km "
                    f"({fuente}, últimos {dias} días)"
                )
                return resultado
            resultado.detalle = (
                f"Sin focos en radio de {radio} km ({fuente}, últimos {dias} días)"
            )
        return resultado

    @staticmethod
    def _bbox(lat: float, lon: float, radio_km: float) -> str:
        dlat = radio_km / 111.0
        dlon = radio_km / (111.0 * max(math.cos(math.radians(lat)), 0.1))
        return f"{lon - dlon:.4f},{lat - dlat:.4f},{lon + dlon:.4f},{lat + dlat:.4f}"

    def _contar_focos(self, csv_text: str, lat: float, lon: float,
                      radio_km: float) -> tuple[int, Optional[float]]:
        focos, distancia_min = 0, None
        for fila in csv.DictReader(io.StringIO(csv_text)):
            try:
                dist = self._haversine_km(
                    lat, lon, float(fila["latitude"]), float(fila["longitude"])
                )
            except (KeyError, ValueError):
                continue
            if dist <= radio_km:
                focos += 1
                if distancia_min is None or dist < distancia_min:
                    distancia_min = round(dist, 2)
        return focos, distancia_min

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radio_tierra = 6371.0
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = (math.sin(dp / 2) ** 2
             + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
             * math.sin(dl / 2) ** 2)
        return 2 * radio_tierra * math.asin(math.sqrt(a))

    # --------------------------------------------------------- prioridad
    @staticmethod
    def _prioridad(firms: VerificacionFirms,
                   area: AreaProtegidaInfo) -> Optional[Prioridad]:
        if area.en_area_protegida and firms.confirmado:
            return Prioridad.CRITICA
        if area.en_area_protegida or firms.confirmado:
            return Prioridad.ALTA
        return None
