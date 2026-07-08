"""Rutas de denuncias: creación pública (pipeline) y gestión interna."""
import json
from typing import Optional

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.application.factory import crear_pipeline
from app.application.services.auditoria_service import AuditoriaService
from app.application.services.denuncia_service import DenunciaService
from app.core.database import get_db
from app.core.exceptions import DenunciaNoEncontradaError
from app.domain.enums import AccionAuditoria, Canal, Rol
from app.domain.schemas import (
    ComentarioCrear, ComentarioSalida, DenunciaCrear,
    DenunciaEstadoActualizar, DenunciaSalida, ResultadoPipeline,
)
from app.infrastructure.db.models import UsuarioDB

router = APIRouter(prefix="/denuncias", tags=["Denuncias"])


# ------------------------------------------------ creación (canal público)
@router.post("/", response_model=ResultadoPipeline,
             status_code=status.HTTP_201_CREATED)
def crear_denuncia(denuncia: DenunciaCrear, db: Session = Depends(get_db)):
    """Recibe una denuncia de texto y ejecuta el pipeline multi-agente."""
    return crear_pipeline(db).procesar(denuncia)


@router.post("/con-imagen", response_model=ResultadoPipeline,
             status_code=status.HTTP_201_CREATED)
async def crear_denuncia_con_imagen(
    descripcion: str = Form(...),
    latitud: float = Form(...),
    longitud: float = Form(...),
    nombre_denunciante: str = Form("Anónimo"),
    canal: Canal = Form(Canal.WEB),
    imagen: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Denuncia con foto: el agente de visión valida autenticidad y evento."""
    datos = DenunciaCrear(
        canal=canal, descripcion=descripcion, latitud=latitud,
        longitud=longitud, nombre_denunciante=nombre_denunciante,
    )
    contenido = await imagen.read()
    metadata = {
        "filename": imagen.filename,
        "file_size": len(contenido),
        "mime_type": imagen.content_type,
    }
    return crear_pipeline(db).procesar(datos, contenido, metadata)


# ------------------------------------------------ consulta pública (ticket)
@router.get("/verificar/{ticket_id}")
def verificar_integridad(ticket_id: str, db: Session = Depends(get_db)):
    try:
        return DenunciaService(db).verificar_integridad(ticket_id)
    except DenunciaNoEncontradaError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


# ------------------------------------------------ gestión (requiere login)
@router.get("/", response_model=list[DenunciaSalida])
def listar_denuncias(
    categoria: Optional[str] = None,
    estado: Optional[str] = None,
    db: Session = Depends(get_db),
    _: UsuarioDB = Depends(get_current_user),
):
    return DenunciaService(db).listar(categoria=categoria, estado=estado)


@router.get("/estadisticas")
def estadisticas(db: Session = Depends(get_db),
                 _: UsuarioDB = Depends(get_current_user)):
    """Métricas agregadas (consumidas por React/Grafana)."""
    return DenunciaService(db).estadisticas()


@router.get("/{ticket_id}", response_model=DenunciaSalida)
def obtener_denuncia(ticket_id: str, db: Session = Depends(get_db),
                     _: UsuarioDB = Depends(get_current_user)):
    try:
        return DenunciaService(db).obtener(ticket_id)
    except DenunciaNoEncontradaError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.patch("/{ticket_id}/estado", response_model=DenunciaSalida)
def actualizar_estado(
    ticket_id: str,
    cambio: DenunciaEstadoActualizar,
    request: Request,
    db: Session = Depends(get_db),
    actual: UsuarioDB = Depends(
        require_roles(Rol.ADMIN, Rol.OPERADOR, Rol.INSTITUCION)
    ),
):
    """Instituciones y operadores actualizan la atención del ticket."""
    try:
        denuncia = DenunciaService(db).actualizar_estado(
            ticket_id, cambio, autor=actual.username
        )
    except DenunciaNoEncontradaError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    AuditoriaService(db).registrar(
        usuario=actual.username, accion=AccionAuditoria.ACTUALIZAR,
        recurso=f"/denuncias/{ticket_id}",
        detalle=json.dumps(cambio.model_dump(), default=str),
        ip=request.client.host if request.client else None,
    )
    return denuncia


@router.post("/{ticket_id}/comentarios", response_model=ComentarioSalida,
             status_code=status.HTTP_201_CREATED)
def comentar(
    ticket_id: str,
    comentario: ComentarioCrear,
    db: Session = Depends(get_db),
    actual: UsuarioDB = Depends(
        require_roles(Rol.ADMIN, Rol.OPERADOR, Rol.INSTITUCION)
    ),
):
    try:
        return DenunciaService(db).comentar(
            ticket_id, actual.username, comentario.contenido
        )
    except DenunciaNoEncontradaError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@router.get("/{ticket_id}/comentarios", response_model=list[ComentarioSalida])
def listar_comentarios(ticket_id: str, db: Session = Depends(get_db),
                       _: UsuarioDB = Depends(get_current_user)):
    return DenunciaService(db).comentarios(ticket_id)
