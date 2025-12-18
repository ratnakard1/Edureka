#!/usr/bin/env python3
"""
Interactive CLI for DBA Command Executor
"""

import sys
import os
import json
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import DBAAgent
from validators.safety import SafetyValidator, AuditLogger
from connectors.postgresql import PostgreSQLConnector
from connectors.mysql import MySQLConnector


class DBACommandCLI:
    """Interactive CLI for DBA commands"""
    
    def __init__(self):
        self.console = Console()
        self.agent = None
        self.validator = SafetyValidator()
        self.logger = AuditLogger()
        self.connector = None
        self.db_type = None
        self.dry_run = True
        
    def setup(self):
        """Setup the CLI with database connection"""
        self.console.print("[bold cyan]🔧 DBA Command Executor - Natural Language Interface[/bold cyan]\n")
        
        # Initialize agent
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.console.print("[red]Error: OPENAI_API_KEY environment variable not set[/red]")
            sys.exit(1)
            
        self.agent = DBAAgent(api_key)
        
        # Select database type
        self.console.print("[yellow]Select database type:[/yellow]")
        self.console.print("1. PostgreSQL")
        self.console.print("2. MySQL")
        self.console.print("3. Demo mode (no real database)")
        
        choice = Prompt.ask("Enter choice", choices=["1", "2", "3"], default="3")
        
        if choice == "3":
            self.console.print("[green]Running in demo mode - commands will be parsed but not executed[/green]\n")
            self.db_type = "postgresql"  # Default for parsing
            return
        
        self.db_type = "postgresql" if choice == "1" else "mysql"
        
        # Get connection details
        self.console.print(f"\n[yellow]Enter {self.db_type.upper()} connection details:[/yellow]")
        host = Prompt.ask("Host", default="localhost")
        port = Prompt.ask("Port", default="5432" if self.db_type == "postgresql" else "3306")
        database = Prompt.ask("Database")
        user = Prompt.ask("User")
        password = Prompt.ask("Password", password=True)
        
        # Create connector
        try:
            if self.db_type == "postgresql":
                self.connector = PostgreSQLConnector(
                    host=host,
                    port=int(port),
                    database=database,
                    user=user,
                    password=password
                )
            else:
                self.connector = MySQLConnector(
                    host=host,
                    port=int(port),
                    database=database,
                    user=user,
                    password=password
                )
            
            # Test connection
            self.connector.show_active_connections()
            self.console.print("[green]✓ Connected successfully![/green]\n")
            
        except Exception as e:
            self.console.print(f"[red]Failed to connect: {e}[/red]")
            self.console.print("[yellow]Continuing in demo mode...[/yellow]\n")
            self.connector = None
    
    def display_command(self, command_dict: dict):
        """Display parsed command in a nice format"""
        operation = command_dict.get("operation", "unknown")
        description = command_dict.get("description", "")
        risk_level = command_dict.get("risk_level", "unknown")
        sql = command_dict.get("sql", "")
        
        # Create info panel
        info_text = f"""
[bold]Operation:[/bold] {operation.replace('_', ' ').title()}
[bold]Description:[/bold] {description}
[bold]Risk Level:[/bold] [{'red' if risk_level == 'high' else 'yellow' if risk_level == 'medium' else 'green'}]{risk_level.upper()}[/]
"""
        
        self.console.print(Panel(info_text, title="📋 Command Info", border_style="cyan"))
        
        # Display SQL
        if sql:
            syntax = Syntax(sql, "sql", theme="monokai", line_numbers=True)
            self.console.print("\n[bold]SQL Command:[/bold]")
            self.console.print(syntax)
        
        # Display parameters if any
        if command_dict.get("parameters"):
            self.console.print("\n[bold]Parameters:[/bold]")
            for key, value in command_dict["parameters"].items():
                self.console.print(f"  • {key}: {value}")
    
    def display_results(self, results: list):
        """Display query results in a table"""
        if not results:
            self.console.print("[yellow]No results returned[/yellow]")
            return
        
        if len(results) == 1 and "affected_rows" in results[0]:
            self.console.print(f"[green]✓ {results[0]['affected_rows']} rows affected[/green]")
            return
        
        # Create table
        table = Table(show_header=True, header_style="bold magenta")
        
        # Add columns
        if results:
            for key in results[0].keys():
                table.add_column(key)
            
            # Add rows
            for row in results[:50]:  # Limit to 50 rows for display
                table.add_row(*[str(v) for v in row.values()])
        
        self.console.print(table)
        
        if len(results) > 50:
            self.console.print(f"\n[yellow]Showing first 50 of {len(results)} results[/yellow]")
    
    def execute_command(self, command_dict: dict):
        """Execute a validated command"""
        if not self.connector:
            self.console.print("[yellow]⚠️  Demo mode - command would be executed in production[/yellow]")
            return
        
        sql = command_dict.get("sql", "")
        operation = command_dict.get("operation", "unknown")
        
        try:
            # Execute the query
            results = self.connector.execute_query(sql)
            
            # Log the operation
            self.logger.log_operation(
                user=os.getenv("USER", "unknown"),
                operation=operation,
                sql=sql,
                success=True,
                affected_rows=len(results) if results else 0
            )
            
            # Display results
            self.console.print("\n[bold green]✓ Command executed successfully![/bold green]\n")
            self.display_results(results)
            
        except Exception as e:
            self.console.print(f"[bold red]✗ Execution failed:[/bold red] {e}")
            self.logger.log_operation(
                user=os.getenv("USER", "unknown"),
                operation=operation,
                sql=sql,
                success=False,
                error=str(e)
            )
    
    def process_natural_language(self, command: str):
        """Process a natural language command"""
        self.console.print("\n[cyan]🤔 Parsing command...[/cyan]\n")
        
        # Parse with agent
        command_dict = self.agent.parse_command(command, self.db_type)
        
        if "error" in command_dict:
            self.console.print(f"[red]Error: {command_dict['error']}[/red]")
            return
        
        # Display the parsed command
        self.display_command(command_dict)
        
        # Validate safety
        sql = command_dict.get("sql", "")
        is_safe, risk_level, message = self.validator.validate_sql(sql)
        
        self.console.print(f"\n[bold]Safety Check:[/bold] [{('green' if is_safe else 'red')}]{message}[/]")
        
        if not is_safe:
            self.console.print("[red]Command blocked for safety reasons[/red]")
            
            # Offer safer alternative
            safer_sql = self.validator.suggest_safer_alternative(sql, risk_level)
            if safer_sql != sql:
                self.console.print("\n[yellow]Suggested safer alternative:[/yellow]")
                syntax = Syntax(safer_sql, "sql", theme="monokai")
                self.console.print(syntax)
            return
        
        # Ask for confirmation if needed
        if self.validator.require_confirmation(command_dict):
            self.console.print()
            confirm = Confirm.ask("⚠️  This operation requires confirmation. Proceed?", default=False)
            if not confirm:
                self.console.print("[yellow]Operation cancelled[/yellow]")
                return
        
        # Execute command
        self.execute_command(command_dict)
    
    def show_help(self):
        """Show help message"""
        help_text = """
[bold cyan]Available Commands:[/bold cyan]

[yellow]Natural Language Examples:[/yellow]
  • "Show all active database connections"
  • "Kill idle sessions older than 30 minutes"
  • "Show me which queries are blocking others"
  • "Copy data from users table to users_backup with limit 1000"
  • "Show the top 10 largest tables"
  • "Kill session with PID 12345"
  • "Show all locks in the database"
  • "Analyze the users table"

[yellow]Special Commands:[/yellow]
  • help - Show this help message
  • exit/quit - Exit the CLI
  • history - Show recent command history
  • demo - Toggle demo mode

[bold]Tips:[/bold]
  • Be specific in your requests
  • The agent will ask for confirmation on dangerous operations
  • All operations are logged for audit purposes
"""
        self.console.print(Panel(help_text, title="📖 Help", border_style="cyan"))
    
    def show_history(self):
        """Show recent command history"""
        history = self.logger.get_recent_operations(10)
        
        if not history:
            self.console.print("[yellow]No command history found[/yellow]")
            return
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Timestamp")
        table.add_column("Operation")
        table.add_column("Success")
        table.add_column("SQL Preview")
        
        for entry in history:
            timestamp = entry["timestamp"][:19]
            operation = entry["operation"]
            success = "✓" if entry["success"] else "✗"
            sql_preview = entry["sql"][:50] + "..." if len(entry["sql"]) > 50 else entry["sql"]
            
            table.add_row(timestamp, operation, success, sql_preview)
        
        self.console.print(table)
    
    def run(self):
        """Main CLI loop"""
        self.setup()
        self.show_help()
        
        while True:
            try:
                command = Prompt.ask("\n[bold cyan]dba>[/bold cyan]")
                
                if not command.strip():
                    continue
                
                # Handle special commands
                if command.lower() in ["exit", "quit"]:
                    self.console.print("[green]Goodbye![/green]")
                    break
                elif command.lower() == "help":
                    self.show_help()
                elif command.lower() == "history":
                    self.show_history()
                elif command.lower() == "demo":
                    if self.connector:
                        self.console.print("[yellow]Disconnecting from database...[/yellow]")
                        self.connector = None
                    else:
                        self.console.print("[yellow]Already in demo mode[/yellow]")
                else:
                    # Process as natural language command
                    self.process_natural_language(command)
                    
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Use 'exit' to quit[/yellow]")
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")


if __name__ == "__main__":
    cli = DBACommandCLI()
    cli.run()
