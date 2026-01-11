"""
Lógica de control (router) para el debate.
"""
from .state import DebateState
from .constants import MAX_TURNS
from .config_loader import load_config

# Cachear max_turns al importar el módulo
_config = load_config()
_max_turns = _config.get("debate", {}).get("max_turns", MAX_TURNS)

def router_debate(state: DebateState):
    """
    Decide si el debate continúa o si llamamos al juez.
    
    Usa max_turns desde la configuración (config.yaml) en lugar de constants.py
    para permitir personalización sin modificar código.
    """
    if state["turn_count"] >= _max_turns:
        return "ir_al_juez"
    else:
        return "continuar"
