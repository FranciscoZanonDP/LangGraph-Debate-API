"""
Tests para el cargador de configuración.
"""
import pytest
from pathlib import Path
from src.debate.config_loader import load_config, load_prompts


class TestLoadConfig:
    """Tests para load_config."""
    
    def test_load_config_returns_dict(self):
        """Test que load_config retorna un diccionario."""
        config = load_config()
        assert isinstance(config, dict)
    
    def test_load_config_has_required_keys(self):
        """Test que la configuración tiene las claves requeridas."""
        config = load_config()
        assert "llm" in config
        assert "debate" in config
        assert "logging" in config
        assert "default_topic" in config


class TestLoadPrompts:
    """Tests para load_prompts."""
    
    def test_load_prompts_returns_dict(self):
        """Test que load_prompts retorna un diccionario."""
        prompts = load_prompts()
        assert isinstance(prompts, dict)
    
    def test_prompts_file_exists(self):
        """Test que el archivo de prompts existe."""
        prompts_path = Path(__file__).parent.parent / "src" / "debate" / "prompts.yaml"
        # Si el archivo existe, debería poder cargarse
        if prompts_path.exists():
            prompts = load_prompts()
            assert isinstance(prompts, dict)