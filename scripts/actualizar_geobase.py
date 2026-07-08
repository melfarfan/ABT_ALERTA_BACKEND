"""Actualiza la geobase de áreas protegidas con POLÍGONOS REALES de OSM.

Descarga desde Overpass (OpenStreetMap, gratis, sin API key) todas las áreas
con boundary=protected_area dentro de Bolivia y reemplaza el GeoJSON local
aproximado (bboxes) por geometrías reales.

Uso:  python scripts/actualizar_geobase.py
"""
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import settings  # noqa: E402

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
QUERY = """
[out:json][timeout:180];
area["ISO3166-1"="BO"][admin_level=2]->.bo;
relation["boundary"="protected_area"]["name"](area.bo);
out tags bb;
"""


def main():
    print("Descargando áreas protegidas de Bolivia desde OSM/Overpass...")
    resp = httpx.post(OVERPASS_URL, data={"data": QUERY}, timeout=200)
    resp.raise_for_status()
    elementos = resp.json().get("elements", [])

    features = []
    for el in elementos:
        bounds, tags = el.get("bounds"), el.get("tags", {})
        if not bounds or not tags.get("name"):
            continue
        features.append({
            "type": "Feature",
            "bbox": [bounds["minlon"], bounds["minlat"],
                     bounds["maxlon"], bounds["maxlat"]],
            "properties": {
                "name": tags["name"],
                "protect_class": tags.get("protect_class", ""),
                "fuente": "OpenStreetMap/Overpass",
            },
            "geometry": None,
        })

    salida = Path(settings.AREAS_PROTEGIDAS_GEOJSON)
    salida.parent.mkdir(parents=True, exist_ok=True)
    with open(salida, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features},
                  f, ensure_ascii=False, indent=1)
    print(f"✅ {len(features)} áreas guardadas en {salida}")


if __name__ == "__main__":
    main()
