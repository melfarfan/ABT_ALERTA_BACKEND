"""Demo de derivación REAL (sin bot): ejecuta el pipeline completo.

Uso:
  python scripts/demo_derivacion.py desmonte   -> deriva a TELEGRAM_DESMONTE_PHONE
  python scripts/demo_derivacion.py incendio   -> FIRMS + deriva a TELEGRAM_INCENDIO_PHONE
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.application.factory import crear_pipeline  # noqa: E402
from app.domain.enums import Canal  # noqa: E402
from app.domain.schemas import DenunciaCrear  # noqa: E402

CASOS = {
    "desmonte": DenunciaCrear(
        canal=Canal.WEB,
        descripcion=("Desmonte ilegal con maquinaria pesada, topadoras "
                     "tumbando monte sin autorización"),
        latitud=-16.3667, longitud=-60.9500,  # San Ignacio de Velasco
        nombre_denunciante="Demo ABT",
    ),
    "incendio": DenunciaCrear(
        canal=Canal.WEB,
        descripcion=("Incendio forestal descontrolado, mucho humo y llamas "
                     "cerca de la comunidad"),
        latitud=-16.5000, longitud=-62.0000,
        nombre_denunciante="Demo ABT",
    ),
}


def main():
    caso = sys.argv[1] if len(sys.argv) > 1 else "desmonte"
    if caso not in CASOS:
        print(f"Caso inválido. Opciones: {', '.join(CASOS)}")
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        resultado = crear_pipeline(db).procesar(CASOS[caso])
    finally:
        db.close()

    print(f"\n📌 Ticket:     {resultado.ticket_id}")
    print(f"🏷️ Categoría:  {resultado.categoria.value}")
    print(f"⚠️ Prioridad:  {resultado.prioridad.value}")
    print(f"📤 Derivado a: {resultado.derivado_a} ({resultado.modo_envio})")
    if resultado.firms:
        print(f"🛰️ FIRMS:      {resultado.firms.detalle}")
    if resultado.area_protegida and resultado.area_protegida.en_area_protegida:
        print(f"🌳 Área prot.: {resultado.area_protegida.nombre_area}")


if __name__ == "__main__":
    main()
