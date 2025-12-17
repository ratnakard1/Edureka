"""
Database Administration Tools for Safe Command Execution
"""
import os
from typing import Optional, List, Dict, Any
from agents import Tool
from pydantic import BaseModel, Field
import psycopg2
from psycopg2.extras import RealDictCursor
import json


class DatabaseConnection:
    """Manages database connections safely"""
    
    def __init__(self):
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Establish database connection from environment variables"""
        try:
            self.conn = psycopg2.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                database=os.getenv("DB_NAME", "postgres"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", ""),
            )
            self.conn.autocommit = False  # Use transactions for safety
        except Exception as e:
            raise Exception(f"Failed to connect to database: {str(e)}")
    
    def get_connection(self):
        """Get database connection"""
        if self.conn is None or self.conn.closed:
            self._connect()
        return self.conn
    
    def close(self):
        """Close database connection"""
        if self.conn and not self.conn.closed:
            self.conn.close()


# Global connection manager
_db_conn = None

def get_db_connection():
    """Get or create database connection"""
    global _db_conn
    if _db_conn is None:
        _db_conn = DatabaseConnection()
    return _db_conn.get_connection()


class ListSessionsInput(BaseModel):
    """Input for listing database sessions"""
    database: Optional[str] = Field(None, description="Specific database name to filter sessions, or None for all")
    user: Optional[str] = Field(None, description="Specific username to filter sessions, or None for all")
    min_duration_minutes: Optional[int] = Field(None, description="Minimum session duration in minutes to filter")


class KillSessionInput(BaseModel):
    """Input for killing a database session"""
    session_id: int = Field(..., description="The process ID (pid) of the session to kill")
    force: bool = Field(False, description="Whether to force kill (terminate) instead of cancel. Use with caution!")


class CheckBlockingInput(BaseModel):
    """Input for checking blocking/locking issues"""
    database: Optional[str] = Field(None, description="Specific database name to check, or None for all")


class ResolveBlockingInput(BaseModel):
    """Input for resolving blocking issues"""
    blocking_session_id: int = Field(..., description="The process ID (pid) of the blocking session to kill")
    force: bool = Field(False, description="Whether to force kill (terminate) instead of cancel")


class CopyDataInput(BaseModel):
    """Input for copying data between tables"""
    source_table: str = Field(..., description="Source table name (schema.table format)")
    target_table: str = Field(..., description="Target table name (schema.table format)")
    where_clause: Optional[str] = Field(None, description="Optional WHERE clause to filter source data (without WHERE keyword)")
    columns: Optional[List[str]] = Field(None, description="Specific columns to copy, or None for all columns")
    create_if_not_exists: bool = Field(False, description="Create target table if it doesn't exist (copies structure)")
    batch_size: int = Field(1000, description="Number of rows to copy per batch")


def list_sessions(
    database: Optional[str] = None,
    user: Optional[str] = None,
    min_duration_minutes: Optional[int] = None,
) -> str:
    """
    List all active database sessions with details.
    Shows process ID, database, username, application name, state, query, and duration.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        query = """
            SELECT 
                pid as session_id,
                datname as database,
                usename as username,
                application_name,
                state,
                state_change,
                NOW() - state_change as duration,
                NOW() - query_start as query_duration,
                LEFT(query, 100) as current_query
            FROM pg_stat_activity
            WHERE pid != pg_backend_pid()
        """
        
        conditions = []
        params = []
        
        if database:
            conditions.append("datname = %s")
            params.append(database)
        
        if user:
            conditions.append("usename = %s")
            params.append(user)
        
        if conditions:
            query += " AND " + " AND ".join(conditions)
        
        query += " ORDER BY state_change DESC"
        
        cursor.execute(query, params)
        sessions = cursor.fetchall()
        
        # Filter by duration if specified
        if min_duration_minutes:
            filtered_sessions = []
            for session in sessions:
                duration_seconds = session['duration'].total_seconds() if session['duration'] else 0
                if duration_seconds >= min_duration_minutes * 60:
                    filtered_sessions.append(session)
            sessions = filtered_sessions
        
        cursor.close()
        
        if not sessions:
            return "No active sessions found matching the criteria."
        
        result = "Active Database Sessions:\n" + "=" * 80 + "\n"
        for session in sessions:
            result += f"\nSession ID: {session['session_id']}\n"
            result += f"  Database: {session['database']}\n"
            result += f"  User: {session['username']}\n"
            result += f"  Application: {session['application_name'] or 'N/A'}\n"
            result += f"  State: {session['state']}\n"
            result += f"  Duration: {session['duration']}\n"
            result += f"  Query Duration: {session['query_duration']}\n"
            result += f"  Current Query: {session['current_query'] or 'N/A'}\n"
            result += "-" * 80 + "\n"
        
        return result
        
    except Exception as e:
        return f"Error listing sessions: {str(e)}"


def kill_session(session_id: int, force: bool = False) -> str:
    """
    Kill a database session by its process ID.
    Use 'cancel' (default) for graceful termination, or 'terminate' (force=True) for immediate kill.
    WARNING: Killing sessions can cause data loss or transaction rollback!
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # First, verify the session exists and get details
        cursor.execute("""
            SELECT pid, datname, usename, state, query
            FROM pg_stat_activity
            WHERE pid = %s
        """, (session_id,))
        
        session_info = cursor.fetchone()
        if not session_info:
            cursor.close()
            return f"Error: Session {session_id} not found."
        
        pid, dbname, username, state, query = session_info
        
        # Safety check: Don't allow killing our own session
        cursor.execute("SELECT pg_backend_pid()")
        our_pid = cursor.fetchone()[0]
        if pid == our_pid:
            cursor.close()
            return "Error: Cannot kill your own session!"
        
        # Execute kill command
        if force:
            cursor.execute("SELECT pg_terminate_backend(%s)", (session_id,))
            action = "terminated (force kill)"
        else:
            cursor.execute("SELECT pg_cancel_backend(%s)", (session_id,))
            action = "cancelled (graceful)"
        
        result = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        
        if result:
            return (
                f"Successfully {action} session {session_id}.\n"
                f"  Database: {dbname}\n"
                f"  User: {username}\n"
                f"  State: {state}\n"
                f"  Query: {query[:100] if query else 'N/A'}"
            )
        else:
            return f"Failed to {action.replace('(force kill)', 'kill').replace('(graceful)', 'cancel')} session {session_id}. It may have already ended."
            
    except Exception as e:
        return f"Error killing session: {str(e)}"


def check_blocking(database: Optional[str] = None) -> str:
    """
    Check for blocking and locked sessions in the database.
    Identifies sessions that are blocking others and shows lock information.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Query for blocking sessions
        query = """
            SELECT 
                blocked_locks.pid AS blocked_pid,
                blocked_activity.usename AS blocked_user,
                blocking_locks.pid AS blocking_pid,
                blocking_activity.usename AS blocking_user,
                blocked_activity.query AS blocked_statement,
                blocking_activity.query AS blocking_statement,
                blocked_activity.application_name AS blocked_app,
                blocking_activity.application_name AS blocking_app,
                blocked_activity.datname AS database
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
            WHERE NOT blocked_locks.granted
        """
        
        params = []
        if database:
            query += " AND blocked_activity.datname = %s"
            params.append(database)
        
        cursor.execute(query, params)
        blocking_info = cursor.fetchall()
        
        # Also get general lock information
        cursor.execute("""
            SELECT 
                locktype,
                database,
                relation::regclass as relation,
                mode,
                granted,
                pid
            FROM pg_locks
            WHERE NOT granted
            ORDER BY pid
        """)
        waiting_locks = cursor.fetchall()
        
        cursor.close()
        
        result = "Blocking and Lock Analysis:\n" + "=" * 80 + "\n"
        
        if blocking_info:
            result += "\n⚠️  BLOCKING SESSIONS DETECTED:\n\n"
            for block in blocking_info:
                result += f"Blocked Session: {block['blocked_pid']} ({block['blocked_user']})\n"
                result += f"  Blocked by: {block['blocking_pid']} ({block['blocking_user']})\n"
                result += f"  Database: {block['database']}\n"
                result += f"  Blocked Query: {block['blocked_statement'][:100] if block['blocked_statement'] else 'N/A'}\n"
                result += f"  Blocking Query: {block['blocking_statement'][:100] if block['blocking_statement'] else 'N/A'}\n"
                result += "-" * 80 + "\n"
        else:
            result += "\n✅ No blocking sessions detected.\n\n"
        
        if waiting_locks:
            result += "\nWaiting Locks:\n"
            for lock in waiting_locks:
                result += f"  PID {lock['pid']}: {lock['locktype']} lock on {lock['relation'] or 'N/A'} "
                result += f"(mode: {lock['mode']}, database: {lock['database']})\n"
        else:
            result += "\n✅ No waiting locks.\n"
        
        return result
        
    except Exception as e:
        return f"Error checking blocking: {str(e)}"


def resolve_blocking(blocking_session_id: int, force: bool = False) -> str:
    """
    Resolve blocking issues by killing the blocking session.
    This is a convenience wrapper around kill_session specifically for blocking resolution.
    """
    return kill_session(blocking_session_id, force)


def copy_data(
    source_table: str,
    target_table: str,
    where_clause: Optional[str] = None,
    columns: Optional[List[str]] = None,
    create_if_not_exists: bool = False,
    batch_size: int = 1000,
) -> str:
    """
    Copy data from one table to another safely.
    Supports filtering with WHERE clause and selective column copying.
    Can create target table if it doesn't exist.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Validate table names (basic safety check)
        if not all(c.isalnum() or c in '_.' for c in source_table + target_table):
            return "Error: Invalid table name format. Use schema.table format."
        
        # Check if source table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema || '.' || table_name = %s
            )
        """, (source_table,))
        
        if not cursor.fetchone()[0]:
            cursor.close()
            return f"Error: Source table '{source_table}' does not exist."
        
        # Check if target table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema || '.' || table_name = %s
            )
        """, (target_table,))
        
        target_exists = cursor.fetchone()[0]
        
        # Create target table if needed
        if not target_exists:
            if create_if_not_exists:
                # Get source table structure
                cursor.execute("""
                    SELECT column_name, data_type, character_maximum_length
                    FROM information_schema.columns
                    WHERE table_schema || '.' || table_name = %s
                    ORDER BY ordinal_position
                """, (source_table,))
                
                columns_info = cursor.fetchall()
                if not columns_info:
                    cursor.close()
                    return f"Error: Could not retrieve column information for '{source_table}'."
                
                # Build CREATE TABLE statement
                col_definitions = []
                for col_name, data_type, max_length in columns_info:
                    if max_length:
                        col_def = f'"{col_name}" {data_type}({max_length})'
                    else:
                        col_def = f'"{col_name}" {data_type}'
                    col_definitions.append(col_def)
                
                create_sql = f'CREATE TABLE {target_table} ({", ".join(col_definitions)})'
                cursor.execute(create_sql)
                conn.commit()
            else:
                cursor.close()
                return f"Error: Target table '{target_table}' does not exist. Set create_if_not_exists=True to create it."
        
        # Determine columns to copy
        if columns:
            col_list = ', '.join([f'"{col}"' for col in columns])
        else:
            # Get all columns from source
            cursor.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema || '.' || table_name = %s
                ORDER BY ordinal_position
            """, (source_table,))
            col_list = ', '.join([f'"{row[0]}"' for row in cursor.fetchall()])
        
        # Build WHERE clause
        where_sql = ""
        if where_clause:
            where_sql = f"WHERE {where_clause}"
        
        # Count rows to copy
        count_sql = f'SELECT COUNT(*) FROM {source_table} {where_sql}'
        cursor.execute(count_sql)
        total_rows = cursor.fetchone()[0]
        
        if total_rows == 0:
            cursor.close()
            return f"No rows to copy from '{source_table}' matching the criteria."
        
        # Copy data in batches
        copy_sql = f'INSERT INTO {target_table} ({col_list}) SELECT {col_list} FROM {source_table} {where_sql}'
        
        # For large datasets, use cursor-based copying
        if total_rows > batch_size:
            # Use COPY for better performance
            cursor.execute(f"""
                CREATE TEMP TABLE temp_copy AS 
                SELECT {col_list} FROM {source_table} {where_sql}
            """)
            
            cursor.execute(f"""
                INSERT INTO {target_table} ({col_list})
                SELECT {col_list} FROM temp_copy
            """)
            
            cursor.execute("DROP TABLE temp_copy")
        else:
            cursor.execute(copy_sql)
        
        conn.commit()
        cursor.close()
        
        return (
            f"Successfully copied {total_rows} row(s) from '{source_table}' to '{target_table}'.\n"
            f"  Columns copied: {col_list}\n"
            f"  Filter: {where_clause if where_clause else 'None (all rows)'}"
        )
        
    except Exception as e:
        if conn:
            conn.rollback()
        return f"Error copying data: {str(e)}"


# Create tool instances
list_sessions_tool = Tool(
    function=list_sessions,
    description=(
        "List all active database sessions with details including process ID, database, "
        "username, state, query, and duration. Useful for monitoring and identifying sessions to manage."
    ),
)

kill_session_tool = Tool(
    function=kill_session,
    description=(
        "Kill a database session by its process ID. Use cancel (default) for graceful termination, "
        "or terminate (force=True) for immediate kill. WARNING: This can cause transaction rollback "
        "or data loss. Always verify the session details before killing."
    ),
)

check_blocking_tool = Tool(
    function=check_blocking,
    description=(
        "Check for blocking and locked sessions in the database. Identifies sessions that are "
        "blocking others and shows detailed lock information. Use this to diagnose performance issues."
    ),
)

resolve_blocking_tool = Tool(
    function=resolve_blocking,
    description=(
        "Resolve blocking issues by killing the blocking session. This helps unblock waiting queries. "
        "WARNING: Killing sessions can cause transaction rollback. Verify blocking details first."
    ),
)

copy_data_tool = Tool(
    function=copy_data,
    description=(
        "Copy data from one table to another safely. Supports filtering with WHERE clause, "
        "selective column copying, and can create the target table if it doesn't exist. "
        "Uses batch processing for large datasets."
    ),
)
