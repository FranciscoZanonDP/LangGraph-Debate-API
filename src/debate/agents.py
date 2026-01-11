"""
Definición de los agentes (nodos) del debate.
"""
import time
from typing import Dict, Any
from langchain_core.messages import SystemMessage, AIMessage
from .state import DebateState
from .config import llm
from ..utils.response import extract_response_content, extract_verdict_content
from ..utils.logger import get_logger
from .config_loader import load_prompts, load_config
from .constants import (
    MAX_RETRIES, 
    MIN_RESPONSE_LENGTH, 
    MIN_VERDICT_LENGTH,
    SEPARATOR_WIDTH,
    DEBATE_MARKERS
)

logger = get_logger(__name__)

# Cargar prompts una vez al importar el módulo
_prompts = load_prompts()
_config = load_config()

def _generate_agent_response(
    state: DebateState,
    system_prompt: str,
    min_length: int = MIN_RESPONSE_LENGTH,
    default_response: str = "",
    prefix: str = "",
    separator_char: str = "-",
    use_verdict_filter: bool = False
) -> str:
    """
    Función base común para generar respuestas de agentes.
    Maneja retry logic y validación de contenido.
    
    Args:
        state: Estado del debate
        system_prompt: Prompt del sistema para el agente
        min_length: Longitud mínima de la respuesta
        default_response: Respuesta por defecto si fallan todos los reintentos
        prefix: Prefijo para formatear la respuesta (ej: "🟢 OPTIMISTA: ")
        separator_char: Carácter para el separador (ej: "-" o "=")
        use_verdict_filter: Si True, usa extract_verdict_content en lugar de extract_response_content
    
    Returns:
        Contenido de la respuesta formateada
    """
    max_retries = _config.get("debate", {}).get("max_retries", MAX_RETRIES)
    response_content = ""
    current_prompt = system_prompt
    
    for attempt in range(max_retries):
        try:
            response = llm.invoke([SystemMessage(content=current_prompt)] + state["messages"])
            
            if use_verdict_filter:
                raw_content = extract_response_content(response)
                response_content = extract_verdict_content(raw_content)
            else:
                response_content = extract_response_content(response)
            
            # Validar que el contenido no esté vacío
            if response_content and len(response_content) > min_length:
                break
            
            # Si está vacío, agregar un mensaje de error al sistema
            if attempt < max_retries - 1:
                logger.debug(f"Respuesta vacía en intento {attempt + 1}/{max_retries}, reintentando...")
                current_prompt = f"""
{current_prompt}

IMPORTANTE: Tu respuesta anterior estaba vacía o era demasiado corta. 
DEBES proporcionar una respuesta completa y sustancial ahora.
"""
                # Backoff exponencial antes del siguiente intento
                wait_time = 2 ** attempt
                time.sleep(wait_time)
        except Exception as e:
            logger.warning(f"Error al generar respuesta en intento {attempt + 1}: {e}")
            if attempt == max_retries - 1:
                raise
            # Backoff exponencial antes del siguiente intento en caso de error
            wait_time = 2 ** attempt
            logger.debug(f"Esperando {wait_time} segundos antes del siguiente intento...")
            time.sleep(wait_time)
    
    # Si después de todos los reintentos sigue vacío, usar un mensaje por defecto
    if not response_content or len(response_content) <= min_length:
        logger.warning("No se pudo generar respuesta válida, usando respuesta por defecto")
        if default_response:
            response_content = default_response
        else:
            response_content = "No se pudo generar una respuesta adecuada."
    
    # Para el juez, validar que no contenga marcadores del debate
    if use_verdict_filter and any(marker in response_content for marker in DEBATE_MARKERS):
        logger.warning("Veredicto contiene marcadores del debate, usando respuesta por defecto")
        if default_response:
            response_content = default_response
    
    # Formatear el contenido
    if prefix:
        formatted_content = f"{prefix}{response_content}"
    else:
        formatted_content = response_content
    
    return formatted_content

def _get_prompt(agent_type: str, prompt_key: str = "system") -> str:
    """
    Obtiene un prompt desde el archivo YAML.
    
    Args:
        agent_type: Tipo de agente (optimista, esceptico, juez)
        prompt_key: Clave del prompt (system, enhanced, etc.)
    
    Returns:
        Template del prompt o string vacío si no se encuentra
    
    Note:
        Confía solo en prompts.yaml. No hay fallbacks hardcodeados para evitar duplicación.
    """
    if _prompts and agent_type in _prompts:
        prompt_template = _prompts[agent_type].get(prompt_key, "")
        if prompt_template:
            return prompt_template
    logger.warning(f"Prompt no encontrado para agente '{agent_type}' con clave '{prompt_key}'. Verifica prompts.yaml")
    return ""

def _get_default_response(agent_type: str) -> str:
    """
    Obtiene la respuesta por defecto desde YAML.
    
    Args:
        agent_type: Tipo de agente (optimista, esceptico, juez)
    
    Returns:
        Respuesta por defecto o string vacío si no se encuentra
    
    Note:
        Confía solo en prompts.yaml. No hay fallbacks hardcodeados para evitar duplicación.
    """
    if _prompts and agent_type in _prompts:
        default = _prompts[agent_type].get("default_response", "")
        if default:
            return default
    logger.warning(f"Respuesta por defecto no encontrada para agente '{agent_type}'. Verifica prompts.yaml")
    return ""

def nodo_optimista(state: DebateState) -> Dict[str, Any]:
    """Agente que siempre ve el lado positivo."""
    logger.info("✨ El Optimista está pensando...")
    
    prompt_template = _get_prompt("optimista", "system")
    system_prompt = prompt_template.format(topic=state['topic']) if prompt_template else _get_prompt("optimista", "system").format(topic=state['topic'])
    default_response = _get_default_response("optimista")
    
    debate_config = _config.get("debate", {})
    min_length = debate_config.get("min_response_length", MIN_RESPONSE_LENGTH)
    separator_width = debate_config.get("separator_width", SEPARATOR_WIDTH)
    
    formatted_content = _generate_agent_response(
        state=state,
        system_prompt=system_prompt,
        min_length=min_length,
        default_response=default_response,
        prefix="🟢 OPTIMISTA: ",
        separator_char="-"
    )
    
    # Log el resultado
    logger.info(f"\n{formatted_content}\n" + "-" * separator_width + "\n")
    
    return {
        "messages": [AIMessage(content=formatted_content)],
        "turn_count": state["turn_count"] + 1
    }

def nodo_esceptico(state: DebateState) -> Dict[str, Any]:
    """Agente que busca fallos y riesgos."""
    logger.info("🧐 El Escéptico está analizando...")
    
    prompt_template = _get_prompt("esceptico", "system")
    system_prompt = prompt_template.format(topic=state['topic']) if prompt_template else _get_prompt("esceptico", "system").format(topic=state['topic'])
    default_response = _get_default_response("esceptico")
    
    debate_config = _config.get("debate", {})
    min_length = debate_config.get("min_response_length", MIN_RESPONSE_LENGTH)
    separator_width = debate_config.get("separator_width", SEPARATOR_WIDTH)
    
    formatted_content = _generate_agent_response(
        state=state,
        system_prompt=system_prompt,
        min_length=min_length,
        default_response=default_response,
        prefix="🔴 ESCÉPTICO: ",
        separator_char="-"
    )
    
    logger.info(f"\n{formatted_content}\n" + "-" * separator_width + "\n")
    
    return {
        "messages": [AIMessage(content=formatted_content)],
        "turn_count": state["turn_count"] + 1
    }

def nodo_juez(state: DebateState) -> Dict[str, Any]:
    """Agente que toma la decisión final."""
    logger.info("⚖️ El Juez está redactando el veredicto...")
    
    prompt_template = _get_prompt("juez", "system")
    system_prompt = prompt_template.format(topic=state['topic']) if prompt_template else _get_prompt("juez", "system").format(topic=state['topic'])
    default_response = _get_default_response("juez")
    
    debate_config = _config.get("debate", {})
    min_verdict_length = debate_config.get("min_verdict_length", MIN_VERDICT_LENGTH)
    separator_width = debate_config.get("separator_width", SEPARATOR_WIDTH)
    
    # Primera llamada con prompt básico
    response_content = _generate_agent_response(
        state=state,
        system_prompt=system_prompt,
        min_length=min_verdict_length,
        default_response=default_response,
        prefix="",
        separator_char="=",
        use_verdict_filter=True
    )
    
    # Si la respuesta es muy corta, intentar con prompt más específico
    if len(response_content) <= min_verdict_length or any(marker in response_content for marker in DEBATE_MARKERS):
        enhanced_template = _get_prompt("juez", "enhanced")
        if enhanced_template:
            enhanced_prompt = enhanced_template.format(topic=state['topic'])
        else:
            enhanced_prompt = system_prompt + "\nCRÍTICO: Tu respuesta anterior era demasiado corta o incluía mensajes del debate. DEBES proporcionar un veredicto DETALLADO y EXPLICATIVO."
        
        response_content = _generate_agent_response(
            state=state,
            system_prompt=enhanced_prompt,
            min_length=min_verdict_length,
            default_response=default_response,
            prefix="",
            separator_char="=",
            use_verdict_filter=True
        )
    
    # Formatear el contenido
    formatted_content = f"\n🏆 VEREDICTO DEL JUEZ:\n{response_content}"
    
    logger.info(f"\n{formatted_content}\n" + "=" * separator_width + "\n")
    
    return {
        "messages": [AIMessage(content=formatted_content)]
    }