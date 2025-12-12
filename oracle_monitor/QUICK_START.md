# Oracle Performance Monitoring System - Quick Start Guide

## 📦 What Was Created

A complete, production-ready Oracle database performance monitoring system with:

### ✅ Core Modules (9 files)
1. **config.py** - Configuration management
2. **db_connection.py** - Oracle database connectivity
3. **blocked_sessions.py** - Blocked sessions monitoring
4. **tablespace_monitor.py** - Tablespace usage monitoring
5. **connection_monitor.py** - Connection pool monitoring
6. **anomaly_detector.py** - Statistical anomaly detection
7. **ai_reasoning.py** - AI-powered analysis with Gemini
8. **alert_manager.py** - Email alerting system
9. **main.py** - Main orchestrator

### ✅ Testing Suite (4 files)
- test_config.py
- test_db_connection.py
- test_anomaly_detector.py
- README_TESTING.md

### ✅ Documentation (4 files)
- README.md - Complete system documentation
- DEPLOYMENT.md - Detailed deployment guide
- QUICK_START.md - This file
- .env.example - Configuration template

---

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies (1 min)

```bash
cd /workspace/oracle_monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Configure Environment (2 mins)

```bash
cp .env.example .env
nano .env
```

**Minimum Required Configuration:**
```ini
ORACLE_USER=your_username
ORACLE_PASSWORD=your_password
ORACLE_SERVICE=ORCL
ORACLE_HOST=your_oracle_host

SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
ALERT_EMAIL=ratnakard@amdocs.com

GEMINI_API_KEY=your_gemini_api_key
```

### Step 3: Test Connection (30 seconds)

```bash
cd src
python db_connection.py
```

Expected: "✅ Connection established successfully!"

### Step 4: Run Monitoring (1 min)

```bash
# Test run (no alerts sent)
python main.py --once --test

# Production run (sends alerts)
python main.py --once
```

### Step 5: Start Continuous Monitoring

```bash
# Run every 5 minutes (default)
python main.py

# Or custom interval (10 minutes)
python main.py --interval 600
```

---

## 📋 Testing Each Module

### Test Configuration
```bash
cd src
python config.py
```
✅ Shows: Configuration validation status

### Test Database Connection
```bash
python db_connection.py
```
✅ Shows: Connection info, database version

### Test Blocked Sessions Monitor
```bash
python blocked_sessions.py
```
✅ Shows: Blocked sessions count and details

### Test Tablespace Monitor
```bash
python tablespace_monitor.py
```
✅ Shows: Tablespace usage statistics

### Test Connection Monitor
```bash
python connection_monitor.py
```
✅ Shows: Session counts and usage percentage

### Test Anomaly Detector
```bash
python anomaly_detector.py
```
✅ Shows: Baseline calculation and anomaly detection demo

### Test AI Reasoning
```bash
python ai_reasoning.py
```
✅ Shows: AI-generated explanation for sample anomaly

### Test Alert Manager
```bash
python alert_manager.py
```
✅ Shows: Test email sent confirmation

---

## 📊 Understanding the Output

### Monitoring Cycle Output

```
======================================================================
Oracle Performance Monitoring System - Starting
======================================================================
Initializing monitoring components...
✓ Database connection established
✓ Blocked sessions monitor initialized
✓ Tablespace monitor initialized
✓ Connection monitor initialized
✓ Anomaly detector initialized
✓ AI reasoning engine initialized
✓ Alert manager initialized

======================================================================
Starting monitoring cycle at 2025-12-12 10:30:00
======================================================================

[1/6] Collecting metrics from monitors...
  → Checking for blocked sessions...
     Found 0 blocked sessions
  → Checking tablespace usage...
     Monitored 15 tablespaces
  → Checking connection utilization...
     Connection usage: 45.2%

[2/6] Updating historical baselines...

[3/6] Detecting anomalies...
     Detected 2 anomalies

[4/6] Prioritizing anomalies by impact...
     Critical: 0, Warning: 2

[5/6] Generating AI-powered analysis...
  → Generating AI analysis for tablespace issues...

[6/6] Processing alerts...
  → Sending WARNING alert for 2 issues...
     Alerts sent: 1

======================================================================
Monitoring cycle completed in 15.32 seconds
Anomalies: 2, Alerts: 1
======================================================================
```

---

## 📧 Email Alert Example

When issues are detected, you'll receive an email like:

**Subject:** [WARNING] WARNING: 2 Database Issues Detected

**Content includes:**
- Timestamp and database name
- Summary statistics
- Detailed anomaly information
- AI-generated analysis
- Recommended actions
- SQL commands for remediation

---

## 🎯 Module-Specific Usage

### Finding Blocked Sessions

```python
from db_connection import OracleConnection
from blocked_sessions import BlockedSessionsMonitor

with OracleConnection() as db:
    monitor = BlockedSessionsMonitor(db)
    report = monitor.generate_report()
    
    if report['summary']['total_blocked'] > 0:
        print(f"Found {report['summary']['total_blocked']} blocked sessions!")
        for item in report['data']:
            print(f"  SID {item['blocked_sid']} blocked by {item['blocker_sid']}")
            print(f"  Wait time: {item['current_value']}")
            print(f"  Action: {item['recommended_action']}")
```

### Monitoring Tablespace Usage

```python
from tablespace_monitor import TablespaceMonitor

with OracleConnection() as db:
    monitor = TablespaceMonitor(db)
    report = monitor.generate_report()
    
    # Get critical tablespaces
    critical = [ts for ts in report['data'] if ts['severity'] == 'critical']
    
    for ts in critical:
        print(f"CRITICAL: {ts['tablespace_name']} at {ts['current_value']}")
        print(f"  Free space: {ts['free_mb']} MB")
        print(f"  Auto-extend: {ts['autoextensible']}")
        print(f"  Action: {ts['recommended_action']}")
```

### Checking Connection Usage

```python
from connection_monitor import ConnectionMonitor

with OracleConnection() as db:
    monitor = ConnectionMonitor(db)
    report = monitor.generate_report()
    
    summary = report['summary']
    print(f"Total sessions: {summary['total_sessions']}")
    print(f"Active: {summary['active_sessions']}")
    print(f"Inactive: {summary['inactive_sessions']}")
    print(f"Usage: {summary['connection_usage_percent']}%")
    
    if report['severity'] in ['critical', 'warning']:
        print(f"WARNING: {report['data'][0]['recommended_action']}")
```

### Using Anomaly Detection

```python
from anomaly_detector import AnomalyDetector

detector = AnomalyDetector()

# Build baseline with historical data
for day in range(30):
    daily_usage = 75 + (day % 10)  # Simulated data
    detector.add_metric_sample('tablespace_usage_USERS', daily_usage)

# Check current value
is_anomaly, score = detector.is_anomaly('tablespace_usage_USERS', 95)

if is_anomaly:
    severity = detector.assess_anomaly_severity(score, 'tablespace')
    print(f"ANOMALY DETECTED!")
    print(f"  Score: {score:.2f}")
    print(f"  Severity: {severity}")
```

### Getting AI Analysis

```python
from ai_reasoning import AIReasoning

ai = AIReasoning()

# Get explanation for anomaly
explanation = ai.explain_anomaly(
    metric='tablespace_usage_USERS',
    current_value='95.2%',
    baseline_value='75.0%',
    severity='critical',
    context={
        'tablespace_name': 'USERS',
        'autoextend': 'NO',
        'free_space_mb': 50
    }
)

print(explanation)
```

### Sending Custom Alerts

```python
from alert_manager import AlertManager

alert_mgr = AlertManager()

# Send custom alert
alert_mgr.send_alert(
    subject='Custom Alert: Database Issue',
    severity='warning',
    anomalies=[{
        'metric': 'custom_metric',
        'current_value': '100',
        'baseline_value': '50',
        'severity': 'warning',
        'anomaly_reason': 'Custom issue detected',
        'recommended_action': 'Take specific action...'
    }],
    ai_analysis='AI-generated analysis here',
    summary={'Key Metric': 'Value'}
)
```

---

## 🔧 Command Line Options

```bash
# Run single cycle and exit
python main.py --once

# Run in test mode (no alerts sent)
python main.py --test

# Run with custom interval (seconds)
python main.py --interval 600

# Combine options
python main.py --once --test
```

---

## 📝 Configuration Reference

### Thresholds You Can Tune

| Parameter | Default | Description | Recommended Range |
|-----------|---------|-------------|-------------------|
| `BLOCKED_SESSION_THRESHOLD_MINUTES` | 5 | When to alert on blocked sessions | 5-10 minutes |
| `TABLESPACE_ALERT_THRESHOLD` | 90 | Warning threshold for tablespace | 85-90% |
| `TABLESPACE_CRITICAL_THRESHOLD` | 95 | Critical threshold for tablespace | 95-98% |
| `MONITORING_INTERVAL_SECONDS` | 300 | How often to check | 300-600 seconds |

### Adjusting Sensitivity

**More Sensitive (Earlier Alerts):**
```ini
BLOCKED_SESSION_THRESHOLD_MINUTES=3
TABLESPACE_ALERT_THRESHOLD=85
TABLESPACE_CRITICAL_THRESHOLD=90
```

**Less Sensitive (Fewer Alerts):**
```ini
BLOCKED_SESSION_THRESHOLD_MINUTES=10
TABLESPACE_ALERT_THRESHOLD=95
TABLESPACE_CRITICAL_THRESHOLD=98
```

---

## 🐛 Common Issues & Solutions

### "Database connection not available"
```bash
# Check connectivity
sqlplus ${ORACLE_USER}/${ORACLE_PASSWORD}@${ORACLE_SERVICE}

# Verify environment variables
python -c "from config import Config; print(Config.get_oracle_dsn())"
```

### "Email alerts not sending"
```bash
# Test SMTP connection
telnet smtp.gmail.com 587

# For Gmail, use App Password
# https://myaccount.google.com/apppasswords

# Test email function
cd src && python alert_manager.py
```

### "Gemini API error"
```bash
# Verify API key
echo $GEMINI_API_KEY

# Test API access
curl -H "x-goog-api-key: ${GEMINI_API_KEY}" \
  https://generativelanguage.googleapis.com/v1/models
```

### "Permission denied on Oracle views"
```sql
-- Run as SYSDBA
GRANT SELECT ANY DICTIONARY TO monitoring_user;

-- Or grant specific views (see DEPLOYMENT.md)
```

---

## 📂 File Locations

```
/workspace/oracle_monitor/
├── src/              # All Python modules
├── tests/            # Unit tests
├── logs/             # Log files (created on first run)
│   ├── oracle_monitor.log
│   ├── anomaly_history.json
│   └── baseline_storage.json
├── .env              # Your configuration (create from .env.example)
└── requirements.txt  # Python dependencies
```

---

## 🚀 Production Deployment

### Option 1: Systemd Service (Recommended for Linux)

```bash
# See DEPLOYMENT.md for complete systemd setup
sudo systemctl enable oracle-monitor
sudo systemctl start oracle-monitor
sudo systemctl status oracle-monitor
```

### Option 2: Cron Job

```bash
# Edit crontab
crontab -e

# Add line (runs every 5 minutes)
*/5 * * * * cd /workspace/oracle_monitor/src && /path/to/venv/bin/python main.py --once
```

### Option 3: Docker Container

```bash
docker build -t oracle-monitor .
docker run -d --name oracle-monitor --env-file .env oracle-monitor
```

---

## 📊 Monitoring the Monitor

### Check if Running

```bash
# Check process
ps aux | grep main.py

# Check recent logs
tail -f logs/oracle_monitor.log

# Check for errors
grep ERROR logs/oracle_monitor.log
```

### View Statistics

```bash
# Count monitoring cycles today
grep "Monitoring cycle completed" logs/oracle_monitor.log | grep $(date +%Y-%m-%d) | wc -l

# Check recent alerts
grep "Sending.*alert" logs/oracle_monitor.log | tail -10

# View anomaly history
python -c "import json; print(json.dumps(json.load(open('logs/anomaly_history.json')), indent=2))"
```

---

## 🎓 Learning Path

1. **Day 1:** Deploy and configure system
2. **Day 2:** Monitor logs, verify alerts
3. **Week 1:** Tune thresholds based on your environment
4. **Week 2:** Review anomaly history, adjust baselines
5. **Month 1:** Analyze patterns, optimize configuration

---

## 📞 Need Help?

1. **Check logs:** `tail -f logs/oracle_monitor.log`
2. **Test modules:** Run individual Python files
3. **Review docs:** See README.md and DEPLOYMENT.md
4. **Run tests:** `pytest tests/ -v`
5. **Contact:** ratnakard@amdocs.com

---

## ✅ Success Checklist

- [ ] All modules tested individually
- [ ] Database connection working
- [ ] Test email received
- [ ] AI analysis generated
- [ ] Single monitoring cycle completed successfully
- [ ] Alerts received for real issues
- [ ] System running continuously
- [ ] Logs being written
- [ ] No errors in last 24 hours

---

**You're all set! The system is monitoring your Oracle database 24/7.**

For detailed information, see:
- **README.md** - Complete documentation
- **DEPLOYMENT.md** - Deployment guide
- **tests/README_TESTING.md** - Testing guide
