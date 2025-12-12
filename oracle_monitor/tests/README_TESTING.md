# Testing Guide for Oracle Performance Monitoring System

## Overview

This directory contains comprehensive tests for all modules in the Oracle Performance Monitoring System.

## Test Structure

```
tests/
├── __init__.py
├── test_config.py              # Configuration module tests
├── test_db_connection.py       # Database connection tests
├── test_anomaly_detector.py    # Anomaly detection tests
└── README_TESTING.md           # This file
```

## Prerequisites

1. **Install Testing Dependencies:**
   ```bash
   pip install pytest pytest-mock
   ```

2. **Set Up Environment Variables:**
   - Copy `.env.example` to `.env`
   - Fill in Oracle database credentials
   - Fill in SMTP and Gemini API credentials

## Running Tests

### Run All Tests
```bash
# From project root
cd /workspace/oracle_monitor
pytest tests/ -v
```

### Run Specific Test File
```bash
pytest tests/test_config.py -v
pytest tests/test_anomaly_detector.py -v
```

### Run Specific Test Class or Method
```bash
pytest tests/test_config.py::TestConfig::test_validation -v
```

### Run Tests with Coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

## Test Categories

### 1. Configuration Tests (`test_config.py`)

**Purpose:** Verify configuration loading and validation

**Test Cases:**
- Configuration defaults are loaded correctly
- DSN string generation works
- Connection parameters are formatted properly
- Sensitive data is masked in display
- Configuration validation detects missing parameters

**Run:**
```bash
pytest tests/test_config.py -v
```

**Expected Output:**
```
test_config.py::TestConfig::test_config_loads_defaults PASSED
test_config.py::TestConfig::test_get_oracle_dsn PASSED
test_config.py::TestConfig::test_get_connection_params PASSED
test_config.py::TestConfig::test_display_config_masks_sensitive PASSED
test_config.py::TestConfig::test_validation PASSED
```

### 2. Database Connection Tests (`test_db_connection.py`)

**Purpose:** Verify database connectivity and query execution

**Prerequisites:** 
- Oracle database must be accessible
- Valid credentials in `.env`

**Test Cases:**
- Connection establishment
- Connection health check
- Simple query execution
- Parameterized query execution
- Unsafe query blocking
- Connection information retrieval
- Context manager functionality

**Run:**
```bash
pytest tests/test_db_connection.py -v
```

**Note:** These tests will be skipped if database connection fails.

### 3. Anomaly Detection Tests (`test_anomaly_detector.py`)

**Purpose:** Verify statistical anomaly detection logic

**Test Cases:**
- Detector initialization
- Metric sample addition
- Baseline statistics calculation
- Z-score calculation
- Anomaly detection logic
- Severity assessment
- Anomaly recording
- Anomaly prioritization

**Run:**
```bash
pytest tests/test_anomaly_detector.py -v
```

## Manual Testing

### Test Individual Modules

Each module has a `__main__` block for standalone testing:

#### 1. Test Configuration
```bash
cd src
python config.py
```

**Expected Output:**
- Configuration validation status
- Display of current configuration (with masked sensitive data)

#### 2. Test Database Connection
```bash
cd src
python db_connection.py
```

**Expected Output:**
- Connection establishment confirmation
- Database instance information
- Active session count
- Query validation test results

#### 3. Test Blocked Sessions Monitor
```bash
cd src
python blocked_sessions.py
```

**Expected Output:**
- Number of blocked sessions found
- Summary statistics (critical, warning, info counts)
- Details of blocked sessions (if any)

#### 4. Test Tablespace Monitor
```bash
cd src
python tablespace_monitor.py
```

**Expected Output:**
- Total number of tablespaces
- Usage statistics for each tablespace
- Critical/warning tablespaces (if any)
- Overall usage percentage

#### 5. Test Connection Monitor
```bash
cd src
python connection_monitor.py
```

**Expected Output:**
- Total session count
- Active vs inactive breakdown
- Connection usage percentage
- Top users and programs
- Long-running and idle sessions

#### 6. Test Anomaly Detector
```bash
cd src
python anomaly_detector.py
```

**Expected Output:**
- Baseline calculation demonstration
- Anomaly detection test results
- Z-score calculations

#### 7. Test AI Reasoning (requires Gemini API key)
```bash
cd src
python ai_reasoning.py
```

**Expected Output:**
- AI-generated explanation for sample anomaly
- Remediation steps generation

#### 8. Test Alert Manager (requires SMTP configuration)
```bash
cd src
python alert_manager.py
```

**Expected Output:**
- Test email sent confirmation
- Email delivery status

### Test Complete System

#### Run Single Monitoring Cycle
```bash
cd src
python main.py --once --test
```

**Expected Output:**
- Component initialization status
- Metrics collection from all monitors
- Anomaly detection results
- AI analysis generation
- Alert processing (in test mode, no emails sent)
- Cycle completion summary

**Flags:**
- `--once`: Run single cycle and exit
- `--test`: Test mode (no alerts sent)

## Integration Testing

### Full System Test with Database

1. **Ensure Oracle database is running and accessible**

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with actual values
   ```

3. **Run complete monitoring cycle:**
   ```bash
   cd src
   python main.py --once
   ```

4. **Verify:**
   - All monitors collect data successfully
   - Anomalies are detected (if present)
   - AI analysis is generated
   - Email alert is sent (check inbox)

### Test Alert Email

```bash
cd src
python alert_manager.py
```

Check email inbox at configured address for test email.

## Troubleshooting

### Database Connection Failures

**Symptom:** Tests fail with "Database connection not available"

**Solutions:**
1. Verify Oracle database is running
2. Check credentials in `.env` file
3. Test connection manually:
   ```bash
   sqlplus ${ORACLE_USER}/${ORACLE_PASSWORD}@${ORACLE_SERVICE}
   ```
4. Check network connectivity to database host
5. Verify Oracle listener is running

### Import Errors

**Symptom:** ModuleNotFoundError for project modules

**Solution:**
- Ensure you're running tests from project root
- Check Python path includes `src` directory
- Install all dependencies: `pip install -r requirements.txt`

### AI Reasoning Tests Fail

**Symptom:** Gemini API errors

**Solutions:**
1. Verify `GEMINI_API_KEY` in `.env`
2. Check API key is valid and active
3. Verify internet connectivity
4. Check API quota/rate limits

### Email Tests Fail

**Symptom:** SMTP connection errors

**Solutions:**
1. Verify SMTP credentials in `.env`
2. For Gmail: enable "App Passwords"
3. Check SMTP server and port
4. Verify firewall allows SMTP traffic

## Test Data Requirements

### For Database Tests:

- Oracle database with accessible system views:
  - `v$session`
  - `v$lock`
  - `v$sql`
  - `dba_data_files`
  - `dba_free_space`
  - `dba_tablespaces`
  - `dba_segments`

### For Anomaly Detection Tests:

- No external dependencies
- Tests use synthetic data

## Continuous Integration

To set up automated testing:

1. **GitHub Actions example:**
   ```yaml
   name: Tests
   on: [push, pull_request]
   jobs:
     test:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v2
         - uses: actions/setup-python@v2
           with:
             python-version: '3.9'
         - run: pip install -r requirements.txt
         - run: pytest tests/ --skip-db
   ```

2. **Use `--skip-db` flag to skip database-dependent tests in CI**

## Test Coverage Goals

- **Configuration:** 100%
- **Database Connection:** 90%+ (excluding Oracle-specific edge cases)
- **Monitors:** 85%+
- **Anomaly Detection:** 95%+
- **AI Reasoning:** 70%+ (AI responses are non-deterministic)
- **Alert Manager:** 80%+

## Contributing Tests

When adding new features:

1. Write unit tests first (TDD approach)
2. Ensure test coverage > 80%
3. Add integration tests for end-to-end flows
4. Update this README with new test documentation
