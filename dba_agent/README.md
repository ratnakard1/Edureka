# 🎯 DBA Command Executor via Natural Language

Transform your DBA operations with AI-powered natural language commands. Speak naturally, and the agent executes safely with built-in validation and audit trails.

## ✨ Features

- 🗣️ **Natural Language Interface**: Speak commands naturally - no SQL syntax required
- 🔒 **Safety First**: Built-in validators prevent dangerous operations
- 📝 **Audit Logging**: Every command is logged for compliance and debugging
- 🎯 **Multi-Database Support**: PostgreSQL and MySQL (extensible to others)
- ⚡ **Interactive CLI**: Beautiful terminal interface with rich formatting
- 🧪 **Demo Mode**: Test commands without connecting to a real database
- 🛡️ **Risk Assessment**: Automatic risk level detection for all operations
- ✅ **Confirmation Prompts**: High-risk operations require explicit confirmation

## 🚀 Supported Operations

### Session Management
- Kill idle sessions
- Kill specific sessions by PID
- Show all active connections
- Filter sessions by user, database, or duration

### Lock & Blocking Detection
- Show current locks
- Identify blocking queries
- Display lock wait times
- Analyze deadlock situations

### Data Operations
- Copy data between tables (with safety limits)
- Bulk data operations with safeguards
- Preview operations before execution
- Automatic row limits for testing

### Performance & Maintenance
- Analyze table statistics
- Vacuum and optimize tables
- Show table sizes
- Check replication status
- Query performance analysis

## 📦 Installation

### Prerequisites

- Python 3.8+
- OpenAI API key
- PostgreSQL or MySQL database (for production use)

### Setup

1. **Clone or navigate to the project directory:**

```bash
cd dba_agent
```

2. **Install dependencies:**

```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**

```bash
export OPENAI_API_KEY='your-openai-api-key'

# Optional: For database connection testing
export DB_HOST='localhost'
export DB_PORT='5432'
export DB_NAME='your_database'
export DB_USER='your_user'
export DB_PASSWORD='your_password'
```

## 🎮 Usage

### Interactive CLI

The easiest way to use the DBA agent is through the interactive CLI:

```bash
python cli.py
```

You'll be prompted to:
1. Select database type (PostgreSQL/MySQL/Demo)
2. Enter connection details (if not demo mode)
3. Start issuing natural language commands

### Example Commands

Once in the CLI, you can use natural language commands like:

```
dba> Show all active database connections

dba> Kill idle sessions older than 30 minutes

dba> Show me which queries are blocking others

dba> Copy data from users table to users_backup with limit 1000

dba> Show the top 10 largest tables

dba> Kill session with PID 12345

dba> Show all locks in the database

dba> Analyze the users table

dba> Find connections from user 'app_user' that are idle

dba> Terminate all connections to database 'staging'
```

### Programmatic Usage

You can also use the agent programmatically:

```python
from core.agent import DBAAgent
from validators.safety import SafetyValidator
from connectors.postgresql import PostgreSQLConnector

# Initialize agent
agent = DBAAgent()

# Parse natural language command
command = agent.parse_command(
    "Show all idle sessions older than 1 hour",
    db_type="postgresql"
)

# Validate safety
validator = SafetyValidator()
is_safe, risk_level, message = validator.validate_sql(command['sql'])

if is_safe:
    # Connect to database
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        database="mydb",
        user="admin",
        password="secret"
    )
    
    # Execute
    results = connector.execute_query(command['sql'])
    print(f"Found {len(results)} idle sessions")
```

## 🛠️ Architecture

```
dba_agent/
├── core/
│   └── agent.py              # Main DBA agent with NLP parsing
├── connectors/
│   ├── postgresql.py         # PostgreSQL connector
│   └── mysql.py              # MySQL connector
├── validators/
│   └── safety.py             # Safety validators and audit logging
├── examples/
│   └── example_usage.py      # Example code and workflows
├── cli.py                    # Interactive CLI interface
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## 🔒 Safety Features

### Risk Levels

Every command is assigned a risk level:

- **LOW**: Read-only queries with no side effects
- **MEDIUM**: Data modification with WHERE clauses or explicit limits
- **HIGH**: Session termination, mass updates, or structural changes
- **CRITICAL**: Database/schema drops (automatically blocked)

### Validation Rules

1. **WHERE Clause Requirements**: DELETE and UPDATE must have WHERE clauses
2. **Row Limits**: Copy operations must specify LIMIT for safety
3. **Blocked Operations**: DROP DATABASE/SCHEMA are never allowed
4. **Confirmation Required**: High-risk operations require explicit user confirmation
5. **Audit Trail**: All operations are logged with timestamp, user, and outcome

### Safety Validators

```python
# Automatic validation
validator = SafetyValidator()

# Check SQL safety
is_safe, risk_level, message = validator.validate_sql(
    "DELETE FROM users WHERE last_login < '2020-01-01'"
)

# Get safer alternative
safer_sql = validator.suggest_safer_alternative(sql, risk_level)

# Validate parameters
is_valid, message = validator.validate_parameters(operation, params)
```

## 📊 Examples

### Example 1: Kill Idle Sessions

```bash
dba> Kill all sessions that have been idle for more than 2 hours
```

**What happens:**
1. Agent parses the natural language
2. Generates SQL: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle' AND state_change < NOW() - INTERVAL '2 hours'`
3. Validates safety (HIGH risk - requires confirmation)
4. Shows preview of sessions to be killed
5. Asks for confirmation
6. Executes and logs the operation

### Example 2: Identify Blocking Queries

```bash
dba> Show me what's blocking my queries
```

**What happens:**
1. Generates complex blocking query for PostgreSQL/MySQL
2. Executes immediately (LOW risk)
3. Displays results in formatted table showing:
   - Blocked PID and user
   - Blocking PID and user
   - Query text for both
   - Lock types and wait times

### Example 3: Safe Data Copy

```bash
dba> Copy recent users to backup table
```

**What happens:**
1. Parses "recent users" as time-based filter
2. Generates: `INSERT INTO users_backup SELECT * FROM users WHERE created_at > NOW() - INTERVAL '30 days' LIMIT 1000`
3. Automatically adds LIMIT for safety
4. Requires confirmation (MEDIUM risk)
5. Executes and reports rows copied

## 🧪 Testing

Run the example script to test without a real database:

```bash
python examples/example_usage.py
```

This will:
- Parse various natural language commands
- Demonstrate safety validation
- Show the complete workflow
- Provide example outputs

## 📝 Audit Logging

All operations are logged to `dba_audit.log` with:

```json
{
  "timestamp": "2025-12-18T10:30:00",
  "user": "dba_user",
  "operation": "kill_sessions",
  "sql": "SELECT pg_terminate_backend(12345)",
  "success": true,
  "affected_rows": 1,
  "error": null
}
```

View recent operations from the CLI:

```bash
dba> history
```

## 🔧 Configuration

### Database-Specific Operations

The agent adapts commands to your database type:

**PostgreSQL:**
- Uses `pg_terminate_backend()` for session kills
- Supports `pg_stat_activity` for monitoring
- VACUUM ANALYZE for maintenance

**MySQL:**
- Uses `KILL` command for sessions
- Supports `INFORMATION_SCHEMA` queries
- OPTIMIZE TABLE for maintenance

### Custom Operations

Extend the agent by adding operations to `agent.py`:

```python
self.supported_operations = [
    "kill_sessions",
    "show_locks",
    "show_blocking",
    "copy_data",
    # Add your custom operations
    "your_custom_operation"
]
```

## ⚠️ Important Notes

1. **Always test in demo mode first** before connecting to production databases
2. **Review generated SQL** before executing on critical systems
3. **Use read-only credentials** for monitoring operations
4. **Enable audit logging** in production environments
5. **Set up alerts** for high-risk operations
6. **Backup before** bulk data operations

## 🤝 Contributing

Want to add support for more databases or operations?

1. Create a new connector in `connectors/`
2. Implement the base operations
3. Update the agent's supported operations
4. Add examples and documentation

## 📄 License

See LICENSE file in the parent directory.

## 🆘 Troubleshooting

### "OPENAI_API_KEY not set"
Set your OpenAI API key: `export OPENAI_API_KEY='your-key'`

### "Failed to connect to database"
- Check connection parameters
- Verify database is running
- Test with standard client first
- Use demo mode to test parsing without connection

### "Command blocked for safety reasons"
- Review the suggested safer alternative
- Ensure WHERE clauses are present for UPDATE/DELETE
- Add LIMIT clauses for large operations
- Check if operation is in blocked list

### "Parse error"
- Be more specific in your natural language
- Include key details (table names, time periods, etc.)
- Try rephrasing the command
- Check examples for similar operations

## 📚 Additional Resources

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [MySQL Documentation](https://dev.mysql.com/doc/)
- [OpenAI API Reference](https://platform.openai.com/docs)

## 🎯 Roadmap

- [ ] Support for Oracle and SQL Server
- [ ] Web-based dashboard
- [ ] Slack/Teams integration
- [ ] Scheduled operations
- [ ] Machine learning for query optimization
- [ ] Role-based access control
- [ ] Multi-database operations
- [ ] Query templates and favorites
- [ ] Real-time monitoring dashboard
- [ ] Integration with observability tools

---

**Made with ❤️ for DBAs who prefer speaking to typing SQL**
