# Natural Language DBA Executor

This project implements a DBA (Database Administrator) Agent that takes natural language instructions and executes them safely against a database.

## Features

- **Natural Language to SQL**: Converts requests like "Kill all idle sessions" or "Check for blocking locks" into SQL commands.
- **Safety First**:
  - Classifies commands by risk level (Low, Medium, High, Critical).
  - Requires explicit confirmation for destructive or high-risk operations.
  - Explains the action before execution.
- **Mock Environment**: Currently setup with a SQLite mock database containing `sessions` and `users` tables for demonstration.

## Usage

1. **Setup**:
   Ensure you have the required dependencies (mainly `openai` and `pydantic`).
   Set your `OPENAI_API_KEY` in a `.env` file or environment variable.

2. **Run the Agent**:
   ```bash
   python dba_agent.py
   ```

3. **Example Commands**:
   - "Show me all active sessions"
   - "Kill all sessions that are idle" (Simulated by DELETE from mock sessions table)
   - "Check for any blocking queries"
   - "Back up the users table to users_backup"

## Extensibility

To use with a real database (PostgreSQL, MySQL, etc.):
1. Update the `_setup_mock_db` and connection logic in `DBAAgent.__init__` to connect to your real DB.
2. Update the system prompt in `analyze_request` to generate the specific dialect of SQL for your database (e.g., Postgres `pg_terminate_backend` instead of simulated deletes).
