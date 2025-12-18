"""
DBA Command Executor Agent
Translates natural language commands into safe database operations
"""

import os
import json
from typing import Dict, List, Optional, Any
from openai import OpenAI


class DBAAgent:
    """Main agent for translating natural language to database commands"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the DBA Agent
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
        """
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.supported_operations = [
            "kill_sessions",
            "show_locks",
            "show_blocking",
            "copy_data",
            "analyze_performance",
            "show_connections",
            "check_replication",
            "vacuum_analyze"
        ]
        
    def parse_command(self, natural_language: str, db_type: str = "postgresql") -> Dict[str, Any]:
        """
        Parse natural language command into structured operation
        
        Args:
            natural_language: User's command in natural language
            db_type: Database type (postgresql, mysql, oracle, etc.)
            
        Returns:
            Structured command with operation type, parameters, and SQL
        """
        
        system_prompt = f"""You are a DBA command parser for {db_type} databases.
Convert natural language commands into structured JSON with the following format:
{{
    "operation": "operation_name",
    "description": "what this command does",
    "parameters": {{"key": "value"}},
    "sql": "the actual SQL command",
    "risk_level": "low|medium|high",
    "affects_data": true|false,
    "confirmation_required": true|false
}}

Supported operations:
- kill_sessions: Terminate database sessions/connections
- show_locks: Display current locks
- show_blocking: Show blocking queries
- copy_data: Copy data between tables/databases
- analyze_performance: Analyze query performance
- show_connections: Display active connections
- check_replication: Check replication status
- vacuum_analyze: Vacuum and analyze tables (PostgreSQL)

Database type: {db_type}

Safety rules:
1. Always set risk_level appropriately (high for destructive operations)
2. Set confirmation_required=true for operations that modify data or kill sessions
3. Include WHERE clauses to prevent accidental mass operations
4. For kill operations, prefer targeting specific sessions
5. For copy operations, include row limits for testing

Return ONLY valid JSON, no additional text."""

        user_prompt = f"Command: {natural_language}"
        
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            result["db_type"] = db_type
            return result
        except json.JSONDecodeError as e:
            return {
                "error": f"Failed to parse response: {e}",
                "raw_response": response.choices[0].message.content
            }
    
    def explain_command(self, command_dict: Dict[str, Any]) -> str:
        """
        Generate a human-readable explanation of what the command will do
        
        Args:
            command_dict: Structured command dictionary
            
        Returns:
            Human-readable explanation
        """
        operation = command_dict.get("operation", "unknown")
        description = command_dict.get("description", "")
        risk_level = command_dict.get("risk_level", "unknown")
        affects_data = command_dict.get("affects_data", False)
        
        explanation = f"""
🔍 Operation: {operation.replace('_', ' ').title()}
📝 Description: {description}
⚠️  Risk Level: {risk_level.upper()}
💾 Affects Data: {'Yes' if affects_data else 'No'}

SQL Command:
{command_dict.get('sql', 'N/A')}
"""
        
        if command_dict.get("parameters"):
            explanation += f"\nParameters:\n"
            for key, value in command_dict["parameters"].items():
                explanation += f"  - {key}: {value}\n"
                
        return explanation
    
    def generate_safe_alternative(self, command_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a safer version of a high-risk command
        
        Args:
            command_dict: Original command dictionary
            
        Returns:
            Modified command with safety constraints
        """
        operation = command_dict.get("operation")
        sql = command_dict.get("sql", "")
        
        if operation == "kill_sessions":
            # Add dry-run mode
            safe_sql = sql.replace("pg_terminate_backend", "pg_stat_activity WHERE pid").replace("KILL", "SELECT * FROM INFORMATION_SCHEMA.PROCESSLIST WHERE ID")
            return {
                **command_dict,
                "sql": safe_sql,
                "description": f"DRY RUN: {command_dict.get('description')}",
                "risk_level": "low"
            }
            
        elif operation == "copy_data":
            # Add LIMIT clause if not present
            if "LIMIT" not in sql.upper():
                sql = sql.rstrip(";") + " LIMIT 100;"
            return {
                **command_dict,
                "sql": sql,
                "description": f"LIMITED: {command_dict.get('description')}"
            }
            
        return command_dict
    
    def validate_command(self, command_dict: Dict[str, Any]) -> tuple[bool, str]:
        """
        Validate command for safety
        
        Args:
            command_dict: Command to validate
            
        Returns:
            Tuple of (is_valid, reason)
        """
        if "error" in command_dict:
            return False, command_dict["error"]
            
        # Check for destructive operations without WHERE clause
        sql = command_dict.get("sql", "").upper()
        
        dangerous_without_where = ["DELETE", "UPDATE", "TRUNCATE"]
        for keyword in dangerous_without_where:
            if keyword in sql and "WHERE" not in sql and keyword == sql.split()[0]:
                return False, f"{keyword} without WHERE clause is too dangerous"
        
        # Check for DROP operations
        if "DROP DATABASE" in sql or "DROP SCHEMA" in sql:
            return False, "DROP DATABASE/SCHEMA operations require manual execution"
            
        return True, "Command validated successfully"
