"""
Configuration Manager for Tribal Trust Ledger
Handles loading and managing system configuration from YAML and environment variables.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from loguru import logger


class ConfigManager:
    """Manages configuration for the Tribal Trust Ledger system."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the configuration manager.
        
        Args:
            config_path: Path to configuration file. Defaults to 'config.yaml' in current directory.
        """
        self.config_path = config_path or "config.yaml"
        self.config = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file and environment variables."""
        try:
            # Load base configuration from YAML
            if Path(self.config_path).exists():
                with open(self.config_path, 'r') as file:
                    self.config = yaml.safe_load(file)
                logger.info(f"Configuration loaded from {self.config_path}")
            else:
                logger.warning(f"Configuration file {self.config_path} not found, using defaults")
                self.config = self._get_default_config()
            
            # Override with environment variables
            self._override_with_env_vars()
            
            # Validate configuration
            self._validate_config()
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            self.config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration when no config file is available."""
        return {
            'hardware': {
                'eink_display': {
                    'type': 'epd4in2',
                    'rotation': 0,
                    'width': 400,
                    'height': 300
                },
                'leds': {
                    'data_update_pin': 18,
                    'error_pin': 23,
                    'heartbeat_pin': 24
                }
            },
            'display': {
                'refresh_interval': 60,
                'font_size_large': 48,
                'font_size_medium': 32,
                'font_size_small': 24,
                'font_size_tiny': 16
            },
            'logging': {
                'level': 'INFO',
                'file': '/var/log/tribal_trust_ledger.log'
            }
        }
    
    def _override_with_env_vars(self):
        """Override configuration values with environment variables."""
        # Telegram configuration
        if os.getenv('TELEGRAM_BOT_TOKEN'):
            self.config.setdefault('data_sources', {}).setdefault('telegram_mood', {})
            self.config['data_sources']['telegram_mood']['bot_token'] = os.getenv('TELEGRAM_BOT_TOKEN')
        
        if os.getenv('TELEGRAM_CHAT_ID'):
            self.config.setdefault('data_sources', {}).setdefault('telegram_mood', {})
            self.config['data_sources']['telegram_mood']['chat_id'] = os.getenv('TELEGRAM_CHAT_ID')
        
        # AWS S3 configuration
        if os.getenv('S3_BUCKET_NAME'):
            self.config.setdefault('aws', {})
            self.config['aws']['bucket_name'] = os.getenv('S3_BUCKET_NAME')
        
        if os.getenv('AWS_REGION'):
            self.config.setdefault('aws', {})
            self.config['aws']['region'] = os.getenv('AWS_REGION')
        
        if os.getenv('AWS_ACCESS_KEY_ID'):
            self.config.setdefault('aws', {})
            self.config['aws']['access_key'] = os.getenv('AWS_ACCESS_KEY_ID')
        
        if os.getenv('AWS_SECRET_ACCESS_KEY'):
            self.config.setdefault('aws', {})
            self.config['aws']['secret_key'] = os.getenv('AWS_SECRET_ACCESS_KEY')
        
        # Heartbeat server
        if os.getenv('HEARTBEAT_SERVER_URL'):
            self.config.setdefault('heartbeat', {})
            self.config['heartbeat']['server_url'] = os.getenv('HEARTBEAT_SERVER_URL')
        
        # Delivery API
        if os.getenv('DELIVERY_API_KEY'):
            self.config.setdefault('data_sources', {}).setdefault('delivery_trust', {})
            self.config['data_sources']['delivery_trust']['api_key'] = os.getenv('DELIVERY_API_KEY')
        
        if os.getenv('DELIVERY_API_URL'):
            self.config.setdefault('data_sources', {}).setdefault('delivery_trust', {})
            self.config['data_sources']['delivery_trust']['api_url'] = os.getenv('DELIVERY_API_URL')
        
        # Power monitoring
        if os.getenv('POWER_MONITORING_API_KEY'):
            self.config.setdefault('data_sources', {}).setdefault('power_reliability', {})
            self.config['data_sources']['power_reliability']['api_key'] = os.getenv('POWER_MONITORING_API_KEY')
        
        if os.getenv('POWER_MONITORING_API_URL'):
            self.config.setdefault('data_sources', {}).setdefault('power_reliability', {})
            self.config['data_sources']['power_reliability']['api_url'] = os.getenv('POWER_MONITORING_API_URL')
        
        # GPS tags
        if os.getenv('GPS_TAGS_API_KEY'):
            self.config.setdefault('gps', {})
            self.config['gps']['api_key'] = os.getenv('GPS_TAGS_API_KEY')
        
        if os.getenv('GPS_TAGS_API_URL'):
            self.config.setdefault('gps', {})
            self.config['gps']['api_url'] = os.getenv('GPS_TAGS_API_URL')
    
    def _validate_config(self):
        """Validate the loaded configuration."""
        required_sections = ['hardware', 'display', 'logging']
        
        for section in required_sections:
            if section not in self.config:
                logger.warning(f"Missing required configuration section: {section}")
        
        # Validate hardware configuration
        if 'hardware' in self.config:
            hw = self.config['hardware']
            if 'eink_display' not in hw:
                logger.warning("Missing e-ink display configuration")
            if 'leds' not in hw:
                logger.warning("Missing LED configuration")
        
        # Validate data sources
        if 'data_sources' in self.config:
            ds = self.config['data_sources']
            if 'telegram_mood' in ds:
                tm = ds['telegram_mood']
                if 'bot_token' not in tm or 'chat_id' not in tm:
                    logger.warning("Incomplete Telegram configuration")
        
        # Validate AWS configuration
        if 'aws' in self.config:
            aws = self.config['aws']
            required_aws = ['bucket_name', 'region', 'access_key', 'secret_key']
            for req in required_aws:
                if req not in aws:
                    logger.warning(f"Missing AWS configuration: {req}")
        
        # Validate heartbeat configuration
        if 'heartbeat' in self.config:
            hb = self.config['heartbeat']
            if 'server_url' not in hb:
                logger.warning("Missing heartbeat server URL")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value using dot notation.
        
        Args:
            key: Configuration key (e.g., 'hardware.eink_display.type')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get an entire configuration section.
        
        Args:
            section: Section name
            
        Returns:
            Configuration section dictionary
        """
        return self.config.get(section, {})
    
    def set(self, key: str, value: Any):
        """
        Set a configuration value using dot notation.
        
        Args:
            key: Configuration key (e.g., 'hardware.eink_display.type')
            value: Value to set
        """
        keys = key.split('.')
        config = self.config
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Set the value
        config[keys[-1]] = value
    
    def reload(self):
        """Reload configuration from file and environment variables."""
        logger.info("Reloading configuration...")
        self._load_config()
    
    def save(self, path: Optional[str] = None):
        """
        Save current configuration to file.
        
        Args:
            path: Path to save configuration. Defaults to original config path.
        """
        save_path = path or self.config_path
        
        try:
            with open(save_path, 'w') as file:
                yaml.dump(self.config, file, default_flow_style=False, indent=2)
            logger.info(f"Configuration saved to {save_path}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
    
    def get_all(self) -> Dict[str, Any]:
        """Get the complete configuration dictionary."""
        return self.config.copy() 