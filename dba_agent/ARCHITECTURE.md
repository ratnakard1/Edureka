# 🏗️ DBA Command Executor - Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ Interactive  │  │   Jupyter    │  │ Programmatic │        │
│  │     CLI      │  │   Notebook   │  │     API      │        │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
│         │                 │                 │                  │
└─────────┼─────────────────┼─────────────────┼──────────────────┘
          │                 │                 │
          └─────────────────┴─────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CORE AGENT LAYER                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │              DBAAgent (agent.py)                       │   │
│  │                                                        │   │
│  │  • parse_command()      → Natural Language → SQL      │   │
│  │  • explain_command()    → Human explanation           │   │
│  │  • validate_command()   → Safety check                │   │
│  │  • generate_safe_alternative() → Safer version        │   │
│  └───────────────────────┬────────────────────────────────┘   │
│                          │                                     │
└──────────────────────────┼─────────────────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │   OpenAI GPT-4 API    │
              │   (Natural Language   │
              │      Processing)       │
              └────────────┬───────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                   VALIDATION LAYER                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────┐    ┌──────────────────────┐         │
│  │  SafetyValidator     │    │   AuditLogger        │         │
│  │                      │    │                      │         │
│  │  • validate_sql()    │    │  • log_operation()   │         │
│  │  • check_patterns()  │    │  • get_history()     │         │
│  │  • suggest_safer()   │    │  • compliance_log    │         │
│  │  • require_confirm() │    │                      │         │
│  └──────────┬───────────┘    └──────────┬───────────┘         │
│             │                           │                      │
└─────────────┼───────────────────────────┼──────────────────────┘
              │                           │
              ▼                           ▼
    ┌──────────────────┐        ┌──────────────────┐
    │  Risk Assessment │        │   dba_audit.log  │
    │  • Low           │        │   (JSON format)  │
    │  • Medium        │        └──────────────────┘
    │  • High          │
    │  • Critical      │
    └──────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CONNECTOR LAYER                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌────────────────────────┐    ┌────────────────────────┐     │
│  │  PostgreSQLConnector   │    │    MySQLConnector      │     │
│  │                        │    │                        │     │
│  │  • show_connections()  │    │  • show_connections()  │     │
│  │  • show_locks()        │    │  • show_locks()        │     │
│  │  • kill_session()      │    │  • kill_session()      │     │
│  │  • copy_data()         │    │  • copy_data()         │     │
│  │  • vacuum_analyze()    │    │  • optimize_table()    │     │
│  └───────────┬────────────┘    └───────────┬────────────┘     │
│              │                             │                   │
└──────────────┼─────────────────────────────┼───────────────────┘
               │                             │
               ▼                             ▼
      ┌─────────────────┐          ┌─────────────────┐
      │   PostgreSQL    │          │      MySQL      │
      │    Database     │          │    Database     │
      └─────────────────┘          └─────────────────┘
```

## Data Flow

### 1. Command Processing Flow

```
Natural Language Command
         │
         ▼
    Parse with GPT-4
         │
         ▼
  Structured Command
   {operation, sql,
    risk_level, params}
         │
         ▼
   Safety Validation
         │
         ├─── BLOCKED ──→ Suggest Safer Alternative
         │
         ├─── HIGH RISK ──→ Require Confirmation
         │
         └─── SAFE ──────→ Continue
                           │
                           ▼
                    Execute on Database
                           │
                           ▼
                      Log to Audit
                           │
                           ▼
                   Return Results to User
```

### 2. Safety Validation Flow

```
SQL Command
     │
     ▼
Check for Blocked Patterns
     │
     ├─── DROP DATABASE ──→ BLOCK (Critical)
     │
     ├─── DELETE without WHERE ──→ BLOCK (High)
     │
     ├─── UPDATE without WHERE ──→ BLOCK (High)
     │
     └─── Pattern OK
              │
              ▼
       Risk Assessment
              │
              ├─── SELECT ──→ LOW
              │
              ├─── INSERT/UPDATE with WHERE ──→ MEDIUM
              │
              └─── KILL/TRUNCATE ──→ HIGH
                       │
                       ▼
              Parameter Validation
                       │
                       ▼
                  Return Result
            (is_safe, risk_level, message)
```

## Component Interactions

### Agent → Connector Flow

```python
# 1. User gives natural language
user_input = "Kill idle sessions older than 30 minutes"

# 2. Agent parses to structured command
command = agent.parse_command(user_input)
# → {
#     "operation": "kill_sessions",
#     "sql": "SELECT pg_terminate_backend(pid) FROM ...",
#     "risk_level": "high"
#   }

# 3. Validator checks safety
is_safe, risk, msg = validator.validate_sql(command['sql'])

# 4. If safe, connector executes
if is_safe:
    results = connector.execute_query(command['sql'])
    
# 5. Logger records operation
logger.log_operation(user, operation, sql, success, rows)
```

## Module Dependencies

```
cli.py
  ├─→ core.agent (DBAAgent)
  ├─→ validators.safety (SafetyValidator, AuditLogger)
  └─→ connectors.postgresql / connectors.mysql

core/agent.py
  └─→ openai (GPT-4 API)

validators/safety.py
  └─→ re (pattern matching)

connectors/postgresql.py
  └─→ psycopg2 (PostgreSQL driver)

connectors/mysql.py
  └─→ mysql.connector (MySQL driver)
```

## Security Layers

```
┌─────────────────────────────────────────┐
│  Layer 1: Input Validation             │
│  • Natural language parsing             │
│  • Intent recognition                   │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  Layer 2: Pattern Blocking              │
│  • Blocked operations (DROP DATABASE)   │
│  • Dangerous patterns detection         │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  Layer 3: Risk Assessment               │
│  • Automatic risk level assignment      │
│  • WHERE clause checking                │
│  • LIMIT enforcement                    │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  Layer 4: User Confirmation             │
│  • High-risk operations prompt          │
│  • Show preview of impact               │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│  Layer 5: Audit Logging                 │
│  • All operations logged                │
│  • Compliance trail                     │
│  • Error tracking                       │
└─────────────────────────────────────────┘
```

## Database Connector Architecture

### Common Interface

```python
class DatabaseConnector:
    """Base interface for all database connectors"""
    
    def execute_query(sql, params) -> List[Dict]
    def show_active_connections() -> List[Dict]
    def show_locks() -> List[Dict]
    def show_blocking_queries() -> List[Dict]
    def kill_session(pid) -> bool
    def copy_table_data(source, dest, where, limit) -> int
```

### PostgreSQL-Specific

```python
class PostgreSQLConnector(DatabaseConnector):
    """PostgreSQL implementation"""
    
    # PostgreSQL-specific methods
    def vacuum_analyze(table)
    def check_replication_status()
    
    # Uses pg_stat_activity, pg_locks, etc.
```

### MySQL-Specific

```python
class MySQLConnector(DatabaseConnector):
    """MySQL implementation"""
    
    # MySQL-specific methods
    def optimize_table(table)
    def check_replication_status()
    
    # Uses INFORMATION_SCHEMA, performance_schema, etc.
```

## Error Handling Flow

```
User Command
     │
     ▼
Try: Parse Command
     │
     ├─── Parse Error ──→ Show Error, Suggest Rephrase
     │
     └─── Parse Success
              │
              ▼
     Try: Validate SQL
              │
              ├─── Validation Failed ──→ Block & Suggest Alternative
              │
              └─── Validation Passed
                       │
                       ▼
              Try: Execute Query
                       │
                       ├─── Connection Error ──→ Log & Report
                       │
                       ├─── SQL Error ──→ Log & Report
                       │
                       └─── Success ──→ Log & Display Results
```

## Extensibility Points

### 1. Adding New Database Types

```python
# Create new connector
class OracleConnector(DatabaseConnector):
    def __init__(self, connection_params):
        # Implement Oracle-specific connection
        pass
    
    def execute_query(self, sql):
        # Implement Oracle query execution
        pass
    
    # Implement all required methods...
```

### 2. Adding New Operations

```python
# In agent.py
self.supported_operations.append("new_operation")

# In system prompt
"""
- new_operation: Description of what it does
"""

# In connector
def new_operation_method(self, params):
    # Implementation
    pass
```

### 3. Custom Safety Rules

```python
# In validators/safety.py
class CustomValidator(SafetyValidator):
    def __init__(self):
        super().__init__()
        self.blocked_patterns.append(r"CUSTOM_PATTERN")
    
    def validate_custom_rule(self, sql):
        # Custom validation logic
        pass
```

## Performance Considerations

1. **Connection Pooling**: Context managers handle connection lifecycle
2. **Query Limits**: Automatic LIMIT clauses for large result sets
3. **Caching**: Potential for caching frequent queries
4. **Async Support**: Can be extended with async/await
5. **Batch Operations**: Support for multiple commands

## Monitoring & Observability

```
┌──────────────────────┐
│   Audit Log File     │ ← All operations logged
│   (dba_audit.log)    │
└──────────────────────┘
          │
          ▼
┌──────────────────────┐
│   Log Analysis       │
│   • Success rate     │
│   • Error patterns   │
│   • User activity    │
│   • Risk distribution│
└──────────────────────┘
```

## Configuration Management

```
Environment Variables
  ├─→ OPENAI_API_KEY (required)
  ├─→ DB_HOST, DB_PORT, DB_NAME (optional)
  ├─→ DB_USER, DB_PASSWORD (optional)
  └─→ AUDIT_LOG_PATH (optional)

.env.example
  └─→ Template for configuration

Command-line Arguments
  └─→ CLI prompts for connection details
```

## Testing Strategy

```
Unit Tests
  ├─→ Agent parsing logic
  ├─→ Safety validators
  └─→ Connector methods

Integration Tests
  ├─→ Agent + Validator
  ├─→ Agent + Connector
  └─→ Full workflow

Demo Mode
  └─→ Test without real database
```

## Deployment Options

1. **Standalone CLI**: Run directly on DBA workstation
2. **Centralized Service**: API server for team use
3. **Container**: Docker image for consistent deployment
4. **Jupyter Server**: Interactive notebook environment

---

This architecture provides a solid foundation for safe, maintainable, and extensible database administration through natural language.
