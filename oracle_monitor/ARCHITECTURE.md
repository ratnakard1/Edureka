# Oracle Performance Monitoring System - Architecture

## 🏗️ System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│                        ORACLE DATABASE (Target)                         │
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                │
│  │  v$session   │  │ v$lock       │  │ dba_*        │                │
│  │  v$sql       │  │ v$instance   │  │ dba_segments │                │
│  └──────────────┘  └──────────────┘  └──────────────┘                │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ SQL Queries (Read-Only)
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                     DATABASE CONNECTION LAYER                           │
│                        (db_connection.py)                               │
│                                                                         │
│  • Connection Pooling          • Query Validation                      │
│  • Auto Reconnection           • Read-Only Enforcement                 │
│  • Safety Checks               • Parameterized Queries                 │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                        MONITORING MODULES                               │
│                                                                         │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌────────────────┐│
│  │ Blocked Sessions    │  │ Tablespace Monitor  │  │ Connection     ││
│  │ Monitor             │  │                     │  │ Monitor        ││
│  │                     │  │                     │  │                ││
│  │ • Find blocked >5m  │  │ • Usage tracking    │  │ • Pool usage   ││
│  │ • Blocker chains    │  │ • Alert at 90%      │  │ • Active/idle  ││
│  │ • Lock analysis     │  │ • Growth trends     │  │ • By user/prog ││
│  │ • Generate reports  │  │ • Top consumers     │  │ • Long-running ││
│  └─────────────────────┘  └─────────────────────┘  └────────────────┘│
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ Metrics Data
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                         ANALYSIS LAYER                                  │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │             Anomaly Detector (anomaly_detector.py)              │  │
│  │                                                                 │  │
│  │  • Rolling Window Baselines (100 samples)                      │  │
│  │  • Z-Score Calculation (threshold: 2.5σ)                       │  │
│  │  • Severity Assessment (critical/warning/info)                 │  │
│  │  • Historical Pattern Learning                                 │  │
│  │  • Priority-Based Ranking                                      │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │             AI Reasoning (ai_reasoning.py)                      │  │
│  │                                                                 │  │
│  │  • Google Gemini Integration (gemini-2.5-flash)                │  │
│  │  • Natural Language Explanations                               │  │
│  │  • Root Cause Analysis                                         │  │
│  │  • Remediation Recommendations                                 │  │
│  │  • Executive Summaries                                         │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ Analyzed Data + AI Insights
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                         ALERT LAYER                                     │
│                        (alert_manager.py)                               │
│                                                                         │
│  • Email Formatting (HTML + Text)                                      │
│  • Alert Throttling (prevents spam)                                    │
│  • Severity-Based Routing                                              │
│  • Summary Reports                                                     │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ Email via SMTP
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                         EMAIL SERVER                                    │
│                     (smtp.gmail.com or other)                           │
│                                                                         │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ Email Delivery
                                 │
┌────────────────────────────────▼────────────────────────────────────────┐
│                                                                         │
│                         DBA / RECIPIENTS                                │
│                      (ratnakard@amdocs.com)                             │
│                                                                         │
│  Receives:                                                              │
│  • Anomaly alerts                                                       │
│  • AI-generated analysis                                                │
│  • Remediation recommendations                                          │
│  • SQL commands for fixes                                               │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Monitoring Cycle Workflow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    START MONITORING CYCLE                           │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 1: DATA COLLECTION                                           │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  Parallel Execution:                                                │
│  • blocked_sessions.generate_report()                               │
│  • tablespace_monitor.generate_report()                             │
│  • connection_monitor.generate_report()                             │
│                                                                     │
│  Duration: ~5-10 seconds                                            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 2: BASELINE UPDATE                                           │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  For each metric:                                                   │
│  • Add new sample to rolling window                                 │
│  • Update statistical baseline (mean, stddev)                       │
│  • Store in anomaly_detector                                        │
│                                                                     │
│  Duration: <1 second                                                │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 3: ANOMALY DETECTION                                         │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  For each metric value:                                             │
│  1. Calculate Z-score vs baseline                                   │
│  2. Check if |Z-score| > threshold (2.5)                            │
│  3. Assess severity (critical/warning/info)                         │
│  4. Record anomaly if detected                                      │
│                                                                     │
│  Duration: ~1-2 seconds                                             │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 4: PRIORITIZATION                                            │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  Priority Score = Severity Score + Type Score + Recency Score       │
│                                                                     │
│  • Critical severity: 100 points                                    │
│  • Warning severity: 50 points                                      │
│  • Tablespace issues: 30 points                                     │
│  • Recent anomalies: up to 20 points                                │
│                                                                     │
│  Sort by total score (descending)                                   │
│                                                                     │
│  Duration: <1 second                                                │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 5: AI ANALYSIS                                               │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  If anomalies detected:                                             │
│  • Call Gemini API for each issue type                              │
│  • Generate natural language explanations                           │
│  • Produce root cause hypotheses                                    │
│  • Create remediation steps                                         │
│  • Generate executive summary                                       │
│                                                                     │
│  Duration: 2-5 seconds per analysis                                 │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 6: ALERTING                                                  │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  For critical/warning anomalies:                                    │
│  1. Check alert throttling rules                                    │
│  2. Format email (HTML + plain text)                                │
│  3. Include anomaly details + AI analysis                           │
│  4. Send via SMTP                                                   │
│  5. Update alert history                                            │
│                                                                     │
│  Duration: 1-3 seconds                                              │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 7: LOGGING & CLEANUP                                         │
│  ────────────────────────────────────────────────────────────────── │
│                                                                     │
│  • Write cycle summary to log                                       │
│  • Save anomaly history to disk                                     │
│  • Save baseline storage to disk                                    │
│  • Update performance metrics                                       │
│                                                                     │
│  Duration: <1 second                                                │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     WAIT FOR NEXT CYCLE                             │
│                  (default: 300 seconds / 5 minutes)                 │
└─────────────────────────────────────────────────────────────────────┘
```

**Total Cycle Time:** Typically 10-30 seconds  
**Wait Time:** 300 seconds (configurable)  
**Overall Frequency:** Every ~5 minutes

---

## 📊 Data Flow Diagram

```
┌──────────────┐
│   Oracle DB  │
└──────┬───────┘
       │
       │ 1. Query v$session, v$lock, dba_*
       │    (Read-only, parameterized)
       ▼
┌──────────────────────┐
│  DB Connection       │
│  • Validate query    │──────┐
│  • Execute safely    │      │ 2. Raw metrics
│  • Return results    │      │
└──────────────────────┘      │
                              ▼
                     ┌────────────────────┐
                     │  Monitoring Module │
                     │  • Parse data      │
                     │  • Calculate %     │
                     │  • Format JSON     │
                     └─────────┬──────────┘
                               │
                               │ 3. Structured metrics
                               ▼
                    ┌──────────────────────┐
                    │  Anomaly Detector    │
                    │  • Add to baseline   │────┐
                    │  • Calculate Z-score │    │
                    │  • Detect anomalies  │    │
                    └──────────┬───────────┘    │
                               │                 │ 4. Historical data
                               │ 5. Anomalies    │    (persisted)
                               ▼                 ▼
                    ┌──────────────────────┐  ┌─────────────────┐
                    │   AI Reasoning       │  │ JSON Storage    │
                    │   • Call Gemini      │  │ • baselines     │
                    │   • Generate text    │  │ • anomalies     │
                    │   • Explain issues   │  └─────────────────┘
                    └──────────┬───────────┘
                               │
                               │ 6. Analysis + Anomalies
                               ▼
                    ┌──────────────────────┐
                    │   Alert Manager      │
                    │   • Check throttle   │
                    │   • Format email     │
                    │   • Send SMTP        │
                    └──────────┬───────────┘
                               │
                               │ 7. Email
                               ▼
                    ┌──────────────────────┐
                    │   DBA Inbox          │
                    │   ratnakard@amdocs   │
                    └──────────────────────┘
```

---

## 🔐 Security Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     SECURITY LAYERS                             │
└─────────────────────────────────────────────────────────────────┘

Layer 1: Credential Management
┌─────────────────────────────────────────────────────────────────┐
│  • Environment Variables (.env file)                            │
│  • No hardcoded credentials                                     │
│  • Restricted file permissions (600)                            │
│  • Masked in logs and displays                                  │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
Layer 2: Database Access Control
┌─────────────────────────────────────────────────────────────────┐
│  • Dedicated read-only user                                     │
│  • SELECT privileges only                                       │
│  • Session set to READ ONLY mode                                │
│  • No DML/DDL permissions                                       │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
Layer 3: Query Validation
┌─────────────────────────────────────────────────────────────────┐
│  • Whitelist: SELECT, WITH                                      │
│  • Blacklist: INSERT, UPDATE, DELETE, DROP, etc.                │
│  • All queries validated before execution                       │
│  • Parameterized queries (no SQL injection)                     │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
Layer 4: Network Security
┌─────────────────────────────────────────────────────────────────┐
│  • TLS/STARTTLS for SMTP                                        │
│  • HTTPS for Gemini API                                         │
│  • Minimal port exposure                                        │
│  • Firewall rules recommended                                   │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
Layer 5: Audit & Logging
┌─────────────────────────────────────────────────────────────────┐
│  • All queries logged                                           │
│  • All alerts logged                                            │
│  • All errors logged                                            │
│  • Complete audit trail                                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🧩 Module Interaction Diagram

```
                    ┌─────────────────┐
                    │   main.py       │
                    │  Orchestrator   │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
    ┌──────────────┐  ┌──────────┐  ┌──────────────┐
    │   config     │  │    db    │  │   anomaly    │
    │              │  │ connection│  │   detector   │
    └──────────────┘  └─────┬────┘  └──────────────┘
                            │
         ┌──────────────────┼──────────────────┐
         │                  │                  │
         ▼                  ▼                  ▼
    ┌─────────┐      ┌─────────────┐    ┌──────────┐
    │ blocked │      │ tablespace  │    │connection│
    │sessions │      │  monitor    │    │ monitor  │
    └────┬────┘      └──────┬──────┘    └─────┬────┘
         │                  │                  │
         └──────────────────┼──────────────────┘
                            │
                            ▼
                    ┌───────────────┐
                    │      AI       │
                    │   reasoning   │
                    └───────┬───────┘
                            │
                            ▼
                    ┌───────────────┐
                    │     alert     │
                    │    manager    │
                    └───────────────┘

Dependencies:
• All modules depend on config.py
• Monitors depend on db_connection.py
• AI reasoning is independent
• Alert manager is independent
• Main orchestrator coordinates all
```

---

## 💾 Data Persistence

```
┌─────────────────────────────────────────────────────────────────┐
│                     FILE STORAGE                                │
└─────────────────────────────────────────────────────────────────┘

logs/oracle_monitor.log
├── Application logs
├── Error messages
├── Cycle summaries
└── Query executions

logs/baseline_storage.json
├── Metric baselines
│   ├── tablespace_usage_USERS: [75.5, 76.2, ...]
│   ├── connection_usage_percent: [65.2, 64.8, ...]
│   └── blocked_sessions_count: [0, 1, 0, ...]
└── Rolling windows (100 samples each)

logs/anomaly_history.json
├── Detected anomalies
│   ├── timestamp
│   ├── metric_name
│   ├── current_value
│   ├── baseline_value
│   ├── severity
│   └── recommended_action
└── Last 1000 anomalies

.env
├── Configuration
├── Credentials
├── API keys
└── Thresholds

Format: JSON for structured data, plain text for logs
Rotation: Recommended daily for logs
Backup: Configuration and historical data
```

---

## ⚡ Performance Optimization

```
┌─────────────────────────────────────────────────────────────────┐
│                  PERFORMANCE OPTIMIZATIONS                      │
└─────────────────────────────────────────────────────────────────┘

1. Database Queries
   ├── Use indexes on v$session, dba_* views
   ├── Fetch only required columns
   ├── Use bind variables for query reuse
   └── Connection pooling

2. Memory Management
   ├── Rolling windows (limited size: 100 samples)
   ├── Anomaly history cap (1000 records)
   ├── Lazy loading of AI analysis
   └── Efficient JSON serialization

3. I/O Operations
   ├── Asynchronous log writing
   ├── Batch baseline updates
   ├── Deferred disk persistence
   └── Compressed historical data

4. AI API Calls
   ├── Only for detected anomalies
   ├── Cached responses (future)
   ├── Parallel requests (future)
   └── Timeout handling

5. Alert Throttling
   ├── Prevents excessive API calls
   ├── Reduces email load
   ├── Prioritizes critical issues
   └── In-memory tracking

Typical Resource Usage:
• CPU: <5% average
• Memory: ~200MB
• Disk I/O: <1MB/cycle
• Network: <5KB/cycle (database queries)
```

---

## 🔄 State Machine

```
┌─────────────────────────────────────────────────────────────────┐
│              MONITORING SYSTEM STATE MACHINE                    │
└─────────────────────────────────────────────────────────────────┘

     ┌──────────────┐
     │              │
     │  STARTING    │
     │              │
     └──────┬───────┘
            │ Initialize components
            │
            ▼
     ┌──────────────┐
     │              │
     │  READY       │◄──────────────────────┐
     │              │                       │
     └──────┬───────┘                       │
            │ Start cycle                   │
            │                               │
            ▼                               │
     ┌──────────────┐                       │
     │              │                       │
     │ COLLECTING   │                       │
     │   METRICS    │                       │
     └──────┬───────┘                       │
            │ Metrics collected             │
            │                               │
            ▼                               │
     ┌──────────────┐                       │
     │              │                       │
     │  ANALYZING   │                       │
     │              │                       │
     └──────┬───────┘                       │
            │ Anomalies detected            │
            │                               │
            ▼                               │
     ┌──────────────┐                       │
     │              │                       │
     │  ALERTING    │                       │
     │              │                       │
     └──────┬───────┘                       │
            │ Alerts sent                   │
            │                               │
            ▼                               │
     ┌──────────────┐                       │
     │              │                       │
     │  WAITING     │───────────────────────┘
     │              │ Sleep interval
     └──────┬───────┘
            │
            │ CTRL+C or Error
            ▼
     ┌──────────────┐
     │              │
     │  STOPPING    │
     │              │
     └──────┬───────┘
            │ Cleanup
            │
            ▼
     ┌──────────────┐
     │              │
     │  STOPPED     │
     │              │
     └──────────────┘
```

---

## 📡 External Integrations

```
┌─────────────────────────────────────────────────────────────────┐
│                  EXTERNAL INTEGRATIONS                          │
└─────────────────────────────────────────────────────────────────┘

Oracle Database
├── Protocol: Oracle Net (SQL*Net)
├── Driver: python-oracledb
├── Port: 1521 (default)
├── Authentication: Username/Password
└── Connection: Pooled, auto-reconnect

Google Gemini AI
├── API: REST (HTTPS)
├── Model: gemini-2.5-flash
├── Authentication: API Key
├── Rate Limits: Per project
└── Usage: On-demand (anomalies only)

SMTP Server (Email)
├── Protocol: SMTP with STARTTLS
├── Port: 587 (default)
├── Authentication: Username/Password
├── Format: MIME Multipart (HTML + Text)
└── Throttling: Application-level

File System
├── Configuration: .env file
├── Logs: logs/*.log
├── Data: logs/*.json
└── Permissions: 600 (restricted)
```

---

## 🎯 Architecture Benefits

### Modularity
✅ Each component is independent  
✅ Easy to test individually  
✅ Can be replaced/upgraded separately

### Scalability
✅ Horizontal scaling possible (multiple instances)  
✅ Handles large databases (1000+ sessions)  
✅ Efficient resource usage

### Reliability
✅ Automatic reconnection  
✅ Error handling at every layer  
✅ Graceful degradation  
✅ Audit trail for debugging

### Security
✅ Read-only operations  
✅ Credential isolation  
✅ Query validation  
✅ Audit logging

### Maintainability
✅ Clean separation of concerns  
✅ Comprehensive documentation  
✅ Extensive comments  
✅ Test coverage

---

## 🚀 Future Architecture Enhancements

### Planned Improvements
- [ ] Web dashboard (FastAPI + React)
- [ ] Prometheus/Grafana metrics
- [ ] Multi-database support
- [ ] Microservices architecture
- [ ] Kubernetes deployment
- [ ] Real-time WebSocket alerts
- [ ] Machine learning predictions
- [ ] Automated remediation

---

**Architecture Version:** 1.0  
**Last Updated:** December 12, 2025  
**Status:** Production Ready ✅
