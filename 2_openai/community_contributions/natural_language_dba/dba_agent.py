import os
import sqlite3
import json
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Initialize OpenAI Client
# Assumes OPENAI_API_KEY is set in environment
client = OpenAI()

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class DBAAction(BaseModel):
    sql_command: str = Field(..., description="The SQL command or system command to execute.")
    description: str = Field(..., description="A natural language description of what the command does.")
    risk_level: RiskLevel = Field(..., description="The risk level of the operation.")
    requires_confirmation: bool = Field(..., description="Whether this command requires explicit user confirmation.")
    affected_tables: List[str] = Field(default_factory=list, description="List of tables affected by this command.")
    is_safe: bool = Field(..., description="Whether the command is generally considered safe to run automatically.")

class DBAAgent:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.connection = sqlite3.connect(self.db_path)
        self.cursor = self.connection.cursor()
        self._setup_mock_db()

    def _setup_mock_db(self):
        """Sets up a mock database for demonstration."""
        try:
            self.cursor.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, user TEXT, status TEXT, last_query TEXT)")
            self.cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, role TEXT)")
            self.cursor.execute("INSERT INTO sessions (user, status, last_query) VALUES ('alice', 'active', 'SELECT * FROM users')")
            self.cursor.execute("INSERT INTO sessions (user, status, last_query) VALUES ('bob', 'idle', 'UPDATE users SET role = admin')")
            self.cursor.execute("INSERT INTO sessions (user, status, last_query) VALUES ('charlie', 'blocked', 'DELETE FROM users')") 
            self.connection.commit()
        except Exception as e:
            print(f"Error setting up mock DB: {e}")

    def analyze_request(self, user_query: str) -> DBAAction:
        """
        Analyzes the user's natural language request and generates a DBAAction.
        """
        
        system_prompt = """
        You are an expert Database Administrator (DBA) agent. 
        Your goal is to translate natural language requests into SQL commands (SQLite compatible for this demo, or generic SQL if specified).
        
        You must assess the risk of the command.
        - READ operations (SELECT) are generally LOW risk.
        - COPY/BACKUP operations are LOW/MEDIUM risk.
        - SESSION KILL operations are MEDIUM/HIGH risk.
        - DROP/TRUNCATE/DELETE operations are HIGH/CRITICAL risk.
        - LOCKING operations are MEDIUM/HIGH risk.

        If the user asks to "kill sessions", generate a command that would delete from the 'sessions' table (simulating a kill) or explain how to do it in a real DB (e.g., Postgres `pg_terminate_backend`). 
        For this demo, assume we are managing a SQLite database with a 'sessions' table.
        
        "Kill sessions" -> DELETE FROM sessions WHERE ...
        "Locking / blocking" -> Check for blocking sessions (SELECT * FROM sessions WHERE status='blocked').
        "Copy data" -> CREATE TABLE X AS SELECT * FROM Y, or similar.

        Always prioritize safety. If a command is destructive, mark requires_confirmation as True.
        """

        completion = client.beta.chat.completions.parse(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_query},
            ],
            response_format=DBAAction,
        )

        return completion.choices[0].message.parsed

    def execute_action(self, action: DBAAction):
        """
        Executes the action safely.
        """
        print(f"\n--- Proposed Action ---")
        print(f"Description: {action.description}")
        print(f"SQL Command: {action.sql_command}")
        print(f"Risk Level: {action.risk_level.value.upper()}")
        print(f"Affected Tables: {', '.join(action.affected_tables)}")
        
        if action.requires_confirmation:
            print(f"\n[WARNING] This action is considered {action.risk_level.value.upper()} risk.")
            user_input = input("Do you want to proceed? (yes/no): ").strip().lower()
            if user_input != "yes":
                print("Action cancelled by user.")
                return

        try:
            print(f"Executing: {action.sql_command}")
            # In a real scenario, we might want to sanitize or parameterize, 
            # but for a DBA tool generating admin commands, raw SQL is often expected.
            # We execute it against our SQLite mock DB.
            self.cursor.execute(action.sql_command)
            self.connection.commit()
            
            # If it's a SELECT, print results
            if action.sql_command.strip().upper().startswith("SELECT") or "RETURNING" in action.sql_command.upper():
                results = self.cursor.fetchall()
                print("\nQuery Results:")
                if not results:
                    print("(No rows returned)")
                for row in results:
                    print(row)
            else:
                print(f"Command executed successfully. Rows affected: {self.cursor.rowcount}")

        except Exception as e:
            print(f"Error executing command: {e}")

    def run(self):
        print("DBA Agent Initialized. (Mocking SQLite Environment)")
        print("Try: 'Kill idle sessions', 'Check blocking', 'Copy users table to users_backup'")
        
        while True:
            try:
                user_input = input("\nDBA> ")
                if user_input.lower() in ['exit', 'quit']:
                    break
                
                action = self.analyze_request(user_input)
                self.execute_action(action)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"An error occurred: {e}")

if __name__ == "__main__":
    agent = DBAAgent()
    agent.run()
