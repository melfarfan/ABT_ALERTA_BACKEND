"""Crea el usuario administrador inicial.

Uso:  python scripts/create_admin.py [username] [password]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.domain.enums import Rol  # noqa: E402
from app.domain.schemas import UsuarioCrear  # noqa: E402
from app.application.services.usuario_service import UsuarioService  # noqa: E402
from app.core.exceptions import UsuarioYaExisteError  # noqa: E402


def main():
    username = sys.argv[1] if len(sys.argv) > 1 else "admin"
    password = sys.argv[2] if len(sys.argv) > 2 else "admin12345"

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        usuario = UsuarioService(db).crear(UsuarioCrear(
            username=username,
            email=f"{username}@abt.gob.bo",
            password=password,
            nombre_completo="Administrador del Sistema",
            rol=Rol.ADMIN,
        ))
        print(f"✅ Admin creado: {usuario.username} (id={usuario.id})")
    except UsuarioYaExisteError as exc:
        print(f"⚠️ {exc}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
