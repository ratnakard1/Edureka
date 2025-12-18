"""
Safety validators for DBA commands
"""

import re
from typing import Dict, List, Tuple, Any


class SafetyValidator:
    """Validates DBA commands for safety"""
    
    # Dangerous operations that require special approval
    DANGEROUS_OPERATIONS = [
        "DROP DATABASE",
        "DROP SCHEMA",
        "TRUNCATE",
        "DELETE FROM",
        "DROP TABLE",
        "ALTER TABLE",
    ]
    
    # Operations that should always have WHERE clauses
    REQUIRES_WHERE = ["DELETE", "UPDATE"]
    
    def __init__(self):
        self.blocked_patterns = [
            r"DROP\s+DATABASE",
            r"DROP\s+SCHEMA",
            r"TRUNCATE\s+TABLE\s+\*",
            r"DELETE\s+FROM\s+\w+\s*;",  # DELETE without WHERE
            r"UPDATE\s+\w+\s+SET.*?;",  # UPDATE without WHERE
        ]
    
    def validate_sql(self, sql: str) -> Tuple[bool, str, str]:
        """
        Validate SQL command for safety
        
        Args:
            sql: SQL command to validate
            
        Returns:
            Tuple of (is_safe, risk_level, message)
        """
        sql_upper = sql.upper().strip()
        
        # Check for blocked patterns
        for pattern in self.blocked_patterns:
            if re.search(pattern, sql_upper):
                return False, "critical", f"Blocked pattern detected: {pattern}"
        
        # Check for dangerous operations
        for dangerous_op in self.DANGEROUS_OPERATIONS:
            if dangerous_op in sql_upper:
                if dangerous_op in ["DROP DATABASE", "DROP SCHEMA"]:
                    return False, "critical", f"{dangerous_op} is not allowed through the agent"
                elif dangerous_op in ["TRUNCATE", "DROP TABLE"]:
                    return True, "high", f"{dangerous_op} detected - requires confirmation"
        
        # Check for operations that need WHERE clause
        for operation in self.REQUIRES_WHERE:
            # Look for operation without WHERE
            pattern = rf"{operation}\s+.*?\s+(?!.*WHERE)"
            if re.search(pattern, sql_upper) and "WHERE" not in sql_upper:
                return False, "high", f"{operation} without WHERE clause is dangerous"
        
        # Check for SELECT * without LIMIT
        if re.search(r"SELECT\s+\*\s+FROM", sql_upper) and "LIMIT" not in sql_upper:
            return True, "medium", "SELECT * without LIMIT may return large datasets"
        
        # If we got here, it's relatively safe
        if any(keyword in sql_upper for keyword in ["INSERT", "UPDATE", "DELETE"]):
            return True, "medium", "Data modification command"
        
        return True, "low", "Query appears safe"
    
    def suggest_safer_alternative(self, sql: str, risk_level: str) -> str:
        """
        Suggest a safer alternative for risky commands
        
        Args:
            sql: Original SQL
            risk_level: Risk level of the command
            
        Returns:
            Suggested safer SQL
        """
        sql_upper = sql.upper()
        
        # Add LIMIT to SELECT * queries
        if "SELECT" in sql_upper and "LIMIT" not in sql_upper:
            return sql.rstrip(";") + " LIMIT 100;"
        
        # Convert DELETE to SELECT to preview what would be deleted
        if "DELETE FROM" in sql_upper:
            safe_sql = sql_upper.replace("DELETE FROM", "SELECT * FROM")
            return safe_sql + " -- Preview mode: shows what would be deleted"
        
        # Convert UPDATE to SELECT to preview what would be updated
        if "UPDATE" in sql_upper and "SET" in sql_upper:
            # Extract table and WHERE clause
            match = re.search(r"UPDATE\s+(\w+)\s+SET\s+.*?(WHERE.*)?", sql_upper)
            if match:
                table = match.group(1)
                where_clause = match.group(2) or ""
                safe_sql = f"SELECT * FROM {table} {where_clause}"
                return safe_sql + " -- Preview mode: shows what would be updated"
        
        return sql
    
    def require_confirmation(self, command_dict: Dict[str, Any]) -> bool:
        """
        Determine if a command requires user confirmation
        
        Args:
            command_dict: Command dictionary
            
        Returns:
            True if confirmation is required
        """
        risk_level = command_dict.get("risk_level", "low")
        operation = command_dict.get("operation", "")
        
        # High risk always requires confirmation
        if risk_level in ["high", "critical"]:
            return True
        
        # Certain operations always require confirmation
        confirmation_operations = [
            "kill_sessions",
            "copy_data",
            "vacuum_analyze",
            "truncate_table"
        ]
        
        return operation in confirmation_operations
    
    def validate_parameters(self, operation: str, parameters: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate operation parameters
        
        Args:
            operation: Operation type
            parameters: Operation parameters
            
        Returns:
            Tuple of (is_valid, message)
        """
        if operation == "kill_sessions":
            if "pid" in parameters:
                pid = parameters["pid"]
                if not isinstance(pid, (int, list)):
                    return False, "PID must be an integer or list of integers"
                if isinstance(pid, int) and pid <= 0:
                    return False, "PID must be positive"
                    
        elif operation == "copy_data":
            required = ["source_table", "dest_table"]
            for param in required:
                if param not in parameters:
                    return False, f"Missing required parameter: {param}"
            
            # Check for limit in copy operations
            if "limit" not in parameters:
                return False, "Copy operations should include a LIMIT for safety"
                
        return True, "Parameters validated"


class AuditLogger:
    """Logs all DBA operations for audit trail"""
    
    def __init__(self, log_file: str = "dba_audit.log"):
        self.log_file = log_file
    
    def log_operation(self, user: str, operation: str, sql: str, 
                     success: bool, affected_rows: int = 0, error: str = None):
        """
        Log a DBA operation
        
        Args:
            user: User who executed the operation
            operation: Operation type
            sql: SQL command executed
            success: Whether operation succeeded
            affected_rows: Number of rows affected
            error: Error message if failed
        """
        import datetime
        
        timestamp = datetime.datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "user": user,
            "operation": operation,
            "sql": sql,
            "success": success,
            "affected_rows": affected_rows,
            "error": error
        }
        
        with open(self.log_file, "a") as f:
            import json
            f.write(json.dumps(log_entry) + "\n")
    
    def get_recent_operations(self, n: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent operations from log
        
        Args:
            n: Number of operations to return
            
        Returns:
            List of recent operations
        """
        import json
        
        try:
            with open(self.log_file, "r") as f:
                lines = f.readlines()
                recent = lines[-n:]
                return [json.loads(line) for line in recent]
        except FileNotFoundError:
            return []
