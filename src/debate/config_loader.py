"""
Carga configuración desde archivo YAML.
"""
import os
import yaml
from functools import lru_cache
from pathlib import Path
from typing import Dict, Any, Optional
from .constants import (
    DEFAULT_MODEL, DEFAULT_TEMPERATURE, MAX_RETRIES, MIN_RESPONSE_LENGTH,
    MIN_VERDICT_LENGTH, MAX_TURNS, SEPARATOR_WIDTH, DEFAULT_TOPIC, INITIAL_MESSAGE
)

def _validate_config_schema(config: Dict[str, Any]) -> None:
    """
    Valida la estructura del esquema de configuración.
    
    Args:
        config: Diccionario de configuración a validar
    
    Raises:
        ValueError: Si la configuración no cumple con el esquema esperado
    """
    import logging
    logger = logging.getLogger("debate_system")
    
    errors = []
    
    # Validar sección llm
    if "llm" in config:
        llm_config = config["llm"]
        if not isinstance(llm_config, dict):
            errors.append("La sección 'llm' debe ser un diccionario")
        else:
            if "model" in llm_config and not isinstance(llm_config["model"], str):
                errors.append("'llm.model' debe ser una cadena de texto")
            if "temperature" in llm_config:
                temp = llm_config["temperature"]
                if not isinstance(temp, (int, float)) or not (0 <= temp <= 2):
                    errors.append("'llm.temperature' debe ser un número entre 0 y 2")
    
    # Validar sección debate
    if "debate" in config:
        debate_config = config["debate"]
        if not isinstance(debate_config, dict):
            errors.append("La sección 'debate' debe ser un diccionario")
        else:
            int_fields = ["max_turns", "max_retries", "min_response_length", "min_verdict_length", "separator_width"]
            for field in int_fields:
                if field in debate_config:
                    value = debate_config[field]
                    if not isinstance(value, int) or value < 0:
                        errors.append(f"'debate.{field}' debe ser un entero positivo")
    
    # Validar sección logging
    if "logging" in config:
        logging_config = config["logging"]
        if not isinstance(logging_config, dict):
            errors.append("La sección 'logging' debe ser un diccionario")
        else:
            if "level" in logging_config:
                level = logging_config["level"]
                valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
                if not isinstance(level, str) or level.upper() not in valid_levels:
                    errors.append(f"'logging.level' debe ser uno de: {', '.join(valid_levels)}")
            if "format" in logging_config and not isinstance(logging_config["format"], str):
                errors.append("'logging.format' debe ser una cadena de texto")
            if "file" in logging_config and logging_config["file"] is not None:
                if not isinstance(logging_config["file"], str):
                    errors.append("'logging.file' debe ser una cadena de texto (ruta) o null")
    
    # Validar campos de nivel superior
    if "default_topic" in config and not isinstance(config["default_topic"], str):
        errors.append("'default_topic' debe ser una cadena de texto")
    if "initial_message" in config and not isinstance(config["initial_message"], str):
        errors.append("'initial_message' debe ser una cadena de texto")
    
    if errors:
        error_msg = "Errores de validación en config.yaml:\n  - " + "\n  - ".join(errors)
        logger.warning(error_msg)
        # No lanzar excepción, solo loguear warnings y usar valores por defecto

def _load_config_internal(config_path: Path) -> Dict[str, Any]:
    """
    Función interna para cargar configuración desde un path específico.
    """
    default_config = {
        "llm": {
            "model": DEFAULT_MODEL,
            "temperature": DEFAULT_TEMPERATURE,
            "convert_system_message_to_human": True
        },
        "debate": {
            "max_turns": MAX_TURNS,
            "max_retries": MAX_RETRIES,
            "min_response_length": MIN_RESPONSE_LENGTH,
            "min_verdict_length": MIN_VERDICT_LENGTH,
            "separator_width": SEPARATOR_WIDTH
        },
        "logging": {
            "level": "INFO",
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "file": None
        },
        "default_topic": DEFAULT_TOPIC,
        "initial_message": INITIAL_MESSAGE
    }
    
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                file_config = yaml.safe_load(f) or {}
                
                # Validar esquema antes de hacer merge
                _validate_config_schema(file_config)
                
                # Merge con configuración por defecto
                merged_config = _merge_dicts(default_config, file_config)
                
                # Validar esquema del resultado final (por si hay valores inválidos)
                _validate_config_schema(merged_config)
                
                return merged_config
        except yaml.YAMLError as e:
            # Error de sintaxis YAML
            import logging
            logger = logging.getLogger("debate_system")
            logger.error(f"Error de sintaxis YAML en {config_path}: {e}. Usando valores por defecto.")
            return default_config
        except Exception as e:
            # Si hay error al cargar, usar defaults
            import logging
            logger = logging.getLogger("debate_system")
            logger.warning(f"No se pudo cargar configuración de {config_path}: {e}. Usando valores por defecto.")
            return default_config
    else:
        return default_config

@lru_cache(maxsize=1)
def _load_default_config() -> Dict[str, Any]:
    """
    Carga la configuración por defecto (desde config.yaml en la raíz).
    Cacheada para evitar múltiples lecturas.
    """
    root_dir = Path(__file__).parent.parent.parent
    config_path = root_dir / "config.yaml"
    return _load_config_internal(config_path)

def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Carga configuración desde archivo YAML.
    Si no existe el archivo, usa valores por defecto.
    
    Args:
        config_path: Ruta al archivo de configuración (default: config.yaml en la raíz)
    
    Returns:
        Diccionario con la configuración
    
    Note:
        La configuración por defecto se cachea para mejorar el rendimiento.
    """
    if config_path is None:
        return _load_default_config()
    else:
        return _load_config_internal(Path(config_path))

def _merge_dicts(default: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge recursivo de diccionarios.
    """
    result = default.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_dicts(result[key], value)
        else:
            result[key] = value
    return result

def _load_prompts_internal(prompts_path: Path) -> Dict[str, Dict[str, str]]:
    """
    Función interna para cargar prompts desde un path específico.
    """
    if prompts_path.exists():
        try:
            with open(prompts_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            import logging
            logger = logging.getLogger("debate_system")
            logger.error(f"No se pudo cargar prompts de {prompts_path}: {e}")
            return {}
    else:
        import logging
        logger = logging.getLogger("debate_system")
        logger.warning(f"Archivo de prompts no encontrado: {prompts_path}")
        return {}

@lru_cache(maxsize=1)
def _load_default_prompts() -> Dict[str, Dict[str, str]]:
    """
    Carga los prompts por defecto (desde prompts.yaml en src/debate/).
    Cacheada para evitar múltiples lecturas.
    """
    prompts_path = Path(__file__).parent / "prompts.yaml"
    return _load_prompts_internal(prompts_path)

def load_prompts(prompts_path: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """
    Carga prompts desde archivo YAML.
    
    Args:
        prompts_path: Ruta al archivo de prompts (default: prompts.yaml en src/debate/)
    
    Returns:
        Diccionario con los prompts
    
    Note:
        Los prompts por defecto se cachean para mejorar el rendimiento.
    """
    if prompts_path is None:
        return _load_default_prompts()
    else:
        return _load_prompts_internal(Path(prompts_path))
