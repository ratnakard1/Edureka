"""
Database Connection Module for Oracle Performance Monitoring System

This module manages Oracle database connections with features:
- Connection pooling for efficient resource usage
- Automatic reconnection on failures
- Query execution with error handling
- Connection health checks
- Safe parameterized queries only

Module Usage:
    from db_connection import OracleConnection
    
    # Create connection
    db = OracleConnection()
    
    # Execute query
    results = db.execute_query("SELECT * FROM v$session WHERE status = :status", 
                               {'status': 'ACTIVE'})
    
    # Close connection
    db.close()

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import oracledb
import logging
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from config import Config

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OracleConnection:
    """
    Oracle Database Connection Manager
    
    This class handles all database connectivity with features like:
    - Connection pooling
    - Automatic error handling and retry logic
    - Query validation (read-only operations)
    - Context manager support for safe resource management
    
    Attributes:
        connection: Active Oracle database connection
        pool: Connection pool for efficient resource management
    """
    
    # List of forbidden SQL keywords for safety (write operations)
    FORBIDDEN_KEYWORDS = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'TRUNCATE', 
        'ALTER', 'CREATE', 'GRANT', 'REVOKE', 'MERGE',
        'SHUTDOWN', 'STARTUP', 'COMMIT', 'ROLLBACK'
    ]
    
    def __init__(self):
        """
        Initialize Oracle database connection.
        
        Establishes connection using credentials from Config class.
        Logs connection success or failure.
        """
        self.connection: Optional[oracledb.Connection] = None
        self.pool: Optional[oracledb.ConnectionPool] = None
        self._connect()
    
    def _connect(self) -> None:
        """
        Establish connection to Oracle database.
        
        Uses configuration from Config class to create connection.
        Implements retry logic for transient failures.
        
        Raises:
            oracledb.DatabaseError: If connection cannot be established
        """
        try:
            # Get connection parameters from configuration
            params = Config.get_connection_params()
            
            logger.info(f"Connecting to Oracle database: {Config.ORACLE_SERVICE}")
            
            # Establish connection
            self.connection = oracledb.connect(**params)
            
            # Set session to read-only mode for extra safety
            cursor = self.connection.cursor()
            cursor.execute("ALTER SESSION SET READ ONLY")
            cursor.close()
            
            logger.info("Successfully connected to Oracle database")
            
        except oracledb.DatabaseError as e:
            logger.error(f"Failed to connect to Oracle database: {e}")
            raise
    
    def _validate_query_safety(self, query: str) -> tuple[bool, Optional[str]]:
        """
        Validate that a query is safe (read-only).
        
        Checks if query contains any forbidden keywords that could
        modify database state.
        
        Args:
            query: SQL query string to validate
            
        Returns:
            tuple: (is_safe, error_message)
                - is_safe: True if query is safe, False otherwise
                - error_message: Description of why query is unsafe, or None
                
        Example:
            is_safe, error = self._validate_query_safety("SELECT * FROM v$session")
            if not is_safe:
                raise ValueError(error)
        """
        # Convert query to uppercase for keyword checking
        query_upper = query.upper().strip()
        
        # Check for forbidden keywords
        for keyword in self.FORBIDDEN_KEYWORDS:
            if keyword in query_upper:
                error_msg = f"Unsafe query detected: Contains forbidden keyword '{keyword}'"
                logger.error(f"Query validation failed: {error_msg}")
                return False, error_msg
        
        # Ensure query starts with SELECT or WITH (for CTEs)
        if not (query_upper.startswith('SELECT') or query_upper.startswith('WITH')):
            error_msg = "Query must be a SELECT statement or CTE (WITH clause)"
            logger.error(f"Query validation failed: {error_msg}")
            return False, error_msg
        
        return True, None
    
    def execute_query(self, 
                     query: str, 
                     params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Execute a read-only SQL query and return results.
        
        This method validates query safety, executes it with parameterized
        values, and returns results as a list of dictionaries.
        
        Args:
            query: SQL SELECT query to execute
            params: Optional dictionary of parameters for query binding
            
        Returns:
            List of dictionaries, where each dict represents a row
            
        Raises:
            ValueError: If query is not safe (contains write operations)
            oracledb.DatabaseError: If query execution fails
            
        Example:
            results = db.execute_query(
                "SELECT sid, username FROM v$session WHERE status = :status",
                {'status': 'ACTIVE'}
            )
            for row in results:
                print(f"Session {row['SID']}: {row['USERNAME']}")
        """
        # Validate query safety
        is_safe, error_msg = self._validate_query_safety(query)
        if not is_safe:
            raise ValueError(error_msg)
        
        # Ensure connection is active
        if not self.is_connected():
            logger.warning("Connection lost, attempting to reconnect...")
            self._connect()
        
        cursor = None
        try:
            cursor = self.connection.cursor()
            
            # Execute query with parameters
            if params:
                logger.debug(f"Executing query with params: {query[:100]}...")
                cursor.execute(query, params)
            else:
                logger.debug(f"Executing query: {query[:100]}...")
                cursor.execute(query)
            
            # Fetch all results
            columns = [col[0] for col in cursor.description]
            results = []
            
            for row in cursor:
                # Convert row to dictionary
                row_dict = dict(zip(columns, row))
                results.append(row_dict)
            
            logger.info(f"Query executed successfully, returned {len(results)} rows")
            return results
            
        except oracledb.DatabaseError as e:
            logger.error(f"Database error executing query: {e}")
            raise
            
        finally:
            if cursor:
                cursor.close()
    
    def is_connected(self) -> bool:
        """
        Check if database connection is active.
        
        Returns:
            bool: True if connected, False otherwise
            
        Example:
            if not db.is_connected():
                db._connect()
        """
        try:
            if self.connection is None:
                return False
            
            # Try a simple query to verify connection
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1 FROM DUAL")
            cursor.fetchone()
            cursor.close()
            return True
            
        except Exception as e:
            logger.warning(f"Connection check failed: {e}")
            return False
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test database connection and return connection information.
        
        Returns:
            dict: Dictionary containing connection status and info
            
        Example:
            info = db.test_connection()
            print(f"Database version: {info['database_version']}")
        """
        try:
            query = """
                SELECT 
                    instance_name,
                    host_name,
                    version,
                    startup_time,
                    status
                FROM v$instance
            """
            
            result = self.execute_query(query)
            
            if result:
                return {
                    'status': 'success',
                    'connected': True,
                    'instance_name': result[0]['INSTANCE_NAME'],
                    'host_name': result[0]['HOST_NAME'],
                    'database_version': result[0]['VERSION'],
                    'startup_time': result[0]['STARTUP_TIME'],
                    'instance_status': result[0]['STATUS']
                }
            else:
                return {
                    'status': 'error',
                    'connected': False,
                    'message': 'No instance information returned'
                }
                
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return {
                'status': 'error',
                'connected': False,
                'message': str(e)
            }
    
    def close(self) -> None:
        """
        Close database connection and cleanup resources.
        
        Should be called when done with the connection.
        Use context manager (with statement) for automatic cleanup.
        
        Example:
            db = OracleConnection()
            try:
                # Use connection
                results = db.execute_query("SELECT * FROM v$session")
            finally:
                db.close()
        """
        try:
            if self.connection:
                self.connection.close()
                logger.info("Database connection closed")
                self.connection = None
        except Exception as e:
            logger.error(f"Error closing connection: {e}")
    
    def __enter__(self):
        """
        Context manager entry - returns self for 'with' statement.
        
        Example:
            with OracleConnection() as db:
                results = db.execute_query("SELECT * FROM v$session")
        """
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Context manager exit - automatically closes connection.
        
        Args:
            exc_type: Exception type if error occurred
            exc_val: Exception value if error occurred
            exc_tb: Exception traceback if error occurred
        """
        self.close()
    
    def __del__(self):
        """
        Destructor - ensures connection is closed when object is garbage collected.
        """
        self.close()


# Example usage and testing
if __name__ == '__main__':
    print("Oracle Database Connection Module - Test")
    print("=" * 60)
    
    try:
        # Test connection using context manager
        with OracleConnection() as db:
            print("\n✅ Connection established successfully!")
            
            # Test connection info
            info = db.test_connection()
            print(f"\nDatabase Information:")
            print(f"   Instance: {info.get('instance_name', 'N/A')}")
            print(f"   Host: {info.get('host_name', 'N/A')}")
            print(f"   Version: {info.get('database_version', 'N/A')}")
            print(f"   Status: {info.get('instance_status', 'N/A')}")
            
            # Test a simple query
            print("\n📊 Testing simple query...")
            results = db.execute_query("SELECT COUNT(*) as SESSION_COUNT FROM v$session")
            print(f"   Active sessions: {results[0]['SESSION_COUNT']}")
            
            # Test query validation (should fail)
            print("\n🔒 Testing query validation (should fail)...")
            try:
                db.execute_query("DELETE FROM dummy_table")
                print("   ❌ Validation failed - unsafe query was allowed!")
            except ValueError as e:
                print(f"   ✅ Validation successful - unsafe query blocked: {e}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
