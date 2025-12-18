"""
MySQL Database Connector
"""

import mysql.connector
from typing import Dict, List, Any, Optional
from contextlib import contextmanager


class MySQLConnector:
    """MySQL database connector with DBA operations"""
    
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        """
        Initialize MySQL connector
        
        Args:
            host: Database host
            port: Database port
            database: Database name
            user: Database user
            password: Database password
        """
        self.connection_params = {
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password
        }
        
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = mysql.connector.connect(**self.connection_params)
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        """
        Execute a query and return results
        
        Args:
            query: SQL query to execute
            params: Query parameters
            
        Returns:
            List of result dictionaries
        """
        with self.get_connection() as conn:
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute(query, params)
                
                # For SELECT queries, fetch results
                if cursor.description:
                    return cursor.fetchall()
                else:
                    # For non-SELECT queries, return affected rows
                    return [{"affected_rows": cursor.rowcount}]
    
    def show_active_connections(self) -> List[Dict[str, Any]]:
        """Show all active database connections"""
        query = """
        SELECT 
            ID,
            USER,
            HOST,
            DB,
            COMMAND,
            TIME,
            STATE,
            LEFT(INFO, 100) as INFO_PREVIEW
        FROM INFORMATION_SCHEMA.PROCESSLIST
        WHERE ID != CONNECTION_ID()
        ORDER BY TIME DESC;
        """
        return self.execute_query(query)
    
    def show_locks(self) -> List[Dict[str, Any]]:
        """Show current locks in the database"""
        query = """
        SELECT 
            r.trx_id waiting_trx_id,
            r.trx_mysql_thread_id waiting_thread,
            r.trx_query waiting_query,
            b.trx_id blocking_trx_id,
            b.trx_mysql_thread_id blocking_thread,
            b.trx_query blocking_query
        FROM information_schema.innodb_lock_waits w
        INNER JOIN information_schema.innodb_trx b ON b.trx_id = w.blocking_trx_id
        INNER JOIN information_schema.innodb_trx r ON r.trx_id = w.requesting_trx_id;
        """
        return self.execute_query(query)
    
    def show_blocking_queries(self) -> List[Dict[str, Any]]:
        """Show queries that are blocking other queries"""
        # For MySQL 8.0+
        query = """
        SELECT 
            waiting.processlist_id AS waiting_pid,
            waiting.processlist_user AS waiting_user,
            blocking.processlist_id AS blocking_pid,
            blocking.processlist_user AS blocking_user,
            waiting.sql_text AS waiting_query,
            blocking.sql_text AS blocking_query
        FROM performance_schema.metadata_locks waiting
        JOIN performance_schema.metadata_locks blocking
            ON waiting.object_schema = blocking.object_schema
            AND waiting.object_name = blocking.object_name
        WHERE waiting.lock_status = 'PENDING'
        AND blocking.lock_status = 'GRANTED';
        """
        return self.execute_query(query)
    
    def kill_session(self, process_id: int) -> bool:
        """
        Kill a database session
        
        Args:
            process_id: Process ID to kill
            
        Returns:
            True if successful
        """
        query = f"KILL {process_id};"
        try:
            self.execute_query(query)
            return True
        except Exception:
            return False
    
    def kill_idle_sessions(self, idle_seconds: int = 1800) -> List[int]:
        """
        Kill idle sessions older than specified seconds
        
        Args:
            idle_seconds: Number of seconds of idle time
            
        Returns:
            List of terminated process IDs
        """
        # First, get idle sessions
        query = """
        SELECT ID 
        FROM INFORMATION_SCHEMA.PROCESSLIST
        WHERE COMMAND = 'Sleep'
        AND TIME > %s
        AND ID != CONNECTION_ID();
        """
        
        idle_sessions = self.execute_query(query, (idle_seconds,))
        terminated = []
        
        for session in idle_sessions:
            process_id = session['ID']
            try:
                if self.kill_session(process_id):
                    terminated.append(process_id)
            except Exception as e:
                print(f"Failed to kill process {process_id}: {e}")
                
        return terminated
    
    def copy_table_data(self, source_table: str, dest_table: str, 
                       where_clause: str = "", limit: Optional[int] = None) -> int:
        """
        Copy data from one table to another
        
        Args:
            source_table: Source table name
            dest_table: Destination table name
            where_clause: Optional WHERE clause
            limit: Optional LIMIT clause
            
        Returns:
            Number of rows copied
        """
        query = f"INSERT INTO {dest_table} SELECT * FROM {source_table}"
        
        if where_clause:
            query += f" WHERE {where_clause}"
            
        if limit:
            query += f" LIMIT {limit}"
            
        query += ";"
        
        result = self.execute_query(query)
        return result[0].get("affected_rows", 0)
    
    def analyze_table(self, table_name: str) -> None:
        """Run ANALYZE on a table"""
        query = f"ANALYZE TABLE {table_name};"
        self.execute_query(query)
    
    def optimize_table(self, table_name: str) -> None:
        """Optimize a table"""
        query = f"OPTIMIZE TABLE {table_name};"
        self.execute_query(query)
    
    def check_replication_status(self) -> List[Dict[str, Any]]:
        """Check replication status"""
        query = "SHOW SLAVE STATUS;"
        return self.execute_query(query)
    
    def get_table_sizes(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """
        Get largest tables by size
        
        Args:
            top_n: Number of tables to return
            
        Returns:
            List of tables with their sizes
        """
        query = """
        SELECT 
            table_schema,
            table_name,
            ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb,
            table_rows
        FROM information_schema.tables
        WHERE table_schema NOT IN ('mysql', 'information_schema', 'performance_schema', 'sys')
        ORDER BY (data_length + index_length) DESC
        LIMIT %s;
        """
        return self.execute_query(query, (top_n,))
