"""
Routes (endpoints) para la API REST.
Implementa validación estricta y manejo seguro de errores.
"""
import uuid
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, status
from langchain_core.messages import HumanMessage

from .models import (
    DebateCreateRequest,
    DebateResponseDTO,
    HealthResponseDTO
)
from ..debate.graph import create_debate_graph
from ..debate.config_loader import load_config
from ..errors.handler import handle_error
from ..utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Endpoint para verificar el estado de la API"
)
async def health_check():
    """
    Health check endpoint.
    Retorna el estado de la API.
    """
    return HealthResponseDTO(
        status="healthy",
        version="1.0.0"
    )


@router.post(
    "/debates",
    response_model=DebateResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un debate",
    description="Crea y ejecuta un debate sobre un tema dado"
)
async def create_debate(request: DebateCreateRequest):
    """
    Crea y ejecuta un debate.
    
    Valida el input estrictamente y ejecuta el sistema de debate.
    Maneja errores de forma segura sin exponer información interna.
    """
    debate_id = str(uuid.uuid4())
    
    try:
        # Cargar configuración
        config = load_config()
        initial_message = request.initial_message or config.get(
            "initial_message",
            "Presenten sus argumentos iniciales."
        )
        
        # Crear el grafo del debate
        app = create_debate_graph()
        
        # Estado inicial
        inputs: Dict[str, Any] = {
            "messages": [HumanMessage(content=initial_message)],
            "topic": request.topic,
            "turn_count": 0
        }
        
        # Ejecutar el debate usando invoke para obtener el estado final completo
        final_state = app.invoke(inputs)
        
        # Extraer mensajes del estado final
        messages_data = []
        all_messages = final_state.get("messages", [])
        
        for msg in all_messages:
            if hasattr(msg, "content"):
                # Determinar el tipo de mensaje
                class_name = msg.__class__.__name__.lower()
                msg_type = "human" if "human" in class_name else "ai"
                
                messages_data.append({
                    "content": msg.content,
                    "type": msg_type
                })
        
        # Extraer veredicto: el último mensaje AI debería ser el del juez
        verdict = None
        for msg in reversed(all_messages):
            if hasattr(msg, "content") and hasattr(msg, "__class__"):
                class_name = msg.__class__.__name__.lower()
                if "ai" in class_name:
                    # Usar extract_verdict_content para obtener solo el veredicto limpio
                    from ..utils.response import extract_verdict_content
                    verdict = extract_verdict_content(msg.content)
                    break
        
        # Construir respuesta
        response_data = DebateResponseDTO(
            id=debate_id,
            topic=request.topic,
            status="completed",
            messages=messages_data,
            verdict=verdict,
            created_at=datetime.utcnow()
        )
        
        return response_data
        
    except ValueError as e:
        # Error de validación (ya manejado por Pydantic, pero por seguridad)
        logger.warning(f"Validation error in debate creation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid input data"
        )
    
    except Exception as e:
        # Error interno: log detallado pero respuesta genérica
        logger.exception(f"Error creating debate: {str(e)}")
        handle_error(e, request.topic, {"turn_count": 0})
        
        # Respuesta genérica al cliente (no exponer detalles internos)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing the debate"
        )