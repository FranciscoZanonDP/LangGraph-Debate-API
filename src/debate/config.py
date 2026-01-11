"""
Configuración del LLM y carga de configuración externa.
"""
import os
from typing import TYPE_CHECKING, Optional
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from .config_loader import load_config

if TYPE_CHECKING:
    from langchain_google_genai import ChatGoogleGenerativeAI

# Variable global para almacenar la instancia del LLM (lazy initialization)
_llm_instance: Optional[ChatGoogleGenerativeAI] = None

def _ensure_env_loaded() -> None:
    """
    Carga las variables de entorno y valida que exista GOOGLE_API_KEY.
    Solo se ejecuta cuando es necesario.
    """
    load_dotenv()
    
    # Verificación rápida de seguridad
    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("❌ ERROR: No se encontró GOOGLE_API_KEY en el archivo .env")
    
    # Configuración de LangSmith (Opcional pero recomendado para ver el trace)
    # Si las variables LANGCHAIN_API_KEY están en el .env, esto se activa solo.
    os.environ["LANGCHAIN_PROJECT"] = "debate-agentes-gemini"

def get_llm() -> ChatGoogleGenerativeAI:
    """
    Obtiene la instancia del LLM (lazy initialization).
    
    La instancia se crea solo cuando se necesita, no al importar el módulo.
    Esto facilita el testing y evita errores si falta .env durante la importación.
    
    Returns:
        Instancia de ChatGoogleGenerativeAI configurada
    """
    global _llm_instance
    
    if _llm_instance is None:
        _ensure_env_loaded()
        
        # Cargar configuración externa
        config = load_config()
        llm_config = config.get("llm", {})
        
        # Instanciamos el modelo Gemini con configuración externa o valores por defecto
        _llm_instance = ChatGoogleGenerativeAI(
            model=llm_config.get("model", "gemini-2.5-flash-lite"),
            temperature=llm_config.get("temperature", 0.7),
            convert_system_message_to_human=llm_config.get("convert_system_message_to_human", True)
        )
    
    return _llm_instance

# Para compatibilidad con código existente que usa `from .config import llm`
# Esta propiedad permite el acceso directo pero usa lazy initialization
class _LLMAccessor:
    """Accesor para el LLM que permite sintaxis `llm.invoke()` con lazy initialization."""
    
    def __getattr__(self, name: str):
        return getattr(get_llm(), name)
    
    def __call__(self, *args, **kwargs):
        return get_llm()(*args, **kwargs)

# Exportar un objeto que se comporta como el LLM pero con lazy initialization
llm = _LLMAccessor()
