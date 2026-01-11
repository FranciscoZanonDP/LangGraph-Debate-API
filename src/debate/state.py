import operator
from typing import Annotated, TypedDict, List
from langchain_core.messages import BaseMessage

class DebateState(TypedDict):
    """
    Este es el 'cerebro' compartido. Todos los agentes leen y escriben aquí.
    """
    # La historia de la conversación. operator.add une la lista nueva con la vieja.
    messages: Annotated[List[BaseMessage], operator.add]
    # El tema del debate actual
    topic: str
    # Contador para saber cuándo parar
    turn_count: int
