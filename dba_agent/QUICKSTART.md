# 🚀 Quick Start Guide

Get up and running with the DBA Command Executor in 5 minutes!

## Step 1: Install Dependencies

```bash
cd /workspace/dba_agent
pip install -r requirements.txt
```

## Step 2: Set Your API Key

```bash
export OPENAI_API_KEY='your-openai-api-key-here'
```

## Step 3: Run in Demo Mode

Start the interactive CLI in demo mode (no database connection required):

```bash
python cli.py
```

When prompted, select option `3` for Demo mode.

## Step 4: Try Some Commands

Once the CLI is running, try these commands:

### View Active Connections
```
dba> Show all active database connections
```

### Identify Blocking Queries
```
dba> Show me which queries are blocking others
```

### Kill Idle Sessions
```
dba> Kill sessions that have been idle for more than 30 minutes
```

### Copy Data Safely
```
dba> Copy data from users table to users_backup with limit 100
```

### Check Table Sizes
```
dba> Show me the top 10 largest tables
```

## Step 5: Connect to Real Database (Optional)

To connect to a real database:

1. Start the CLI: `python cli.py`
2. Select `1` for PostgreSQL or `2` for MySQL
3. Enter your connection details
4. Start executing commands!

## Common Use Cases

### 🔴 Emergency: Kill Runaway Queries

```
dba> Show me queries running longer than 5 minutes
dba> Kill session with PID 12345
```

### 🔍 Investigation: Find What's Slow

```
dba> Show all locks in the database
dba> Show me which queries are blocking others
dba> Show connections from user 'app_user'
```

### 📊 Maintenance: Routine Tasks

```
dba> Analyze the users table
dba> Show the largest tables
dba> Check replication status
```

### 📦 Data Operations: Safe Copying

```
dba> Copy recent orders to archive table limit 1000
dba> Copy users where status='inactive' to users_archive
```

## Safety Features

✅ **Built-in Safety Checks**
- Automatic risk assessment
- Confirmation prompts for dangerous operations
- WHERE clause requirements for DELETE/UPDATE
- Row limits for bulk operations

✅ **Audit Trail**
- All commands logged automatically
- View history with `history` command
- Track who did what and when

✅ **Preview Mode**
- See what would happen before execution
- Suggest safer alternatives for risky commands
- Demo mode for testing

## Tips

1. **Be Specific**: The more specific your command, the better the result
   - ❌ "Kill some sessions"
   - ✅ "Kill idle sessions older than 30 minutes"

2. **Test First**: Always test in demo mode or dev environment first

3. **Review SQL**: Check the generated SQL before confirming execution

4. **Use Limits**: For data operations, always specify row limits

5. **Check History**: Use `history` command to see recent operations

## Getting Help

- Type `help` in the CLI for available commands
- Check `README.md` for detailed documentation
- Run `python examples/example_usage.py` for code examples

## Troubleshooting

**Can't connect to database?**
- Try demo mode first
- Verify connection parameters
- Check database is running

**Command not parsing correctly?**
- Be more specific
- Include table names and conditions
- Try rephrasing

**Need to undo something?**
- Check audit log: `dba_audit.log`
- Review history: `history` command
- Contact your DBA if critical

## Next Steps

1. ✅ Run in demo mode
2. ✅ Try the example commands
3. ⬜ Connect to dev database
4. ⬜ Test your common DBA tasks
5. ⬜ Configure for production use
6. ⬜ Set up audit log monitoring

---

**Ready to become a DBA wizard? Start typing natural language commands!** 🧙‍♂️
