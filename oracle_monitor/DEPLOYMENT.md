# Oracle Performance Monitoring System - Deployment Guide

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Pre-Deployment Checklist](#pre-deployment-checklist)
3. [Installation Steps](#installation-steps)
4. [Configuration](#configuration)
5. [Database Permissions](#database-permissions)
6. [Testing Deployment](#testing-deployment)
7. [Running the System](#running-the-system)
8. [Monitoring and Maintenance](#monitoring-and-maintenance)
9. [Troubleshooting](#troubleshooting)

---

## System Requirements

### Hardware Requirements
- **CPU:** 2+ cores recommended
- **RAM:** 4GB minimum, 8GB recommended
- **Disk:** 10GB free space for logs and historical data
- **Network:** Stable connection to Oracle database

### Software Requirements
- **Operating System:** Linux (Ubuntu 20.04+, RHEL 8+), macOS, or Windows with WSL
- **Python:** 3.9 or higher
- **Oracle Database:** 11g or higher (tested with 19c)
- **Oracle Client:** Instant Client 19c or higher (optional but recommended)

### External Services
- **Email Server:** SMTP server for alerts (Gmail, Sendgrid, etc.)
- **Google Gemini API:** API key for AI-powered analysis
- **Network Access:** 
  - Oracle database port (default 1521)
  - SMTP server port (default 587)
  - Internet access for Gemini API

---

## Pre-Deployment Checklist

- [ ] Oracle database is accessible from deployment server
- [ ] Database user has required SELECT permissions (see [Database Permissions](#database-permissions))
- [ ] SMTP server credentials available
- [ ] Google Gemini API key obtained
- [ ] Python 3.9+ installed
- [ ] pip or uv package manager installed
- [ ] Network firewall rules allow connections to database and SMTP server

---

## Installation Steps

### Step 1: Clone or Copy Project Files

```bash
# Navigate to desired installation directory
cd /opt

# Copy project files
cp -r /path/to/oracle_monitor .

# Or clone from git repository
# git clone https://github.com/your-org/oracle_monitor.git

cd oracle_monitor
```

### Step 2: Create Python Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Install required packages
pip install -r requirements.txt

# Verify installation
pip list | grep -E "oracledb|langchain|google-generativeai"
```

### Step 4: Install Oracle Instant Client (Optional but Recommended)

#### On Linux:

```bash
# Download Oracle Instant Client
wget https://download.oracle.com/otn_software/linux/instantclient/instantclient-basic-linux.x64-19.19.0.0.0dbru.zip

# Extract
unzip instantclient-basic-linux.x64-19.19.0.0.0dbru.zip -d /opt/oracle

# Set environment variables
export LD_LIBRARY_PATH=/opt/oracle/instantclient_19_19:$LD_LIBRARY_PATH
echo 'export LD_LIBRARY_PATH=/opt/oracle/instantclient_19_19:$LD_LIBRARY_PATH' >> ~/.bashrc
```

#### On macOS:

```bash
brew install instantclient-basic
```

### Step 5: Create Directory Structure

```bash
# Create required directories
mkdir -p logs
mkdir -p config
mkdir -p data

# Set permissions
chmod 755 logs config data
```

---

## Configuration

### Step 1: Create Environment Configuration

```bash
# Copy example configuration
cp .env.example .env

# Edit configuration
nano .env  # or vim, vi, etc.
```

### Step 2: Configure Oracle Database Connection

```ini
# Oracle Database Connection
ORACLE_USER=monitoring_user
ORACLE_PASSWORD=SecurePassword123
ORACLE_SERVICE=ORCL
ORACLE_HOST=oracle-db.company.com
ORACLE_PORT=1521
```

**Important:** Use a dedicated monitoring user with read-only permissions.

### Step 3: Configure Email Alerts

#### For Gmail:

```ini
# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
ALERT_EMAIL=ratnakard@amdocs.com
```

**Gmail Setup:**
1. Enable 2-Factor Authentication
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Use App Password in `SMTP_PASSWORD`

#### For Other SMTP Servers:

```ini
# Generic SMTP
SMTP_HOST=smtp.yourserver.com
SMTP_PORT=587
SMTP_USERNAME=monitoring@company.com
SMTP_PASSWORD=smtp_password
ALERT_EMAIL=ratnakard@amdocs.com
```

### Step 4: Configure Google Gemini API

```ini
# Google Gemini API
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

**Obtain API Key:**
1. Go to https://makersuite.google.com/app/apikey
2. Create new API key
3. Copy key to configuration

### Step 5: Configure Monitoring Thresholds

```ini
# Monitoring Configuration
BLOCKED_SESSION_THRESHOLD_MINUTES=5
TABLESPACE_ALERT_THRESHOLD=90
TABLESPACE_CRITICAL_THRESHOLD=95
MONITORING_INTERVAL_SECONDS=300
```

**Recommended Values:**
- **Blocked Sessions:** 5-10 minutes
- **Tablespace Alert:** 85-90%
- **Tablespace Critical:** 95-98%
- **Monitoring Interval:** 300 seconds (5 minutes)

### Step 6: Configure Logging

```ini
# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/oracle_monitor.log
```

**Log Levels:** DEBUG, INFO, WARNING, ERROR, CRITICAL

---

## Database Permissions

### Required Permissions

The monitoring user needs SELECT permissions on the following views:

```sql
-- Connect as SYSDBA or user with GRANT privileges
sqlplus / as sysdba

-- Create monitoring user
CREATE USER monitoring_user IDENTIFIED BY SecurePassword123;

-- Grant connect privilege
GRANT CONNECT TO monitoring_user;

-- Grant SELECT on required views
GRANT SELECT ON v$session TO monitoring_user;
GRANT SELECT ON v$lock TO monitoring_user;
GRANT SELECT ON v$sql TO monitoring_user;
GRANT SELECT ON v$instance TO monitoring_user;
GRANT SELECT ON v$resource_limit TO monitoring_user;
GRANT SELECT ON dba_data_files TO monitoring_user;
GRANT SELECT ON dba_free_space TO monitoring_user;
GRANT SELECT ON dba_tablespaces TO monitoring_user;
GRANT SELECT ON dba_segments TO monitoring_user;
GRANT SELECT ON dba_objects TO monitoring_user;

-- Optional: For growth trend analysis (requires Diagnostic Pack license)
GRANT SELECT ON dba_hist_tbspc_space_usage TO monitoring_user;
GRANT SELECT ON dba_hist_snapshot TO monitoring_user;

-- Grant SELECT ANY DICTIONARY (alternative to individual grants)
-- GRANT SELECT ANY DICTIONARY TO monitoring_user;
```

### Verify Permissions

```sql
-- Connect as monitoring user
sqlplus monitoring_user/SecurePassword123@ORCL

-- Test permissions
SELECT COUNT(*) FROM v$session;
SELECT COUNT(*) FROM dba_data_files;
SELECT COUNT(*) FROM dba_tablespaces;

-- Should all return results without errors
```

---

## Testing Deployment

### Step 1: Test Configuration

```bash
cd src
python config.py
```

**Expected Output:**
```
✅ Configuration is valid!

Current Configuration:
   ORACLE_USER: mo**************
   ORACLE_SERVICE: ORCL
   ...
```

### Step 2: Test Database Connection

```bash
python db_connection.py
```

**Expected Output:**
```
✅ Connection established successfully!

Database Information:
   Instance: ORCL
   Host: oracle-db.company.com
   Version: 19.0.0.0.0
   Status: OPEN
```

### Step 3: Test Individual Monitors

```bash
# Test blocked sessions monitor
python blocked_sessions.py

# Test tablespace monitor
python tablespace_monitor.py

# Test connection monitor
python connection_monitor.py
```

### Step 4: Test AI Reasoning

```bash
python ai_reasoning.py
```

**Expected Output:**
- AI-generated explanation for sample anomaly

### Step 5: Test Email Alerts

```bash
python alert_manager.py
```

**Expected Output:**
```
✅ Alert Manager initialized
📧 Testing email configuration...
   ✅ Test email sent successfully!
   Check inbox at: ratnakard@amdocs.com
```

### Step 6: Test Complete System (Dry Run)

```bash
python main.py --once --test
```

**Expected Output:**
```
Oracle Performance Monitoring System - Starting
======================================================================
✓ Database connection established
✓ Blocked sessions monitor initialized
✓ Tablespace monitor initialized
✓ Connection monitor initialized
✓ Anomaly detector initialized
✓ AI reasoning engine initialized
✓ Alert manager initialized

Starting monitoring cycle...
[1/6] Collecting metrics from monitors...
[2/6] Updating historical baselines...
[3/6] Detecting anomalies...
[4/6] Prioritizing anomalies by impact...
[5/6] Generating AI-powered analysis...
[6/6] Processing alerts...

✓ Monitoring completed successfully
```

### Step 7: Run Unit Tests

```bash
cd ..
pytest tests/ -v
```

---

## Running the System

### Method 1: Manual Execution

#### Single Monitoring Cycle

```bash
cd src
python main.py --once
```

#### Continuous Monitoring

```bash
python main.py
```

Press `Ctrl+C` to stop.

#### Custom Interval

```bash
python main.py --interval 600  # Run every 10 minutes
```

### Method 2: Systemd Service (Linux)

Create systemd service file:

```bash
sudo nano /etc/systemd/system/oracle-monitor.service
```

Service configuration:

```ini
[Unit]
Description=Oracle Performance Monitoring System
After=network.target

[Service]
Type=simple
User=oracle
Group=oracle
WorkingDirectory=/opt/oracle_monitor/src
Environment="PATH=/opt/oracle_monitor/venv/bin"
ExecStart=/opt/oracle_monitor/venv/bin/python /opt/oracle_monitor/src/main.py
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

Enable and start service:

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable oracle-monitor

# Start service
sudo systemctl start oracle-monitor

# Check status
sudo systemctl status oracle-monitor

# View logs
sudo journalctl -u oracle-monitor -f
```

### Method 3: Cron Job

Add to crontab:

```bash
crontab -e
```

Run every 5 minutes:

```cron
*/5 * * * * cd /opt/oracle_monitor/src && /opt/oracle_monitor/venv/bin/python main.py --once >> /opt/oracle_monitor/logs/cron.log 2>&1
```

### Method 4: Docker Container

Create Dockerfile:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "src/main.py"]
```

Build and run:

```bash
docker build -t oracle-monitor .
docker run -d --name oracle-monitor --env-file .env oracle-monitor
```

---

## Monitoring and Maintenance

### Log Management

#### View Logs

```bash
# Real-time log viewing
tail -f logs/oracle_monitor.log

# View last 100 lines
tail -n 100 logs/oracle_monitor.log

# Search for errors
grep ERROR logs/oracle_monitor.log
```

#### Log Rotation

Create logrotate configuration:

```bash
sudo nano /etc/logrotate.d/oracle-monitor
```

Configuration:

```
/opt/oracle_monitor/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 oracle oracle
}
```

### Health Checks

Create health check script:

```bash
#!/bin/bash
# health_check.sh

cd /opt/oracle_monitor/src
python -c "
from db_connection import OracleConnection
try:
    with OracleConnection() as db:
        if db.is_connected():
            print('HEALTHY')
            exit(0)
except:
    pass
print('UNHEALTHY')
exit(1)
"
```

### Performance Monitoring

Monitor system resource usage:

```bash
# Check CPU and memory usage
ps aux | grep python

# Monitor disk usage
df -h /opt/oracle_monitor

# Check log file sizes
du -sh logs/*
```

### Database Maintenance

#### Clean Old Baseline Data

```bash
# Remove old baseline storage (keeps last 30 days)
find logs/baseline_storage.json -mtime +30 -delete
```

#### Backup Configuration

```bash
# Backup configuration and data
tar -czf oracle_monitor_backup_$(date +%Y%m%d).tar.gz \
    .env logs/baseline_storage.json logs/anomaly_history.json
```

---

## Troubleshooting

### Issue: "Database connection not available"

**Symptoms:**
- Monitoring fails to start
- "Failed to connect to Oracle database" error

**Solutions:**

1. **Check database connectivity:**
   ```bash
   sqlplus ${ORACLE_USER}/${ORACLE_PASSWORD}@${ORACLE_SERVICE}
   ```

2. **Verify Oracle listener:**
   ```bash
   lsnrctl status
   ```

3. **Check firewall:**
   ```bash
   telnet ${ORACLE_HOST} 1521
   ```

4. **Verify credentials in `.env`**

5. **Check Oracle client installation:**
   ```bash
   python -c "import oracledb; print(oracledb.version)"
   ```

### Issue: "Email alerts not sending"

**Symptoms:**
- Monitoring runs but no emails received
- SMTP connection errors in logs

**Solutions:**

1. **Test SMTP connectivity:**
   ```bash
   telnet smtp.gmail.com 587
   ```

2. **Verify SMTP credentials**

3. **For Gmail, use App Password (not regular password)**

4. **Check firewall allows outbound SMTP**

5. **Test email manually:**
   ```bash
   python alert_manager.py
   ```

### Issue: "Gemini API errors"

**Symptoms:**
- "Failed to initialize AI reasoning" error
- AI analysis not generated

**Solutions:**

1. **Verify API key:**
   ```bash
   curl -H "Content-Type: application/json" \
        -H "x-goog-api-key: ${GEMINI_API_KEY}" \
        https://generativelanguage.googleapis.com/v1/models
   ```

2. **Check API quota/rate limits**

3. **Verify internet connectivity**

4. **Try different Gemini model in config**

### Issue: "Permission denied on Oracle views"

**Symptoms:**
- "ORA-00942: table or view does not exist"
- "ORA-01031: insufficient privileges"

**Solutions:**

1. **Re-run permission grants** (see [Database Permissions](#database-permissions))

2. **Verify user has required grants:**
   ```sql
   SELECT * FROM user_tab_privs WHERE grantee = 'MONITORING_USER';
   ```

3. **Try granting SELECT ANY DICTIONARY:**
   ```sql
   GRANT SELECT ANY DICTIONARY TO monitoring_user;
   ```

### Issue: "High memory usage"

**Symptoms:**
- Python process using excessive memory
- System slowdown

**Solutions:**

1. **Reduce baseline window size in `anomaly_detector.py`:**
   ```python
   DEFAULT_WINDOW_SIZE = 50  # Instead of 100
   ```

2. **Increase monitoring interval:**
   ```ini
   MONITORING_INTERVAL_SECONDS=600  # 10 minutes instead of 5
   ```

3. **Clean old log files regularly**

### Issue: "Monitoring cycle takes too long"

**Symptoms:**
- Cycle duration > interval time
- Backlog of monitoring cycles

**Solutions:**

1. **Increase monitoring interval**

2. **Optimize queries** (add indexes if needed)

3. **Run monitors in parallel** (future enhancement)

4. **Reduce AI analysis frequency** (only for critical issues)

---

## Additional Resources

- **Oracle Documentation:** https://docs.oracle.com/
- **Python oracledb:** https://python-oracledb.readthedocs.io/
- **Google Gemini API:** https://ai.google.dev/docs
- **LangChain:** https://python.langchain.com/docs/

## Support

For issues or questions:
1. Check logs in `logs/oracle_monitor.log`
2. Review this deployment guide
3. Run individual module tests
4. Contact DBA team

---

**Deployment Guide Version:** 1.0
**Last Updated:** December 12, 2025
