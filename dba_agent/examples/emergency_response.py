#!/usr/bin/env python3
"""
Emergency Response Examples

Quick reference for handling database emergencies with natural language commands.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DBAAgent


def print_emergency_guide():
    """Print emergency response guide"""
    
    guide = """
╔═══════════════════════════════════════════════════════════════════╗
║                    🚨 EMERGENCY RESPONSE GUIDE 🚨                 ║
║                  DBA Natural Language Commands                    ║
╚═══════════════════════════════════════════════════════════════════╝

⚠️  WHEN TO USE: Database performance issues, runaway queries, locks

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 SCENARIO 1: Database Running Slow
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Identify the problem
├─ "Show all active queries"
├─ "Show queries running longer than 5 minutes"
└─ "Find the slowest queries right now"

Step 2: Check for blocking
├─ "Show me which queries are blocking others"
├─ "Show all locks in the database"
└─ "Find deadlocks"

Step 3: Take action
├─ "Kill session with PID <number>"
└─ "Terminate queries running longer than 10 minutes"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 SCENARIO 2: Specific User/App Causing Issues
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Find their connections
├─ "Show all connections from user 'app_user'"
├─ "Show connections from IP address 10.0.0.5"
└─ "Find sessions from application 'web_app'"

Step 2: Review their activity
├─ "Show queries from user 'app_user'"
└─ "Find long-running queries from user 'app_user'"

Step 3: Terminate if needed
├─ "Kill all sessions from user 'app_user'"
└─ "Terminate idle connections from user 'app_user'"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 SCENARIO 3: Disk Space Issues
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Find large tables
├─ "Show the top 20 largest tables"
├─ "Show table sizes in the public schema"
└─ "Find tables larger than 10GB"

Step 2: Check for bloat
├─ "Show tables that need vacuuming"
└─ "Find tables with high bloat"

Step 3: Clean up
├─ "Vacuum the large_table"
└─ "Analyze all tables in the public schema"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 SCENARIO 4: Too Many Connections
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Count connections
├─ "Show total number of connections"
├─ "Count connections by user"
└─ "Show connection limit and current usage"

Step 2: Find idle connections
├─ "Show idle sessions older than 30 minutes"
└─ "Find abandoned connections"

Step 3: Clean up
├─ "Kill idle sessions older than 1 hour"
└─ "Terminate all idle connections"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔥 SCENARIO 5: Replication Issues
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Check replication status
├─ "Show replication status"
├─ "Check replication lag on all replicas"
└─ "Show streaming replication connections"

Step 2: Identify problems
├─ "Show replicas with high lag"
└─ "Find stopped replication slots"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚡ QUICK REFERENCE COMMANDS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Monitoring:
├─ "Show all active connections"
├─ "Show current locks"
├─ "Show blocking queries"
└─ "Show long-running queries"

Termination:
├─ "Kill session PID <number>"
├─ "Kill idle sessions older than <time>"
└─ "Terminate queries running longer than <time>"

Investigation:
├─ "Show queries from user <name>"
├─ "Find connections from IP <address>"
└─ "Show sessions waiting for locks"

Maintenance:
├─ "Analyze table <name>"
├─ "Vacuum table <name>"
└─ "Show table sizes"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️  SAFETY REMINDERS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ Always review the generated SQL before executing
✅ Test commands in demo mode first when possible
✅ Use confirmation prompts for high-risk operations
✅ All operations are logged for audit trail
✅ Keep audit logs for compliance and debugging

❌ Never DROP databases through the agent (blocked)
❌ Avoid mass DELETE/UPDATE without WHERE clauses (blocked)
❌ Don't skip confirmation prompts in production
❌ Don't ignore risk level warnings

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 HOW TO USE THIS GUIDE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Start the CLI: python cli.py
2. Identify your scenario above
3. Run the suggested commands
4. Review results and take action
5. Document the incident

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    """
    
    print(guide)


def demonstrate_emergency_commands():
    """Demonstrate emergency command parsing"""
    
    if not os.getenv("OPENAI_API_KEY"):
        print("\n❌ Set OPENAI_API_KEY to see command parsing examples")
        return
    
    print("\n" + "="*70)
    print("EMERGENCY COMMAND PARSING EXAMPLES")
    print("="*70)
    
    agent = DBAAgent()
    
    emergency_commands = [
        "Show all queries running longer than 10 minutes",
        "Kill session with PID 12345",
        "Find what's blocking my queries",
        "Show the top 5 largest tables",
        "Kill all idle sessions older than 2 hours",
    ]
    
    for cmd in emergency_commands:
        print(f"\n📝 Command: {cmd}")
        result = agent.parse_command(cmd, "postgresql")
        
        if "error" not in result:
            print(f"   → Operation: {result['operation']}")
            print(f"   → Risk: {result['risk_level']}")
            print(f"   → SQL: {result['sql'][:70]}...")
        else:
            print(f"   → Error: {result['error']}")


def main():
    """Main function"""
    print_emergency_guide()
    
    print("\n" + "="*70)
    print("Would you like to see command parsing examples? (y/n): ", end="")
    
    try:
        choice = input().strip().lower()
        if choice == 'y':
            demonstrate_emergency_commands()
    except:
        pass
    
    print("\n" + "="*70)
    print("📚 Save this guide for quick reference during emergencies!")
    print("🚀 Start the CLI with: python cli.py")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
