"""
Manejo de errores para la API REST.
Errores seguros que no exponen información sensible.
"""
from typing import Optional
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


class APIError(HTTPException):
    """Base exception para errores de la API."""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        internal_message: Optional[str] = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        # Log interno con información detallada (no expuesta al cliente)
        if internal_message:
            logger.error(f"API Error: {internal_message}")
        else:
            logger.error(f"API Error: {detail}")


async def global_exception_handler(request, exc: Exception):
    """
    Manejo global de excepciones.
    Retorna mensajes genéricos en producción para evitar exposición de información.
    """
    logger.exception(f"Unhandled exception: {exc}")
    
    # Mensaje genérico para el cliente
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "An error occurred",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR
        }
    )