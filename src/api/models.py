"""
DTOs (Data Transfer Objects) para la API REST.
Validación estricta con Pydantic siguiendo principios OWASP.
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime

# Constantes de validación
MIN_TOPIC_LENGTH = 3
MAX_TOPIC_LENGTH = 500
MIN_MESSAGE_LENGTH = 1
MAX_MESSAGE_LENGTH = 1000


class DebateCreateRequest(BaseModel):
    """
    Request DTO para crear un debate.
    Validación estricta: solo campos permitidos, longitudes controladas.
    """
    topic: str = Field(
        ...,
        min_length=MIN_TOPIC_LENGTH,
        max_length=MAX_TOPIC_LENGTH,
        description="Tema del debate"
    )
    initial_message: Optional[str] = Field(
        default=None,
        min_length=MIN_MESSAGE_LENGTH,
        max_length=MAX_MESSAGE_LENGTH,
        description="Mensaje inicial del debate"
    )
    
    @field_validator("topic")
    @classmethod
    def validate_topic(cls, v: str) -> str:
        """Validación adicional: sanitizar caracteres de control."""
        # Eliminar caracteres de control no visibles
        sanitized = ''.join(char for char in v if ord(char) >= 32 or char in '\n\r\t')
        if not sanitized.strip():
            raise ValueError("El tema no puede estar vacío después de la sanitización")
        return sanitized.strip()
    
    @field_validator("initial_message")
    @classmethod
    def validate_initial_message(cls, v: Optional[str]) -> Optional[str]:
        """Sanitizar mensaje inicial si está presente."""
        if v is None:
            return v
        sanitized = ''.join(char for char in v if ord(char) >= 32 or char in '\n\r\t')
        return sanitized.strip() if sanitized.strip() else None
    
    class Config:
        json_schema_extra = {
            "example": {
                "topic": "Deberíamos permitir que las IAs tengan derechos legales como los humanos",
                "initial_message": "Presenten sus argumentos iniciales."
            }
        }


class MessageDTO(BaseModel):
    """DTO para mensajes del debate."""
    content: str
    type: str  # "human", "ai", etc.
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Presenten sus argumentos iniciales.",
                "type": "human"
            }
        }


class DebateResponseDTO(BaseModel):
    """
    Response DTO para el resultado del debate.
    NO expone información interna del sistema (solo datos necesarios).
    """
    id: str
    topic: str
    status: str  # "completed", "error"
    messages: List[Dict[str, Any]]
    verdict: Optional[str] = None
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "debate_123",
                "topic": "Tema del debate",
                "status": "completed",
                "messages": [],
                "verdict": "El juez ha emitido su veredicto...",
                "created_at": "2024-01-01T12:00:00"
            }
        }


class ErrorResponseDTO(BaseModel):
    """DTO para respuestas de error."""
    error: str
    status_code: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "Validation error",
                "status_code": 400
            }
        }


class HealthResponseDTO(BaseModel):
    """DTO para el endpoint de health check."""
    status: str
    version: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0"
            }
        }