"""
Tests para el router del debate.
"""
import pytest
from langchain_core.messages import HumanMessage
from src.debate.router import router_debate
from src.debate.state import DebateState


class TestRouterDebate:
    """Tests para router_debate."""
    
    def test_continuar_con_turn_count_bajo(self):
        """Test que retorna 'continuar' cuando turn_count < MAX_TURNS."""
        state: DebateState = {
            "messages": [HumanMessage(content="Test")],
            "topic": "Test topic",
            "turn_count": 2
        }
        result = router_debate(state)
        assert result == "continuar"
    
    def test_ir_al_juez_con_turn_count_alto(self):
        """Test que retorna 'ir_al_juez' cuando turn_count >= MAX_TURNS."""
        state: DebateState = {
            "messages": [HumanMessage(content="Test")],
            "topic": "Test topic",
            "turn_count": 4
        }
        result = router_debate(state)
        assert result == "ir_al_juez"
    
    def test_ir_al_juez_con_turn_count_mayor(self):
        """Test que retorna 'ir_al_juez' cuando turn_count > MAX_TURNS."""
        state: DebateState = {
            "messages": [HumanMessage(content="Test")],
            "topic": "Test topic",
            "turn_count": 5
        }
        result = router_debate(state)
        assert result == "ir_al_juez"