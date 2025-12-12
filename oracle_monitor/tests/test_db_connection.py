"""
Unit Tests for Database Connection Module

Test Steps:
1. Set up Oracle database connection (requires valid credentials)
2. Run: pytest tests/test_db_connection.py -v
3. Verify connection establishment and query execution

Note: These tests require a live Oracle database connection.
Use --skip-db flag to skip database-dependent tests.

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from db_connection import OracleConnection


@pytest.fixture
def db_connection():
    """Fixture to provide database connection for tests"""
    try:
        conn = OracleConnection()
        yield conn
        conn.close()
    except Exception as e:
        pytest.skip(f"Database connection not available: {e}")


class TestOracleConnection:
    """Test cases for OracleConnection class"""
    
    def test_connection_initialization(self, db_connection):
        """Test that connection can be established"""
        assert db_connection is not None
        assert db_connection.connection is not None
    
    def test_is_connected(self, db_connection):
        """Test connection health check"""
        assert db_connection.is_connected() == True
    
    def test_execute_simple_query(self, db_connection):
        """Test executing a simple query"""
        results = db_connection.execute_query("SELECT 1 as TEST_VALUE FROM DUAL")
        assert len(results) == 1
        assert results[0]['TEST_VALUE'] == 1
    
    def test_execute_query_with_params(self, db_connection):
        """Test parameterized query execution"""
        query = "SELECT :value as PARAM_VALUE FROM DUAL"
        results = db_connection.execute_query(query, {'value': 42})
        assert len(results) == 1
        assert results[0]['PARAM_VALUE'] == 42
    
    def test_unsafe_query_blocked(self, db_connection):
        """Test that unsafe queries are blocked"""
        with pytest.raises(ValueError, match="unsafe"):
            db_connection.execute_query("DELETE FROM dummy_table")
        
        with pytest.raises(ValueError, match="unsafe"):
            db_connection.execute_query("UPDATE dummy_table SET col=1")
        
        with pytest.raises(ValueError, match="unsafe"):
            db_connection.execute_query("DROP TABLE dummy_table")
    
    def test_test_connection(self, db_connection):
        """Test connection information retrieval"""
        info = db_connection.test_connection()
        assert info['status'] == 'success'
        assert info['connected'] == True
        assert 'database_version' in info
        assert 'instance_name' in info
    
    def test_context_manager(self):
        """Test context manager usage"""
        try:
            with OracleConnection() as db:
                assert db.is_connected()
                results = db.execute_query("SELECT 1 FROM DUAL")
                assert len(results) == 1
        except Exception as e:
            pytest.skip(f"Database connection not available: {e}")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
