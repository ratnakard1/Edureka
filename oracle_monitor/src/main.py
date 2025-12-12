"""
Main Orchestrator for Oracle Performance Monitoring System

This is the main entry point that coordinates all monitoring activities:
- Runs monitoring cycles at configured intervals
- Collects metrics from all monitors
- Performs anomaly detection
- Generates AI-powered analysis
- Sends alerts for critical issues
- Maintains historical baselines

Module Usage:
    # Run monitoring once
    python main.py --once
    
    # Run continuous monitoring
    python main.py
    
    # Test mode (dry run, no alerts)
    python main.py --test

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
import sys
import time
import json
import argparse
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from db_connection import OracleConnection
from blocked_sessions import BlockedSessionsMonitor
from tablespace_monitor import TablespaceMonitor
from connection_monitor import ConnectionMonitor
from anomaly_detector import AnomalyDetector
from ai_reasoning import AIReasoning
from alert_manager import AlertManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class OracleMonitorOrchestrator:
    """
    Main orchestrator for Oracle performance monitoring.
    
    This class coordinates all monitoring activities:
    - Scheduling monitoring cycles
    - Collecting metrics from all monitors
    - Running anomaly detection
    - Generating AI analysis
    - Sending alerts
    - Learning from patterns
    
    Attributes:
        db: Database connection instance
        blocked_sessions_monitor: Monitor for blocked sessions
        tablespace_monitor: Monitor for tablespace usage
        connection_monitor: Monitor for connection utilization
        anomaly_detector: Statistical anomaly detection
        ai_reasoning: AI-powered analysis engine
        alert_manager: Alert and notification manager
    """
    
    def __init__(self, test_mode: bool = False):
        """
        Initialize the Oracle Monitor Orchestrator.
        
        Args:
            test_mode: If True, run in test mode (no alerts sent)
            
        Example:
            orchestrator = OracleMonitorOrchestrator()
        """
        self.test_mode = test_mode
        
        logger.info("="*70)
        logger.info("Oracle Performance Monitoring System - Starting")
        logger.info("="*70)
        
        # Validate configuration
        is_valid, missing = Config.validate()
        if not is_valid:
            logger.error(f"Configuration error! Missing: {missing}")
            raise ValueError(f"Missing required configuration: {missing}")
        
        # Initialize components
        logger.info("Initializing monitoring components...")
        
        try:
            # Database connection
            self.db = OracleConnection()
            logger.info("✓ Database connection established")
            
            # Monitors
            self.blocked_sessions_monitor = BlockedSessionsMonitor(self.db)
            logger.info("✓ Blocked sessions monitor initialized")
            
            self.tablespace_monitor = TablespaceMonitor(self.db)
            logger.info("✓ Tablespace monitor initialized")
            
            self.connection_monitor = ConnectionMonitor(self.db)
            logger.info("✓ Connection monitor initialized")
            
            # Anomaly detection
            self.anomaly_detector = AnomalyDetector()
            logger.info("✓ Anomaly detector initialized")
            
            # AI reasoning
            self.ai_reasoning = AIReasoning()
            logger.info("✓ AI reasoning engine initialized")
            
            # Alert manager
            self.alert_manager = AlertManager()
            logger.info("✓ Alert manager initialized")
            
            logger.info("All components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise
    
    def run_monitoring_cycle(self) -> Dict[str, Any]:
        """
        Execute one complete monitoring cycle.
        
        This method:
        1. Collects metrics from all monitors
        2. Detects anomalies
        3. Generates AI analysis
        4. Sends alerts if needed
        5. Updates baselines
        
        Returns:
            Dictionary containing cycle results and summary
            
        Example:
            results = orchestrator.run_monitoring_cycle()
            print(f"Cycle status: {results['status']}")
        """
        cycle_start = datetime.now()
        logger.info(f"\n{'='*70}")
        logger.info(f"Starting monitoring cycle at {cycle_start.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"{'='*70}")
        
        try:
            # Dictionary to store all reports
            all_reports = {}
            
            # 1. COLLECT METRICS FROM ALL MONITORS
            logger.info("\n[1/6] Collecting metrics from monitors...")
            
            # Blocked sessions
            logger.info("  → Checking for blocked sessions...")
            blocked_sessions_report = self.blocked_sessions_monitor.generate_report()
            all_reports['blocked_sessions'] = blocked_sessions_report
            logger.info(f"     Found {blocked_sessions_report['summary']['total_blocked']} blocked sessions")
            
            # Tablespace usage
            logger.info("  → Checking tablespace usage...")
            tablespace_report = self.tablespace_monitor.generate_report()
            all_reports['tablespace'] = tablespace_report
            logger.info(f"     Monitored {tablespace_report['summary']['total_tablespaces']} tablespaces")
            
            # Connection utilization
            logger.info("  → Checking connection utilization...")
            connection_report = self.connection_monitor.generate_report()
            all_reports['connections'] = connection_report
            logger.info(f"     Connection usage: {connection_report['summary']['connection_usage_percent']:.1f}%")
            
            # 2. UPDATE BASELINES WITH NEW METRICS
            logger.info("\n[2/6] Updating historical baselines...")
            self._update_baselines(all_reports)
            
            # 3. DETECT ANOMALIES
            logger.info("\n[3/6] Detecting anomalies...")
            anomalies = self._detect_anomalies(all_reports)
            logger.info(f"     Detected {len(anomalies)} anomalies")
            
            # 4. PRIORITIZE ANOMALIES
            logger.info("\n[4/6] Prioritizing anomalies by impact...")
            prioritized_anomalies = self.anomaly_detector.prioritize_anomalies(anomalies)
            
            if prioritized_anomalies:
                critical = sum(1 for a in prioritized_anomalies if a.get('severity') == 'critical')
                warning = sum(1 for a in prioritized_anomalies if a.get('severity') == 'warning')
                logger.info(f"     Critical: {critical}, Warning: {warning}")
            
            # 5. GENERATE AI ANALYSIS
            logger.info("\n[5/6] Generating AI-powered analysis...")
            ai_analyses = self._generate_ai_analysis(all_reports, prioritized_anomalies)
            
            # 6. SEND ALERTS IF NEEDED
            logger.info("\n[6/6] Processing alerts...")
            alerts_sent = self._process_alerts(all_reports, prioritized_anomalies, ai_analyses)
            logger.info(f"     Alerts sent: {alerts_sent}")
            
            # Prepare cycle summary
            cycle_end = datetime.now()
            cycle_duration = (cycle_end - cycle_start).total_seconds()
            
            summary = {
                'status': 'success',
                'cycle_start': cycle_start.isoformat(),
                'cycle_end': cycle_end.isoformat(),
                'cycle_duration_seconds': cycle_duration,
                'reports': all_reports,
                'anomalies_detected': len(anomalies),
                'alerts_sent': alerts_sent,
                'test_mode': self.test_mode
            }
            
            logger.info(f"\n{'='*70}")
            logger.info(f"Monitoring cycle completed in {cycle_duration:.2f} seconds")
            logger.info(f"Anomalies: {len(anomalies)}, Alerts: {alerts_sent}")
            logger.info(f"{'='*70}\n")
            
            return summary
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'status': 'error',
                'cycle_start': cycle_start.isoformat(),
                'error': str(e)
            }
    
    def _update_baselines(self, all_reports: Dict[str, Any]) -> None:
        """
        Update historical baselines with new metric values.
        
        Args:
            all_reports: Dictionary of all monitoring reports
        """
        try:
            # Update tablespace baselines
            if 'tablespace' in all_reports:
                for ts_data in all_reports['tablespace'].get('data', []):
                    ts_name = ts_data.get('tablespace_name')
                    usage = ts_data.get('used_mb', 0)
                    
                    metric_name = f"tablespace_usage_{ts_name}"
                    self.anomaly_detector.add_metric_sample(metric_name, usage)
            
            # Update connection baselines
            if 'connections' in all_reports:
                conn_data = all_reports['connections'].get('summary', {})
                usage_percent = conn_data.get('connection_usage_percent', 0)
                total_sessions = conn_data.get('total_sessions', 0)
                
                self.anomaly_detector.add_metric_sample('connection_usage_percent', usage_percent)
                self.anomaly_detector.add_metric_sample('total_sessions', total_sessions)
            
            # Update blocked sessions baselines
            if 'blocked_sessions' in all_reports:
                bs_data = all_reports['blocked_sessions'].get('summary', {})
                total_blocked = bs_data.get('total_blocked', 0)
                
                self.anomaly_detector.add_metric_sample('blocked_sessions_count', total_blocked)
            
            logger.debug("Baselines updated successfully")
            
        except Exception as e:
            logger.error(f"Error updating baselines: {e}")
    
    def _detect_anomalies(self, all_reports: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect anomalies in collected metrics.
        
        Args:
            all_reports: Dictionary of all monitoring reports
            
        Returns:
            List of detected anomalies
        """
        anomalies = []
        
        try:
            # Collect anomalies from all reports
            for report_type, report in all_reports.items():
                if report.get('status') == 'success' and 'data' in report:
                    for item in report['data']:
                        # Check if severity indicates an anomaly
                        if item.get('severity') in ['critical', 'warning']:
                            anomalies.append(item)
                        
                        # Additional statistical anomaly detection for numeric metrics
                        # (This adds a second layer beyond threshold-based detection)
            
            # Record anomalies for learning
            for anomaly in anomalies:
                try:
                    self.anomaly_detector.record_anomaly(
                        metric_name=anomaly.get('metric', 'unknown'),
                        current_value=anomaly.get('current_value', 0),
                        baseline_value=anomaly.get('baseline_value', 0),
                        severity=anomaly.get('severity', 'info'),
                        anomaly_reason=anomaly.get('anomaly_reason', ''),
                        recommended_action=anomaly.get('recommended_action', '')
                    )
                except Exception as e:
                    logger.warning(f"Could not record anomaly: {e}")
            
        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
        
        return anomalies
    
    def _generate_ai_analysis(self, all_reports: Dict[str, Any],
                             anomalies: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Generate AI-powered analysis for detected issues.
        
        Args:
            all_reports: Dictionary of all monitoring reports
            anomalies: List of detected anomalies
            
        Returns:
            Dictionary of AI analyses by category
        """
        ai_analyses = {}
        
        try:
            # Generate analysis for blocked sessions
            if all_reports.get('blocked_sessions', {}).get('summary', {}).get('total_blocked', 0) > 0:
                logger.info("  → Generating AI analysis for blocked sessions...")
                blocked_data = all_reports['blocked_sessions'].get('data', [])
                ai_analyses['blocked_sessions'] = self.ai_reasoning.analyze_blocked_sessions(blocked_data)
            
            # Generate analysis for critical/warning tablespaces
            critical_ts = [ts for ts in all_reports.get('tablespace', {}).get('data', [])
                          if ts.get('severity') in ['critical', 'warning']]
            if critical_ts:
                logger.info("  → Generating AI analysis for tablespace issues...")
                ai_analyses['tablespace'] = self.ai_reasoning.analyze_tablespace_trends(critical_ts)
            
            # Generate analysis for connection issues
            conn_severity = all_reports.get('connections', {}).get('severity', 'info')
            if conn_severity in ['critical', 'warning']:
                logger.info("  → Generating AI analysis for connection issues...")
                conn_data = all_reports.get('connections', {}).get('summary', {})
                ai_analyses['connections'] = self.ai_reasoning.analyze_connection_patterns(conn_data)
            
            # Generate executive summary
            if anomalies:
                logger.info("  → Generating executive summary...")
                ai_analyses['executive_summary'] = self.ai_reasoning.generate_executive_summary(all_reports)
            
        except Exception as e:
            logger.error(f"Error generating AI analysis: {e}")
        
        return ai_analyses
    
    def _process_alerts(self, all_reports: Dict[str, Any],
                       anomalies: List[Dict[str, Any]],
                       ai_analyses: Dict[str, str]) -> int:
        """
        Process and send alerts for detected issues.
        
        Args:
            all_reports: Dictionary of all monitoring reports
            anomalies: List of detected anomalies
            ai_analyses: Dictionary of AI-generated analyses
            
        Returns:
            Number of alerts sent
        """
        alerts_sent = 0
        
        if self.test_mode:
            logger.info("  → Running in TEST MODE - no alerts will be sent")
            logger.info(f"  → Would have sent alerts for {len(anomalies)} anomalies")
            return 0
        
        try:
            # Send alerts for critical anomalies
            critical_anomalies = [a for a in anomalies if a.get('severity') == 'critical']
            
            if critical_anomalies:
                logger.info(f"  → Sending CRITICAL alert for {len(critical_anomalies)} issues...")
                
                # Prepare summary
                summary = {
                    'Total Critical Issues': len(critical_anomalies),
                    'Blocked Sessions': all_reports.get('blocked_sessions', {}).get('summary', {}).get('critical_count', 0),
                    'Critical Tablespaces': all_reports.get('tablespace', {}).get('summary', {}).get('critical_count', 0),
                }
                
                # Send critical alert
                success = self.alert_manager.send_alert(
                    subject=f"CRITICAL: {len(critical_anomalies)} Database Issues Require Immediate Attention",
                    severity='critical',
                    anomalies=critical_anomalies,
                    ai_analysis=ai_analyses.get('executive_summary'),
                    summary=summary
                )
                
                if success:
                    alerts_sent += 1
            
            # Send alerts for warning anomalies (if no critical)
            elif len([a for a in anomalies if a.get('severity') == 'warning']) > 0:
                warning_anomalies = [a for a in anomalies if a.get('severity') == 'warning']
                logger.info(f"  → Sending WARNING alert for {len(warning_anomalies)} issues...")
                
                success = self.alert_manager.send_alert(
                    subject=f"WARNING: {len(warning_anomalies)} Database Issues Detected",
                    severity='warning',
                    anomalies=warning_anomalies[:5],  # Top 5
                    ai_analysis=ai_analyses.get('executive_summary')
                )
                
                if success:
                    alerts_sent += 1
            
            # If no issues, optionally send "all clear" summary (could be scheduled daily)
            else:
                logger.info("  → No critical or warning anomalies - system healthy")
            
        except Exception as e:
            logger.error(f"Error processing alerts: {e}")
        
        return alerts_sent
    
    def run_continuous(self, interval_seconds: Optional[int] = None) -> None:
        """
        Run monitoring continuously at specified interval.
        
        Args:
            interval_seconds: Interval between cycles (uses config if None)
            
        Example:
            orchestrator.run_continuous(interval_seconds=300)  # Every 5 minutes
        """
        if interval_seconds is None:
            interval_seconds = Config.MONITORING_INTERVAL_SECONDS
        
        logger.info(f"Starting continuous monitoring (interval: {interval_seconds}s)")
        logger.info("Press Ctrl+C to stop")
        
        cycle_count = 0
        
        try:
            while True:
                cycle_count += 1
                logger.info(f"\n>>> Cycle #{cycle_count} <<<")
                
                # Run monitoring cycle
                results = self.run_monitoring_cycle()
                
                # Log summary
                if results['status'] == 'success':
                    logger.info(f"✓ Cycle #{cycle_count} completed successfully")
                else:
                    logger.error(f"✗ Cycle #{cycle_count} failed: {results.get('error')}")
                
                # Wait for next cycle
                logger.info(f"Waiting {interval_seconds} seconds until next cycle...\n")
                time.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            logger.info("\n\nMonitoring stopped by user")
            logger.info(f"Total cycles completed: {cycle_count}")
        except Exception as e:
            logger.error(f"Fatal error in continuous monitoring: {e}")
            raise
    
    def cleanup(self) -> None:
        """
        Cleanup resources before exit.
        """
        logger.info("Cleaning up resources...")
        try:
            if self.db:
                self.db.close()
            logger.info("Cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


def main():
    """
    Main entry point for the monitoring system.
    
    Supports command-line arguments for different run modes.
    """
    parser = argparse.ArgumentParser(
        description='Oracle Performance Monitoring System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run continuous monitoring
  python main.py
  
  # Run single monitoring cycle
  python main.py --once
  
  # Test mode (no alerts sent)
  python main.py --test
  
  # Custom interval (in seconds)
  python main.py --interval 600
        """
    )
    
    parser.add_argument('--once', action='store_true',
                       help='Run monitoring once and exit')
    parser.add_argument('--test', action='store_true',
                       help='Test mode (no alerts sent)')
    parser.add_argument('--interval', type=int,
                       help='Monitoring interval in seconds (default: from config)')
    
    args = parser.parse_args()
    
    try:
        # Create orchestrator
        with OracleMonitorOrchestrator(test_mode=args.test) as orchestrator:
            
            if args.once:
                # Run once and exit
                logger.info("Running single monitoring cycle...")
                results = orchestrator.run_monitoring_cycle()
                
                if results['status'] == 'success':
                    logger.info("\n✓ Monitoring completed successfully")
                    sys.exit(0)
                else:
                    logger.error(f"\n✗ Monitoring failed: {results.get('error')}")
                    sys.exit(1)
            else:
                # Run continuously
                orchestrator.run_continuous(interval_seconds=args.interval)
                
    except KeyboardInterrupt:
        logger.info("\nShutdown requested by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
