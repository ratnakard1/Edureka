# DBA Command Executor via Natural Language

A safe, intelligent database administration tool that converts natural language commands into database operations. You speak → the agent executes safely.

## Features

### 🎯 Core Capabilities

1. **Session Management**
   - List all active database sessions
   - View session details (user, database, query, duration)
   - Kill sessions gracefully or forcefully
   - Filter sessions by database, user, or duration

2. **Locking & Blocking Detection**
   - Identify blocking sessions
   - Detect waiting locks
   - Resolve blocking issues automatically
   - View detailed lock information

3. **Data Operations**
   - Copy data between tables
   - Filter data with WHERE clauses
   - Selective column copying
   - Auto-create target tables
   - Batch processing for large datasets

## Safety Features

- ✅ Transaction support for rollback capability
- ✅ Session verification before killing
- ✅ Prevents killing your own session
- ✅ Clear warnings for destructive operations
- ✅ Validation of table names and structures
- ✅ Graceful error handling

## Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your database credentials and OpenAI API key
```

3. **Configure database connection:**
Edit `.env` file:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your_password
OPENAI_API_KEY=your_openai_api_key
```

## Usage

### Interactive Mode

Run the executor interactively:

```bash
python dba_executor.py
```

Then type natural language commands:

```
DBA> List all active sessions
DBA> Kill session 12345
DBA> Check for blocking sessions
DBA> Copy data from users to users_backup
DBA> Copy table orders to orders_archive where status = 'completed'
```

### Single Command Mode

Execute a single command:

```bash
python dba_executor.py "List all sessions for database mydb"
python dba_executor.py "Kill session 12345"
python dba_executor.py "Check for blocking"
python dba_executor.py "Copy users table to users_backup"
```

### Programmatic Usage

```python
from dba_executor import DBAExecutor

executor = DBAExecutor()
result = await executor.execute("List all active sessions")
print(result)
```

## Example Commands

### Session Management

```
# List all sessions
"List all active sessions"
"Show me sessions for database production"
"List sessions for user admin"
"Show sessions running longer than 30 minutes"

# Kill sessions
"Kill session 12345"
"Terminate session 67890"
"Force kill session 11111"
```

### Locking & Blocking

```
# Check for issues
"Check for blocking sessions"
"Find locked tables"
"Show me blocking information for database mydb"

# Resolve issues
"Resolve blocking by killing session 12345"
"Kill the blocking session"
"Terminate blocking session 67890"
```

### Data Copying

```
# Basic copy
"Copy data from users to users_backup"
"Copy table orders to orders_archive"

# With filtering
"Copy users to users_backup where created_at < '2024-01-01'"
"Copy orders to archive where status = 'completed'"

# Selective columns
"Copy id, name, email from users to users_backup"

# Create target table
"Copy users to users_backup and create table if needed"
```

## Architecture

```
dba_executor.py          # Main CLI and executor interface
dba_agent.py             # AI agent with natural language understanding
dba_tools.py             # Database operation tools (sessions, locks, copy)
```

## Database Support

Currently supports **PostgreSQL**. The tools use standard PostgreSQL functions:
- `pg_stat_activity` for session information
- `pg_cancel_backend()` / `pg_terminate_backend()` for killing sessions
- `pg_locks` for lock information
- Standard SQL for data copying

## Safety Considerations

⚠️ **Important Notes:**

1. **Session Killing**: Killing sessions can cause transaction rollback and data loss. Always verify session details first.

2. **Data Copying**: Large table copies can lock tables and impact performance. Use during maintenance windows when possible.

3. **Permissions**: Ensure the database user has appropriate permissions:
   - `pg_stat_activity` view access
   - `pg_cancel_backend()` / `pg_terminate_backend()` functions
   - Table read/write permissions

4. **Testing**: Test commands in a development environment before using in production.

## Troubleshooting

### Connection Issues
- Verify database credentials in `.env`
- Check database is accessible from your network
- Ensure PostgreSQL is running

### Permission Errors
- Grant necessary permissions to database user
- Check user has access to `pg_stat_activity` and `pg_locks`

### Tool Execution Errors
- Verify OpenAI API key is set correctly
- Check database connection is stable
- Review error messages for specific issues

## License

See LICENSE file in the repository root.

## Contributing

Contributions welcome! Please ensure:
- All database operations include proper error handling
- Safety checks are in place for destructive operations
- Code follows existing patterns and style
