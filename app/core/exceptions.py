"""Excepciones de dominio del sistema ABT."""


class ABTError(Exception):
    """Base de todas las excepciones del sistema."""


class DenunciaError(ABTError):
    """Error de negocio en denuncias."""


class DenunciaNoEncontradaError(DenunciaError):
    """Ticket inexistente."""


class UsuarioError(ABTError):
    """Error de negocio en usuarios."""


class UsuarioYaExisteError(UsuarioError):
    """Username o email duplicado."""


class CredencialesInvalidasError(UsuarioError):
    """Login o token inválido."""


class PermisoDenegadoError(UsuarioError):
    """El rol del usuario no permite la acción."""


class StorageError(ABTError):
    """Error de almacenamiento de evidencias (MinIO)."""


class AgenteError(ABTError):
    """Error en un agente de IA."""


class EvidenciaRechazadaError(AgenteError):
    """La imagen no pasó la verificación de autenticidad."""
