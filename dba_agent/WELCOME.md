# 👋 Welcome to DBA Command Executor!

```
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║          🎯 DBA Command Executor via Natural Language 🎯          ║
║                                                                   ║
║              "You speak → Agent executes safely"                 ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
```

## 🚀 Quick Start (30 seconds)

```bash
# 1. Set your API key
export OPENAI_API_KEY='your-key-here'

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the interactive CLI
python cli.py
```

## 💬 Example Commands

Once running, try these natural language commands:

```
dba> Show all active database connections

dba> Kill idle sessions older than 30 minutes

dba> Show me which queries are blocking others

dba> Copy data from users table to users_backup with limit 1000

dba> Show the top 10 largest tables

dba> Find queries running longer than 5 minutes
```

## ✨ What Can It Do?

### 🔴 Kill Sessions
- "Kill session with PID 12345"
- "Terminate all idle connections"
- "Kill queries running longer than 10 minutes"

### 🔒 Lock & Blocking Detection
- "Show all locks in the database"
- "Find what's blocking my queries"
- "Show deadlocks"

### 📦 Copy Data
- "Copy recent orders to archive table"
- "Copy users where status='inactive' to backup"
- (Always with safety limits!)

### 📊 Monitoring & Maintenance
- "Show the largest tables"
- "Check replication status"
- "Analyze the orders table"

## 🔒 Safety Features

- ✅ Automatic risk assessment
- ✅ Blocks dangerous operations (DROP DATABASE)
- ✅ Requires confirmation for high-risk operations
- ✅ Complete audit trail of all operations
- ✅ Suggests safer alternatives for risky commands

## 📚 Documentation

| File | What's Inside |
|------|---------------|
| `README.md` | Full documentation with all features |
| `QUICKSTART.md` | Get started in 5 minutes |
| `ARCHITECTURE.md` | System design and architecture |
| `PROJECT_SUMMARY.md` | Project overview |
| `demo.ipynb` | Interactive Jupyter notebook |

## 🎯 Examples & Guides

```bash
# Basic examples
python examples/example_usage.py

# Common DBA tasks
python examples/common_tasks.py

# Emergency response guide
python examples/emergency_response.py
```

## 🏗️ Project Structure

```
dba_agent/
├── cli.py                 # Interactive CLI - START HERE!
├── demo.ipynb            # Jupyter notebook demo
├── core/
│   └── agent.py          # AI-powered natural language parser
├── connectors/
│   ├── postgresql.py     # PostgreSQL operations
│   └── mysql.py          # MySQL operations
├── validators/
│   └── safety.py         # Safety checks & audit logging
└── examples/             # Example scripts
```

## 🎓 Learning Path

1. **First Time?** → Start with `QUICKSTART.md`
2. **Want Examples?** → Open `demo.ipynb` or run examples
3. **Ready to Use?** → Run `python cli.py`
4. **Need Help?** → Check `README.md`
5. **Emergency?** → See `examples/emergency_response.py`

## 🌟 Key Features

```
┌─────────────────────────────────────────────────────┐
│  Natural Language Input                             │
│  "Kill idle sessions older than 30 minutes"         │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  AI-Powered Parsing (GPT-4)                         │
│  Converts to: SELECT pg_terminate_backend(pid)...   │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Safety Validation                                   │
│  Risk Level: HIGH - Confirmation Required           │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  User Confirmation                                   │
│  ⚠️ This will terminate 3 sessions. Proceed? (y/n)  │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│  Execution & Logging                                │
│  ✓ 3 sessions terminated. Operation logged.         │
└─────────────────────────────────────────────────────┘
```

## 🎨 Demo Mode

No database? No problem! Run in demo mode:

```bash
python cli.py
# Select option 3: Demo mode
```

This will:
- ✅ Parse all your commands
- ✅ Generate SQL
- ✅ Show safety checks
- ❌ Not execute (no database needed)

Perfect for learning and testing!

## 🔧 Requirements

- Python 3.8+
- OpenAI API key
- PostgreSQL or MySQL (optional for demo mode)

## 💡 Pro Tips

1. **Be Specific**: "Kill sessions older than 30 minutes" beats "kill some sessions"
2. **Test First**: Use demo mode before production
3. **Review SQL**: Always check generated SQL before confirming
4. **Use History**: Type `history` to see recent operations
5. **Check Logs**: All operations logged to `dba_audit.log`

## 🚨 Emergency Quick Reference

```
Problem: Database is slow
└─→ "Show queries running longer than 5 minutes"
    └─→ "Show which queries are blocking others"
        └─→ "Kill session with PID <number>"

Problem: Too many connections
└─→ "Show all active connections"
    └─→ "Show idle sessions older than 30 minutes"
        └─→ "Kill idle sessions older than 1 hour"

Problem: Need to copy data
└─→ "Copy data from source to dest where condition limit 100"
    └─→ Review the SQL
        └─→ Confirm and execute
```

## 🎯 Next Steps

### Beginners
1. Read `QUICKSTART.md`
2. Run `python cli.py` in demo mode
3. Try the example commands above

### Advanced Users
1. Check `ARCHITECTURE.md`
2. Review `examples/common_tasks.py`
3. Connect to your database
4. Start automating DBA tasks!

### DBAs in Emergency
1. Go straight to `examples/emergency_response.py`
2. Find your scenario
3. Run the suggested commands

## 🤝 Support

Need help?
1. Check the troubleshooting section in `README.md`
2. Review example scripts
3. Try demo mode first
4. Check audit logs for errors

## 🎉 You're All Set!

Ready to transform your DBA workflow? Start with:

```bash
python cli.py
```

Type `help` at the prompt for available commands.

---

**Made with ❤️ for DBAs who value their time**

Questions? Check the documentation files or run the examples!
