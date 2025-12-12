"""
Alert Manager Module for Oracle Performance Monitoring System

This module handles alerting and notifications:
- Email notifications for critical issues
- Alert formatting and templating
- Alert throttling to prevent spam
- Multi-severity alert handling
- HTML and plain text email support

Module Usage:
    from alert_manager import AlertManager
    
    alert_mgr = AlertManager()
    
    # Send alert
    alert_mgr.send_alert(
        subject='Critical: Tablespace USERS at 95%',
        severity='critical',
        anomalies=[...],
        ai_analysis='...'
    )

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from config import Config

# Configure logging
logger = logging.getLogger(__name__)


class AlertManager:
    """
    Manager for sending alerts and notifications.
    
    This class handles email notifications for database anomalies
    with features like:
    - Multi-severity alert handling
    - HTML formatted emails
    - Alert throttling to prevent spam
    - Alert history tracking
    
    Attributes:
        smtp_config: SMTP server configuration
        alert_history: History of sent alerts for throttling
    """
    
    # Alert throttling configuration (minutes)
    THROTTLE_PERIODS = {
        'critical': 15,   # Send critical alerts max every 15 mins
        'warning': 60,    # Send warning alerts max every 60 mins
        'info': 180       # Send info alerts max every 3 hours
    }
    
    def __init__(self):
        """
        Initialize Alert Manager with SMTP configuration.
        
        Example:
            alert_mgr = AlertManager()
        """
        self.smtp_config = {
            'host': Config.SMTP_HOST,
            'port': Config.SMTP_PORT,
            'username': Config.SMTP_USERNAME,
            'password': Config.SMTP_PASSWORD,
            'from_email': Config.SMTP_USERNAME,
            'to_email': Config.ALERT_EMAIL
        }
        
        # Track sent alerts for throttling
        # Format: {alert_key: last_sent_timestamp}
        self.alert_history: Dict[str, datetime] = {}
        
        logger.info(f"Initialized AlertManager (recipient: {Config.ALERT_EMAIL})")
    
    def should_send_alert(self, alert_key: str, severity: str) -> bool:
        """
        Check if alert should be sent based on throttling rules.
        
        Args:
            alert_key: Unique identifier for the alert type
            severity: Severity level ('critical', 'warning', 'info')
            
        Returns:
            bool: True if alert should be sent
            
        Example:
            if alert_mgr.should_send_alert('tablespace_USERS_high', 'warning'):
                alert_mgr.send_alert(...)
        """
        # Always send critical alerts on first occurrence
        if alert_key not in self.alert_history:
            return True
        
        # Check throttling period
        last_sent = self.alert_history[alert_key]
        throttle_minutes = self.THROTTLE_PERIODS.get(severity, 60)
        time_since_last = datetime.now() - last_sent
        
        should_send = time_since_last.total_seconds() / 60 >= throttle_minutes
        
        if not should_send:
            logger.debug(f"Alert throttled: {alert_key} (sent {time_since_last.total_seconds()/60:.1f} mins ago)")
        
        return should_send
    
    def _format_html_email(self, subject: str, severity: str,
                          anomalies: List[Dict[str, Any]],
                          ai_analysis: Optional[str] = None,
                          summary: Optional[Dict[str, Any]] = None) -> str:
        """
        Format email content as HTML.
        
        Args:
            subject: Email subject
            severity: Overall severity level
            anomalies: List of anomaly records
            ai_analysis: Optional AI-generated analysis
            summary: Optional summary statistics
            
        Returns:
            str: HTML formatted email content
        """
        # Severity color mapping
        severity_colors = {
            'critical': '#dc3545',
            'warning': '#ffc107',
            'info': '#17a2b8'
        }
        
        severity_color = severity_colors.get(severity, '#6c757d')
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .header {{ background-color: {severity_color}; color: white; padding: 20px; border-radius: 5px; }}
        .severity-badge {{ display: inline-block; padding: 5px 10px; border-radius: 3px; 
                          background-color: {severity_color}; color: white; font-weight: bold; }}
        .anomaly-box {{ background-color: #f8f9fa; border-left: 4px solid {severity_color}; 
                       padding: 15px; margin: 10px 0; border-radius: 3px; }}
        .metric-name {{ font-weight: bold; color: {severity_color}; font-size: 16px; }}
        .details {{ margin-top: 10px; }}
        .details-row {{ margin: 5px 0; }}
        .label {{ font-weight: bold; color: #555; }}
        .ai-analysis {{ background-color: #e7f3ff; border-left: 4px solid #0066cc; 
                       padding: 15px; margin: 20px 0; border-radius: 3px; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; 
                  font-size: 12px; color: #777; }}
        .command {{ background-color: #f4f4f4; padding: 10px; border-radius: 3px; 
                   font-family: monospace; margin: 10px 0; }}
        .summary-box {{ background-color: #fff3cd; border: 1px solid #ffc107; 
                       padding: 15px; margin: 15px 0; border-radius: 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🚨 Oracle Database Alert</h2>
        <p>{subject}</p>
        <span class="severity-badge">{severity.upper()}</span>
    </div>
    
    <div style="padding: 20px;">
        <p><strong>Timestamp:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>Database:</strong> {Config.ORACLE_SERVICE}</p>
"""
        
        # Add summary if provided
        if summary:
            html += f"""
        <div class="summary-box">
            <h3>📊 Summary</h3>
"""
            for key, value in summary.items():
                html += f"            <div class='details-row'><span class='label'>{key}:</span> {value}</div>\n"
            html += "        </div>\n"
        
        # Add anomalies
        html += f"""
        <h3>⚠️  Detected Anomalies ({len(anomalies)})</h3>
"""
        
        for i, anomaly in enumerate(anomalies, 1):
            metric = anomaly.get('metric', 'Unknown')
            current = anomaly.get('current_value', 'N/A')
            baseline = anomaly.get('baseline_value', 'N/A')
            reason = anomaly.get('anomaly_reason', '')
            action = anomaly.get('recommended_action', '')
            
            html += f"""
        <div class="anomaly-box">
            <div class="metric-name">#{i} {metric}</div>
            <div class="details">
                <div class="details-row"><span class="label">Current Value:</span> {current}</div>
                <div class="details-row"><span class="label">Baseline Value:</span> {baseline}</div>
                <div class="details-row"><span class="label">Reason:</span> {reason}</div>
                <div class="details-row">
                    <span class="label">Recommended Action:</span><br>
                    <div class="command">{action}</div>
                </div>
"""
            
            # Add additional context if available
            for key, value in anomaly.items():
                if key not in ['metric', 'current_value', 'baseline_value', 
                              'anomaly_reason', 'recommended_action', 'severity']:
                    if value and str(value) not in ['None', '']:
                        html += f"                <div class='details-row'><span class='label'>{key}:</span> {value}</div>\n"
            
            html += """
            </div>
        </div>
"""
        
        # Add AI analysis if provided
        if ai_analysis:
            html += f"""
        <div class="ai-analysis">
            <h3>🤖 AI Analysis</h3>
            <div style="white-space: pre-wrap;">{ai_analysis}</div>
        </div>
"""
        
        # Footer
        html += f"""
        <div class="footer">
            <p>This is an automated alert from the Oracle Performance Monitoring System.</p>
            <p>For questions or issues, please contact the DBA team.</p>
            <p><em>Alert ID: {datetime.now().strftime('%Y%m%d-%H%M%S')}</em></p>
        </div>
    </div>
</body>
</html>
"""
        
        return html
    
    def _format_plain_text_email(self, subject: str, severity: str,
                                 anomalies: List[Dict[str, Any]],
                                 ai_analysis: Optional[str] = None,
                                 summary: Optional[Dict[str, Any]] = None) -> str:
        """
        Format email content as plain text.
        
        Args:
            subject: Email subject
            severity: Overall severity level
            anomalies: List of anomaly records
            ai_analysis: Optional AI-generated analysis
            summary: Optional summary statistics
            
        Returns:
            str: Plain text formatted email content
        """
        text = f"""
{'='*70}
ORACLE DATABASE ALERT
{'='*70}

{subject}
Severity: {severity.upper()}

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Database: {Config.ORACLE_SERVICE}

"""
        
        # Add summary
        if summary:
            text += "\n" + "="*70 + "\n"
            text += "SUMMARY\n"
            text += "="*70 + "\n"
            for key, value in summary.items():
                text += f"{key}: {value}\n"
        
        # Add anomalies
        text += "\n" + "="*70 + "\n"
        text += f"DETECTED ANOMALIES ({len(anomalies)})\n"
        text += "="*70 + "\n"
        
        for i, anomaly in enumerate(anomalies, 1):
            text += f"\n#{i} {anomaly.get('metric', 'Unknown')}\n"
            text += "-" * 70 + "\n"
            text += f"Current Value: {anomaly.get('current_value', 'N/A')}\n"
            text += f"Baseline Value: {anomaly.get('baseline_value', 'N/A')}\n"
            text += f"Reason: {anomaly.get('anomaly_reason', '')}\n"
            text += f"\nRecommended Action:\n{anomaly.get('recommended_action', '')}\n"
        
        # Add AI analysis
        if ai_analysis:
            text += "\n" + "="*70 + "\n"
            text += "AI ANALYSIS\n"
            text += "="*70 + "\n"
            text += ai_analysis + "\n"
        
        # Footer
        text += "\n" + "="*70 + "\n"
        text += "This is an automated alert from the Oracle Performance Monitoring System.\n"
        text += f"Alert ID: {datetime.now().strftime('%Y%m%d-%H%M%S')}\n"
        text += "="*70 + "\n"
        
        return text
    
    def send_alert(self, subject: str, severity: str,
                  anomalies: List[Dict[str, Any]],
                  ai_analysis: Optional[str] = None,
                  summary: Optional[Dict[str, Any]] = None,
                  force_send: bool = False) -> bool:
        """
        Send email alert for detected anomalies.
        
        Args:
            subject: Email subject line
            severity: Overall severity level ('critical', 'warning', 'info')
            anomalies: List of anomaly records
            ai_analysis: Optional AI-generated analysis text
            summary: Optional summary statistics
            force_send: If True, bypass throttling
            
        Returns:
            bool: True if alert was sent successfully
            
        Example:
            success = alert_mgr.send_alert(
                subject='Critical: Tablespace USERS at 95%',
                severity='critical',
                anomalies=anomaly_list,
                ai_analysis=ai_explanation
            )
        """
        # Generate alert key for throttling
        alert_key = f"{severity}_{subject}"
        
        # Check throttling unless forced
        if not force_send and not self.should_send_alert(alert_key, severity):
            logger.info(f"Alert throttled: {subject}")
            return False
        
        logger.info(f"Sending {severity} alert: {subject}")
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"[{severity.upper()}] {subject}"
            msg['From'] = self.smtp_config['from_email']
            msg['To'] = self.smtp_config['to_email']
            
            # Generate plain text version
            text_content = self._format_plain_text_email(
                subject, severity, anomalies, ai_analysis, summary
            )
            
            # Generate HTML version
            html_content = self._format_html_email(
                subject, severity, anomalies, ai_analysis, summary
            )
            
            # Attach both versions
            part1 = MIMEText(text_content, 'plain')
            part2 = MIMEText(html_content, 'html')
            msg.attach(part1)
            msg.attach(part2)
            
            # Send email
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                server.starttls()
                server.login(self.smtp_config['username'], self.smtp_config['password'])
                server.send_message(msg)
            
            # Update alert history
            self.alert_history[alert_key] = datetime.now()
            
            logger.info(f"Alert sent successfully to {self.smtp_config['to_email']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
            return False
    
    def send_summary_report(self, all_reports: Dict[str, Any],
                          ai_summary: Optional[str] = None) -> bool:
        """
        Send periodic summary report of all monitoring activities.
        
        Args:
            all_reports: Dictionary containing all monitoring reports
            ai_summary: Optional AI-generated executive summary
            
        Returns:
            bool: True if report was sent successfully
            
        Example:
            success = alert_mgr.send_summary_report(
                all_reports={'blocked_sessions': report1, 'tablespace': report2},
                ai_summary=executive_summary
            )
        """
        logger.info("Sending summary report")
        
        try:
            # Aggregate summary statistics
            summary = {
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Database': Config.ORACLE_SERVICE
            }
            
            total_anomalies = 0
            critical_count = 0
            warning_count = 0
            
            # Extract key metrics from each report
            if 'blocked_sessions' in all_reports:
                bs_summary = all_reports['blocked_sessions'].get('summary', {})
                summary['Blocked Sessions'] = bs_summary.get('total_blocked', 0)
                total_anomalies += bs_summary.get('critical_count', 0) + bs_summary.get('warning_count', 0)
                critical_count += bs_summary.get('critical_count', 0)
                warning_count += bs_summary.get('warning_count', 0)
            
            if 'tablespace' in all_reports:
                ts_summary = all_reports['tablespace'].get('summary', {})
                summary['Critical Tablespaces'] = ts_summary.get('critical_count', 0)
                summary['Warning Tablespaces'] = ts_summary.get('warning_count', 0)
                summary['Overall Tablespace Usage'] = f"{ts_summary.get('overall_usage_percent', 0):.1f}%"
                critical_count += ts_summary.get('critical_count', 0)
                warning_count += ts_summary.get('warning_count', 0)
            
            if 'connections' in all_reports:
                conn_summary = all_reports['connections'].get('summary', {})
                summary['Total Sessions'] = conn_summary.get('total_sessions', 0)
                summary['Connection Usage'] = f"{conn_summary.get('connection_usage_percent', 0):.1f}%"
            
            # Determine overall severity
            if critical_count > 0:
                severity = 'critical'
                subject = f'Database Health Report - {critical_count} Critical Issues'
            elif warning_count > 0:
                severity = 'warning'
                subject = f'Database Health Report - {warning_count} Warnings'
            else:
                severity = 'info'
                subject = 'Database Health Report - All Systems Normal'
            
            # Collect all anomalies from reports
            all_anomalies = []
            for report_type, report in all_reports.items():
                if 'data' in report and isinstance(report['data'], list):
                    for item in report['data']:
                        if item.get('severity') in ['critical', 'warning']:
                            all_anomalies.append(item)
            
            # Send alert
            success = self.send_alert(
                subject=subject,
                severity=severity,
                anomalies=all_anomalies[:10],  # Top 10 issues
                ai_analysis=ai_summary,
                summary=summary,
                force_send=True  # Always send summary reports
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send summary report: {e}")
            return False
    
    def test_email_configuration(self) -> bool:
        """
        Test email configuration by sending a test message.
        
        Returns:
            bool: True if test email sent successfully
            
        Example:
            if alert_mgr.test_email_configuration():
                print("Email configuration is working!")
        """
        logger.info("Testing email configuration")
        
        try:
            test_anomaly = [{
                'metric': 'Email Configuration Test',
                'current_value': 'Test message',
                'baseline_value': 'N/A',
                'severity': 'info',
                'anomaly_reason': 'This is a test email to verify configuration',
                'recommended_action': 'No action required - this is a test'
            }]
            
            success = self.send_alert(
                subject='Test Email - Oracle Monitoring System',
                severity='info',
                anomalies=test_anomaly,
                force_send=True
            )
            
            if success:
                logger.info("Test email sent successfully")
            else:
                logger.error("Test email failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Email configuration test failed: {e}")
            return False


# Example usage and testing
if __name__ == '__main__':
    print("Alert Manager - Test")
    print("=" * 60)
    
    try:
        # Initialize alert manager
        alert_mgr = AlertManager()
        print(f"\n✅ Alert Manager initialized")
        print(f"   Recipient: {Config.ALERT_EMAIL}")
        
        # Test email configuration
        print("\n📧 Testing email configuration...")
        if alert_mgr.test_email_configuration():
            print("   ✅ Test email sent successfully!")
            print(f"   Check inbox at: {Config.ALERT_EMAIL}")
        else:
            print("   ❌ Test email failed")
            print("   Check SMTP configuration in .env file")
        
        print("\n✅ Alert Manager test completed!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
