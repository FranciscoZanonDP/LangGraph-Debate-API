"""
Construcción del grafo de LangGraph.
"""
from langgraph.graph import StateGraph, END
from .state import DebateState
from .agents import nodo_optimista, nodo_esceptico, nodo_juez
from .router import router_debate

def create_debate_graph():
    """Crea y compila el grafo del debate."""
    # 1. Inicializar grafo
    workflow = StateGraph(DebateState)
    
    # 2. Agregar nodos
    workflow.add_node("optimista", nodo_optimista)
    workflow.add_node("esceptico", nodo_esceptico)
    workflow.add_node("juez", nodo_juez)
    
    # 3. Definir flujo
    # Empezamos con el optimista
    workflow.set_entry_point("optimista")
    
    # Del optimista siempre vamos al escéptico
    workflow.add_edge("optimista", "esceptico")
    
    # Del escéptico tomamos una decisión condicional
    workflow.add_conditional_edges(
        "esceptico",
        router_debate,
        {
            "continuar": "optimista", # Bucle: vuelve al optimista
            "ir_al_juez": "juez"      # Salida: va al juez
        }
    )
    
    # El juez marca el final del proceso
    workflow.add_edge("juez", END)
    
    # 4. Compilar la aplicación
    return workflow.compile()
