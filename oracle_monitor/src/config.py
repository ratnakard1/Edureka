"""
Configuration Module for Oracle Performance Monitoring System

This module handles all configuration settings including:
- Database connection parameters
- Email/SMTP settings
- Monitoring thresholds
- API keys for AI services
- Logging configuration

Module Usage:
    from config import Config
    config = Config()
    oracle_user = config.ORACLE_USER
    threshold = config.BLOCKED_SESSION_THRESHOLD_MINUTES

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """
    Configuration class that manages all settings for the Oracle monitoring system.
    
    This class reads configuration from environment variables and provides
    default values where appropriate. All sensitive information should be
    stored in environment variables, not hardcoded.
    """
    
    # Oracle Database Connection Settings
    ORACLE_USER: str = os.getenv('ORACLE_USER', '')
    ORACLE_PASSWORD: str = os.getenv('ORACLE_PASSWORD', '')
    ORACLE_SERVICE: str = os.getenv('ORACLE_SERVICE', '')
    ORACLE_HOST: str = os.getenv('ORACLE_HOST', 'localhost')
    ORACLE_PORT: int = int(os.getenv('ORACLE_PORT', '1521'))
    
    # Email Configuration for Alerts
    SMTP_HOST: str = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    SMTP_PORT: int = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USERNAME: str = os.getenv('SMTP_USERNAME', '')
    SMTP_PASSWORD: str = os.getenv('SMTP_PASSWORD', '')
    ALERT_EMAIL: str = os.getenv('ALERT_EMAIL', 'ratnakard@amdocs.com')
    
    # Google Gemini API Configuration
    GEMINI_API_KEY: str = os.getenv('GEMINI_API_KEY', '')
    GEMINI_MODEL: str = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
    
    # Monitoring Thresholds
    BLOCKED_SESSION_THRESHOLD_MINUTES: int = int(os.getenv('BLOCKED_SESSION_THRESHOLD_MINUTES', '5'))
    TABLESPACE_ALERT_THRESHOLD: float = float(os.getenv('TABLESPACE_ALERT_THRESHOLD', '90'))
    TABLESPACE_CRITICAL_THRESHOLD: float = float(os.getenv('TABLESPACE_CRITICAL_THRESHOLD', '95'))
    
    # Monitoring Interval (in seconds)
    MONITORING_INTERVAL_SECONDS: int = int(os.getenv('MONITORING_INTERVAL_SECONDS', '300'))
    
    # Logging Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = os.getenv('LOG_FILE', 'logs/oracle_monitor.log')
    
    @classmethod
    def validate(cls) -> tuple[bool, list[str]]:
        """
        Validate that all required configuration parameters are present.
        
        Returns:
            tuple: (is_valid, list_of_missing_parameters)
                - is_valid: Boolean indicating if all required params are present
                - list_of_missing_parameters: List of missing parameter names
        
        Example:
            is_valid, missing = Config.validate()
            if not is_valid:
                print(f"Missing required config: {missing}")
        """
        required_params = [
            ('ORACLE_USER', cls.ORACLE_USER),
            ('ORACLE_PASSWORD', cls.ORACLE_PASSWORD),
            ('ORACLE_SERVICE', cls.ORACLE_SERVICE),
            ('GEMINI_API_KEY', cls.GEMINI_API_KEY),
            ('SMTP_USERNAME', cls.SMTP_USERNAME),
            ('SMTP_PASSWORD', cls.SMTP_PASSWORD),
        ]
        
        missing = []
        for param_name, param_value in required_params:
            if not param_value:
                missing.append(param_name)
        
        return len(missing) == 0, missing
    
    @classmethod
    def get_oracle_dsn(cls) -> str:
        """
        Construct the Oracle Database DSN (Data Source Name) string.
        
        Returns:
            str: Complete DSN string for Oracle connection
            
        Example:
            dsn = Config.get_oracle_dsn()
            # Returns: "host:1521/service_name"
        """
        return f"{cls.ORACLE_HOST}:{cls.ORACLE_PORT}/{cls.ORACLE_SERVICE}"
    
    @classmethod
    def get_connection_params(cls) -> dict:
        """
        Get Oracle connection parameters as a dictionary.
        
        Returns:
            dict: Dictionary containing connection parameters
            
        Example:
            params = Config.get_connection_params()
            connection = oracledb.connect(**params)
        """
        return {
            'user': cls.ORACLE_USER,
            'password': cls.ORACLE_PASSWORD,
            'dsn': cls.get_oracle_dsn()
        }
    
    @classmethod
    def display_config(cls, hide_sensitive: bool = True) -> dict:
        """
        Display current configuration (for debugging/verification).
        
        Args:
            hide_sensitive: If True, mask sensitive information like passwords
            
        Returns:
            dict: Configuration dictionary with potentially masked values
            
        Example:
            config_dict = Config.display_config()
            print(config_dict)
        """
        def mask_value(value: str) -> str:
            """Mask sensitive values by showing only first 2 chars"""
            if not value or len(value) < 2:
                return '***'
            return f"{value[:2]}{'*' * (len(value) - 2)}"
        
        config_dict = {
            'ORACLE_USER': cls.ORACLE_USER if not hide_sensitive else mask_value(cls.ORACLE_USER),
            'ORACLE_PASSWORD': '***' if hide_sensitive else cls.ORACLE_PASSWORD,
            'ORACLE_SERVICE': cls.ORACLE_SERVICE,
            'ORACLE_HOST': cls.ORACLE_HOST,
            'ORACLE_PORT': cls.ORACLE_PORT,
            'SMTP_HOST': cls.SMTP_HOST,
            'SMTP_PORT': cls.SMTP_PORT,
            'ALERT_EMAIL': cls.ALERT_EMAIL,
            'GEMINI_MODEL': cls.GEMINI_MODEL,
            'BLOCKED_SESSION_THRESHOLD_MINUTES': cls.BLOCKED_SESSION_THRESHOLD_MINUTES,
            'TABLESPACE_ALERT_THRESHOLD': cls.TABLESPACE_ALERT_THRESHOLD,
            'TABLESPACE_CRITICAL_THRESHOLD': cls.TABLESPACE_CRITICAL_THRESHOLD,
            'MONITORING_INTERVAL_SECONDS': cls.MONITORING_INTERVAL_SECONDS,
        }
        
        return config_dict


# Example usage when running this module directly
if __name__ == '__main__':
    print("Oracle Performance Monitoring System - Configuration")
    print("=" * 60)
    
    # Validate configuration
    is_valid, missing = Config.validate()
    
    if not is_valid:
        print(f"\n❌ Configuration Error: Missing required parameters:")
        for param in missing:
            print(f"   - {param}")
        print("\nPlease set these environment variables or create a .env file")
    else:
        print("\n✅ Configuration is valid!")
        print("\nCurrent Configuration:")
        for key, value in Config.display_config().items():
            print(f"   {key}: {value}")
