#!/usr/bin/env python3
"""
Example usage of the DBA Command Executor
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DBAAgent
from validators.safety import SafetyValidator
from connectors.postgresql import PostgreSQLConnector


def example_parse_commands():
    """Example: Parse natural language commands"""
    print("=" * 60)
    print("Example 1: Parsing Natural Language Commands")
    print("=" * 60)
    
    agent = DBAAgent()
    
    # Example commands
    commands = [
        "Show all active database connections",
        "Kill idle sessions older than 30 minutes",
        "Show me which queries are blocking others",
        "Copy data from users table to users_backup limit 100",
        "Show the top 10 largest tables",
    ]
    
    for cmd in commands:
        print(f"\n📝 Command: {cmd}")
        result = agent.parse_command(cmd, db_type="postgresql")
        
        if "error" not in result:
            print(f"   Operation: {result['operation']}")
            print(f"   Description: {result['description']}")
            print(f"   Risk Level: {result['risk_level']}")
            print(f"   SQL: {result['sql'][:80]}...")
        else:
            print(f"   Error: {result['error']}")


def example_safety_validation():
    """Example: Safety validation"""
    print("\n" + "=" * 60)
    print("Example 2: Safety Validation")
    print("=" * 60)
    
    validator = SafetyValidator()
    
    test_queries = [
        "SELECT * FROM users LIMIT 100;",
        "DELETE FROM users;",  # Dangerous - no WHERE
        "DELETE FROM users WHERE created_at < '2020-01-01';",  # Safe
        "DROP DATABASE production;",  # Blocked
        "UPDATE users SET status = 'inactive';",  # Dangerous - no WHERE
    ]
    
    for query in test_queries:
        print(f"\n🔍 Testing: {query}")
        is_safe, risk_level, message = validator.validate_sql(query)
        
        status = "✓ SAFE" if is_safe else "✗ BLOCKED"
        print(f"   {status} - Risk: {risk_level} - {message}")
        
        if not is_safe or risk_level == "high":
            safer = validator.suggest_safer_alternative(query, risk_level)
            if safer != query:
                print(f"   💡 Suggested: {safer}")


def example_with_postgres():
    """Example: Using with PostgreSQL (requires connection)"""
    print("\n" + "=" * 60)
    print("Example 3: PostgreSQL Integration (Demo)")
    print("=" * 60)
    
    print("\n⚠️  This example requires a PostgreSQL database connection.")
    print("Set these environment variables to test:")
    print("  - DB_HOST")
    print("  - DB_PORT")
    print("  - DB_NAME")
    print("  - DB_USER")
    print("  - DB_PASSWORD")
    
    # Check if environment variables are set
    if not all([
        os.getenv("DB_HOST"),
        os.getenv("DB_PORT"),
        os.getenv("DB_NAME"),
        os.getenv("DB_USER"),
        os.getenv("DB_PASSWORD")
    ]):
        print("\n❌ Database credentials not found, skipping real connection test")
        return
    
    try:
        connector = PostgreSQLConnector(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT")),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )
        
        print("\n✓ Connected to PostgreSQL")
        
        # Show active connections
        print("\n📊 Active Connections:")
        connections = connector.show_active_connections()
        for conn in connections[:5]:  # Show first 5
            print(f"   PID: {conn.get('pid')} | User: {conn.get('usename')} | State: {conn.get('state')}")
        
        # Show table sizes
        print("\n📊 Largest Tables:")
        tables = connector.get_table_sizes(5)
        for table in tables:
            print(f"   {table.get('schemaname')}.{table.get('tablename')}: {table.get('size')}")
            
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")


def example_complete_workflow():
    """Example: Complete workflow from natural language to execution"""
    print("\n" + "=" * 60)
    print("Example 4: Complete Workflow")
    print("=" * 60)
    
    agent = DBAAgent()
    validator = SafetyValidator()
    
    # Natural language command
    natural_command = "Show me all database connections that have been idle for more than 1 hour"
    
    print(f"\n🗣️  User says: {natural_command}")
    
    # Step 1: Parse
    print("\n1️⃣ Parsing natural language...")
    command = agent.parse_command(natural_command, db_type="postgresql")
    
    if "error" in command:
        print(f"   ❌ Parse error: {command['error']}")
        return
    
    print(f"   ✓ Parsed as: {command['operation']}")
    
    # Step 2: Explain
    print("\n2️⃣ Explaining command...")
    explanation = agent.explain_command(command)
    print(explanation)
    
    # Step 3: Validate
    print("3️⃣ Validating safety...")
    is_safe, risk_level, message = validator.validate_sql(command['sql'])
    print(f"   {('✓' if is_safe else '✗')} {message} (Risk: {risk_level})")
    
    # Step 4: Check if confirmation needed
    if validator.require_confirmation(command):
        print("\n4️⃣ ⚠️  This command requires confirmation")
    else:
        print("\n4️⃣ ✓ No confirmation required")
    
    # Step 5: Execute (demo mode)
    print("\n5️⃣ Execution (demo mode - not actually running)")
    print(f"   Would execute: {command['sql']}")


def main():
    """Run all examples"""
    print("\n🚀 DBA Command Executor - Examples\n")
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY environment variable not set")
        print("Please set it to run these examples:")
        print("  export OPENAI_API_KEY='your-api-key'")
        return
    
    try:
        example_parse_commands()
        example_safety_validation()
        example_with_postgres()
        example_complete_workflow()
        
        print("\n" + "=" * 60)
        print("✓ All examples completed!")
        print("=" * 60)
        
        print("\n💡 Next steps:")
        print("   - Run the interactive CLI: python cli.py")
        print("   - Check out the README.md for more information")
        print("   - Customize for your specific database needs")
        
    except Exception as e:
        print(f"\n❌ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
