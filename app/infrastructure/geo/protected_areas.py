"""Geobase local de áreas protegidas de Bolivia (GeoJSON, consulta offline).

Soporta features con geometría Polygon/MultiPolygon (ray casting puro Python,
sin dependencias pesadas) y, como aproximación, features con solo 'bbox'.
"""
import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class AreasProtegidasGeobase:
    def __init__(self, geojson_path: Optional[str] = None):
        self._path = Path(geojson_path or settings.AREAS_PROTEGIDAS_GEOJSON)
        self._features: list[dict] = self._cargar()

    def _cargar(self) -> list[dict]:
        if not self._path.exists():
            logger.warning("Geobase no encontrada: %s", self._path)
            return []
        with open(self._path, encoding="utf-8") as f:
            datos = json.load(f)
        features = datos.get("features", [])
        logger.info("Geobase: %d áreas protegidas cargadas", len(features))
        return features

    def buscar(self, latitud: float, longitud: float) -> Optional[str]:
        """Devuelve el nombre del área protegida que contiene el punto, o None."""
        for feature in self._features:
            if self._contiene(feature, latitud, longitud):
                props = feature.get("properties", {})
                return props.get("name") or props.get("nombre") or "Área protegida"
        return None

    # ------------------------------------------------------------ geometría
    def _contiene(self, feature: dict, lat: float, lon: float) -> bool:
        bbox = feature.get("bbox")
        if bbox and not (bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]):
            return False

        geom = feature.get("geometry") or {}
        tipo, coords = geom.get("type"), geom.get("coordinates")
        if tipo == "Polygon":
            return self._punto_en_poligono(lat, lon, coords)
        if tipo == "MultiPolygon":
            return any(self._punto_en_poligono(lat, lon, p) for p in coords)
        # Sin geometría: el bbox (ya validado arriba) decide
        return bool(bbox)

    @staticmethod
    def _punto_en_poligono(lat: float, lon: float, anillos: list) -> bool:
        """Ray casting sobre el anillo exterior, descontando agujeros."""
        def dentro(anillo: list) -> bool:
            dentro_flag = False
            j = len(anillo) - 1
            for i in range(len(anillo)):
                xi, yi = anillo[i][0], anillo[i][1]
                xj, yj = anillo[j][0], anillo[j][1]
                if (yi > lat) != (yj > lat) and \
                        lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                    dentro_flag = not dentro_flag
                j = i
            return dentro_flag

        if not anillos or not dentro(anillos[0]):
            return False
        return not any(dentro(agujero) for agujero in anillos[1:])


@lru_cache
def get_geobase() -> AreasProtegidasGeobase:
    return AreasProtegidasGeobase()
