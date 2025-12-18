"""
PostgreSQL Database Connector
"""

import psycopg2
from psycopg2 import sql
from typing import Dict, List, Any, Optional
from contextlib import contextmanager


class PostgreSQLConnector:
    """PostgreSQL database connector with DBA operations"""
    
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        """
        Initialize PostgreSQL connector
        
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
        conn = psycopg2.connect(**self.connection_params)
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
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                
                # For SELECT queries, fetch results
                if cursor.description:
                    columns = [desc[0] for desc in cursor.description]
                    results = []
                    for row in cursor.fetchall():
                        results.append(dict(zip(columns, row)))
                    return results
                else:
                    # For non-SELECT queries, return affected rows
                    return [{"affected_rows": cursor.rowcount}]
    
    def show_active_connections(self) -> List[Dict[str, Any]]:
        """Show all active database connections"""
        query = """
        SELECT 
            pid,
            usename,
            application_name,
            client_addr,
            backend_start,
            state,
            state_change,
            query_start,
            wait_event_type,
            wait_event,
            LEFT(query, 100) as query_preview
        FROM pg_stat_activity
        WHERE pid != pg_backend_pid()
        ORDER BY backend_start DESC;
        """
        return self.execute_query(query)
    
    def show_blocking_queries(self) -> List[Dict[str, Any]]:
        """Show queries that are blocking other queries"""
        query = """
        SELECT 
            blocked_locks.pid AS blocked_pid,
            blocked_activity.usename AS blocked_user,
            blocking_locks.pid AS blocking_pid,
            blocking_activity.usename AS blocking_user,
            blocked_activity.query AS blocked_statement,
            blocking_activity.query AS blocking_statement,
            blocking_activity.state AS blocking_state
        FROM pg_catalog.pg_locks blocked_locks
        JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
        JOIN pg_catalog.pg_locks blocking_locks 
            ON blocking_locks.locktype = blocked_locks.locktype
            AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
            AND blocking_locks.relation IS NOT DISTINCT FROM blocked_locks.relation
            AND blocking_locks.page IS NOT DISTINCT FROM blocked_locks.page
            AND blocking_locks.tuple IS NOT DISTINCT FROM blocked_locks.tuple
            AND blocking_locks.virtualxid IS NOT DISTINCT FROM blocked_locks.virtualxid
            AND blocking_locks.transactionid IS NOT DISTINCT FROM blocked_locks.transactionid
            AND blocking_locks.classid IS NOT DISTINCT FROM blocked_locks.classid
            AND blocking_locks.objid IS NOT DISTINCT FROM blocked_locks.objid
            AND blocking_locks.objsubid IS NOT DISTINCT FROM blocked_locks.objsubid
            AND blocking_locks.pid != blocked_locks.pid
        JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
        WHERE NOT blocked_locks.granted;
        """
        return self.execute_query(query)
    
    def show_locks(self) -> List[Dict[str, Any]]:
        """Show current locks in the database"""
        query = """
        SELECT 
            l.locktype,
            l.database,
            l.relation::regclass AS relation,
            l.page,
            l.tuple,
            l.virtualxid,
            l.transactionid,
            l.pid,
            l.mode,
            l.granted,
            a.usename,
            a.query_start,
            a.state,
            LEFT(a.query, 100) as query_preview
        FROM pg_locks l
        LEFT JOIN pg_stat_activity a ON l.pid = a.pid
        ORDER BY l.pid, l.locktype;
        """
        return self.execute_query(query)
    
    def kill_session(self, pid: int, terminate: bool = True) -> bool:
        """
        Kill a database session
        
        Args:
            pid: Process ID to kill
            terminate: If True, use pg_terminate_backend, else pg_cancel_backend
            
        Returns:
            True if successful
        """
        function = "pg_terminate_backend" if terminate else "pg_cancel_backend"
        query = f"SELECT {function}({pid});"
        result = self.execute_query(query)
        return result[0].get(function, False)
    
    def kill_idle_sessions(self, idle_minutes: int = 30) -> List[int]:
        """
        Kill idle sessions older than specified minutes
        
        Args:
            idle_minutes: Number of minutes of idle time
            
        Returns:
            List of terminated PIDs
        """
        # First, get idle sessions
        query = """
        SELECT pid 
        FROM pg_stat_activity
        WHERE state = 'idle'
        AND state_change < NOW() - INTERVAL '%s minutes'
        AND pid != pg_backend_pid();
        """
        
        idle_sessions = self.execute_query(query, (idle_minutes,))
        terminated = []
        
        for session in idle_sessions:
            pid = session['pid']
            try:
                if self.kill_session(pid):
                    terminated.append(pid)
            except Exception as e:
                print(f"Failed to terminate PID {pid}: {e}")
                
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
        query = f"ANALYZE {table_name};"
        self.execute_query(query)
    
    def vacuum_analyze(self, table_name: Optional[str] = None) -> None:
        """
        Run VACUUM ANALYZE
        
        Args:
            table_name: Optional table name, if None runs on entire database
        """
        if table_name:
            query = f"VACUUM ANALYZE {table_name};"
        else:
            query = "VACUUM ANALYZE;"
            
        self.execute_query(query)
    
    def check_replication_status(self) -> List[Dict[str, Any]]:
        """Check replication status"""
        query = """
        SELECT 
            client_addr,
            state,
            sent_lsn,
            write_lsn,
            flush_lsn,
            replay_lsn,
            sync_state,
            pg_wal_lsn_diff(sent_lsn, replay_lsn) AS replication_lag_bytes
        FROM pg_stat_replication;
        """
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
            schemaname,
            tablename,
            pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size,
            pg_total_relation_size(schemaname||'.'||tablename) AS size_bytes
        FROM pg_tables
        WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
        ORDER BY size_bytes DESC
        LIMIT %s;
        """
        return self.execute_query(query, (top_n,))
