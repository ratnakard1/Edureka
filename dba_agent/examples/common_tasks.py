#!/usr/bin/env python3
"""
Common DBA Tasks Examples

This file demonstrates how to automate common DBA tasks
using the natural language interface.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DBAAgent
from validators.safety import SafetyValidator, AuditLogger


class CommonDBATask:
    """Collection of common DBA tasks"""
    
    def __init__(self):
        self.agent = DBAAgent()
        self.validator = SafetyValidator()
        self.logger = AuditLogger()
    
    def parse_and_explain(self, command: str, db_type: str = "postgresql"):
        """Parse a command and explain what it does"""
        print(f"\n{'='*70}")
        print(f"Command: {command}")
        print('='*70)
        
        # Parse
        result = self.agent.parse_command(command, db_type)
        
        if "error" in result:
            print(f"❌ Error: {result['error']}")
            return None
        
        # Display
        print(f"\n📋 Operation: {result['operation']}")
        print(f"📝 Description: {result['description']}")
        print(f"⚠️  Risk Level: {result['risk_level']}")
        print(f"\n💻 SQL:")
        print(f"   {result['sql']}")
        
        # Validate
        is_safe, risk, message = self.validator.validate_sql(result['sql'])
        status = "✅" if is_safe else "❌"
        print(f"\n{status} Safety: {message} (Risk: {risk})")
        
        return result


def main():
    """Demonstrate common DBA tasks"""
    
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Please set OPENAI_API_KEY environment variable")
        return
    
    tasks = CommonDBATask()
    
    print("""
╔═══════════════════════════════════════════════════════════════════╗
║                    Common DBA Tasks Examples                      ║
║              Natural Language → SQL Translation                   ║
╚═══════════════════════════════════════════════════════════════════╝
    """)
    
    # SESSION MANAGEMENT
    print("\n" + "🔴 SESSION MANAGEMENT ".center(70, "="))
    
    tasks.parse_and_explain(
        "Show all database connections"
    )
    
    tasks.parse_and_explain(
        "Kill idle sessions older than 1 hour"
    )
    
    tasks.parse_and_explain(
        "Terminate all connections from user 'readonly_user'"
    )
    
    tasks.parse_and_explain(
        "Show sessions that are waiting for locks"
    )
    
    # BLOCKING & LOCKS
    print("\n" + "🔒 BLOCKING & LOCKS ".center(70, "="))
    
    tasks.parse_and_explain(
        "Show me all current locks"
    )
    
    tasks.parse_and_explain(
        "Find queries that are blocking other queries"
    )
    
    tasks.parse_and_explain(
        "Show deadlocks in the database"
    )
    
    # DATA OPERATIONS
    print("\n" + "📦 DATA OPERATIONS ".center(70, "="))
    
    tasks.parse_and_explain(
        "Copy users created in the last 7 days to users_backup limit 500"
    )
    
    tasks.parse_and_explain(
        "Archive orders older than 1 year to orders_archive"
    )
    
    tasks.parse_and_explain(
        "Copy data from staging.users to production.users where verified=true limit 100"
    )
    
    # PERFORMANCE & MONITORING
    print("\n" + "📊 PERFORMANCE & MONITORING ".center(70, "="))
    
    tasks.parse_and_explain(
        "Show the top 10 largest tables"
    )
    
    tasks.parse_and_explain(
        "Find queries running longer than 5 minutes"
    )
    
    tasks.parse_and_explain(
        "Show table statistics for the users table"
    )
    
    tasks.parse_and_explain(
        "Check replication lag on all replicas"
    )
    
    # MAINTENANCE
    print("\n" + "🔧 MAINTENANCE ".center(70, "="))
    
    tasks.parse_and_explain(
        "Analyze the orders table"
    )
    
    tasks.parse_and_explain(
        "Vacuum and analyze all tables in the public schema"
    )
    
    tasks.parse_and_explain(
        "Update statistics for the products table"
    )
    
    # EMERGENCY SCENARIOS
    print("\n" + "🚨 EMERGENCY SCENARIOS ".center(70, "="))
    
    tasks.parse_and_explain(
        "Kill all queries running longer than 10 minutes"
    )
    
    tasks.parse_and_explain(
        "Terminate all connections to the staging database"
    )
    
    tasks.parse_and_explain(
        "Find and kill the query blocking PID 12345"
    )
    
    print("\n" + "="*70)
    print("✅ All examples completed!")
    print("="*70)
    
    print("""
💡 Tips:
   1. All these commands work in the interactive CLI
   2. Test in demo mode before using on production
   3. Review generated SQL before executing
   4. High-risk operations will ask for confirmation
   5. All operations are logged for audit

🎯 Next Steps:
   - Try these commands in the CLI: python cli.py
   - Adapt them to your specific database needs
   - Create custom scripts for recurring tasks
    """)


if __name__ == "__main__":
    main()
