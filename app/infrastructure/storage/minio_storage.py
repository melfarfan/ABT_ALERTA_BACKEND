"""Almacenamiento de evidencias en MinIO (S3 compatible)."""
import logging
from io import BytesIO

from minio import Minio

from app.core.config import settings
from app.core.exceptions import StorageError
from app.domain.interfaces import AlmacenEvidencias

logger = logging.getLogger(__name__)


class MinIOStorage(AlmacenEvidencias):
    def __init__(self):
        self._bucket = settings.MINIO_BUCKET_NAME
        try:
            self._client = Minio(
                settings.MINIO_URL,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
            self._asegurar_bucket()
        except Exception as exc:
            logger.error("MinIO no disponible: %s", exc)
            self._client = None

    def _asegurar_bucket(self) -> None:
        if self._client and not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)
            logger.info("Bucket '%s' creado", self._bucket)

    def guardar(self, nombre: str, datos: bytes,
                content_type: str = "image/jpeg") -> str:
        if not self._client:
            raise StorageError("MinIO no disponible")
        self._client.put_object(
            self._bucket, nombre, BytesIO(datos),
            length=len(datos), content_type=content_type,
        )
        logger.info("Evidencia guardada: %s/%s", self._bucket, nombre)
        return f"minio://{self._bucket}/{nombre}"

    def disponible(self) -> bool:
        return self._client is not None
