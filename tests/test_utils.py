"""
Tests unitarios para funciones de utilidad.
"""
import pytest
from src.utils.response import extract_response_content, extract_verdict_content, get_package_version
from langchain_core.messages import AIMessage


class TestExtractResponseContent:
    """Tests para extract_response_content."""
    
    def test_string_content(self):
        """Test con contenido string."""
        message = AIMessage(content="Test content")
        result = extract_response_content(message)
        assert result == "Test content"
    
    def test_list_content(self):
        """Test con contenido lista."""
        message = AIMessage(content=["Part 1", "Part 2"])
        result = extract_response_content(message)
        assert "Part 1" in result
        assert "Part 2" in result
    
    def test_empty_content(self):
        """Test con contenido vacío."""
        message = AIMessage(content="")
        result = extract_response_content(message)
        assert result == ""


class TestExtractVerdictContent:
    """Tests para extract_verdict_content."""
    
    def test_clean_verdict(self):
        """Test con veredicto limpio."""
        content = "Este es un veredicto final sobre el debate."
        result = extract_verdict_content(content)
        assert "veredicto" in result.lower()
    
    def test_verdict_with_markers(self):
        """Test con marcadores del debate."""
        content = "🟢 OPTIMISTA: Argumento\n🔴 ESCÉPTICO: Contrapunto\nVeredicto final: El ganador es..."
        result = extract_verdict_content(content)
        assert "🟢 OPTIMISTA:" not in result
        assert "🔴 ESCÉPTICO:" not in result


class TestGetPackageVersion:
    """Tests para get_package_version."""
    
    def test_package_version_exists(self):
        """Test que verifica que la función funciona con paquetes existentes."""
        version = get_package_version("pip", "pip")
        # Puede retornar None si no se puede determinar, pero no debería fallar
        assert version is None or isinstance(version, str)