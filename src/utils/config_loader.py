import yaml
from pathlib import Path
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class ConfigLoader:
    @staticmethod
    def load(config_path: str = None) -> Dict[str, Any]:
        """Load configuration from file or use defaults"""
        default_config_path = Path(__file__).parent.parent.parent / "config" / "default_config.yaml"
        
        # Load default config
        with open(default_config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # Override with user config if provided
        if config_path:
            user_config_path = Path(config_path)
            if user_config_path.exists():
                try:
                    with open(user_config_path, 'r', encoding='utf-8') as f:
                        user_config = yaml.safe_load(f)
                    
                    # Merge configurations (deep merge)
                    config = ConfigLoader._deep_merge(config, user_config)
                    logger.info(f"Loaded configuration from {config_path}")
                except Exception as e:
                    logger.error(f"Error loading user config: {e}")
            else:
                logger.warning(f"Config file not found: {config_path}")
        
        # Set default values for required fields
        config.setdefault('sources', {})
        config['sources'].setdefault('code', {'enabled': True})
        config['sources'].setdefault('docker', {'enabled': True})
        config['sources'].setdefault('terraform', {'enabled': True})
        
        config.setdefault('output', {})
        config['output'].setdefault('directory', './docs/architecture')
        config['output'].setdefault('formats', ['plantuml', 'mermaid'])
        
        return config
    
    @staticmethod
    def _deep_merge(base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries"""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ConfigLoader._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result