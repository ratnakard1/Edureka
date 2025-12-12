"""
Unit Tests for Configuration Module

Test Steps:
1. Run: pytest tests/test_config.py -v
2. Verify all configuration parameters are loaded correctly
3. Check validation logic works as expected

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import pytest
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from config import Config


class TestConfig:
    """Test cases for Config class"""
    
    def test_config_loads_defaults(self):
        """Test that default configuration values are set"""
        assert Config.ORACLE_HOST == os.getenv('ORACLE_HOST', 'localhost')
        assert Config.ORACLE_PORT == int(os.getenv('ORACLE_PORT', '1521'))
        assert Config.MONITORING_INTERVAL_SECONDS >= 0
    
    def test_get_oracle_dsn(self):
        """Test DSN string generation"""
        dsn = Config.get_oracle_dsn()
        assert ':' in dsn
        assert '/' in dsn
        assert Config.ORACLE_SERVICE in dsn
    
    def test_get_connection_params(self):
        """Test connection parameters dictionary"""
        params = Config.get_connection_params()
        assert 'user' in params
        assert 'password' in params
        assert 'dsn' in params
    
    def test_display_config_masks_sensitive(self):
        """Test that sensitive info is masked in display"""
        display = Config.display_config(hide_sensitive=True)
        
        # Password should be fully masked
        if Config.ORACLE_PASSWORD:
            assert display['ORACLE_PASSWORD'] == '***'
    
    def test_validation(self):
        """Test configuration validation"""
        is_valid, missing = Config.validate()
        
        # Should return tuple
        assert isinstance(is_valid, bool)
        assert isinstance(missing, list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
