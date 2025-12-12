"""
Database Connection Monitoring Module for Oracle Performance Monitoring System

This module monitors database connection utilization:
- Tracks active and inactive sessions
- Monitors connection pool usage vs limits
- Identifies connection bottlenecks
- Detects connection leaks or excessive connections
- Provides session breakdown by user, program, and status

Module Usage:
    from connection_monitor import ConnectionMonitor
    from db_connection import OracleConnection
    
    with OracleConnection() as db:
        monitor = ConnectionMonitor(db)
        report = monitor.generate_report()
        
        print(f"Active connections: {report['summary']['active_sessions']}")
        print(f"Usage: {report['summary']['connection_usage_percent']}%")

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config import Config
from db_connection import OracleConnection

# Configure logging
logger = logging.getLogger(__name__)


class ConnectionMonitor:
    """
    Monitor for tracking database connection utilization in Oracle database.
    
    This class provides comprehensive connection monitoring including:
    - Current session counts by status
    - Connection pool usage vs limits
    - Session breakdown by user and program
    - Long-running session detection
    - Connection bottleneck identification
    
    Attributes:
        db: OracleConnection instance for database queries
    """
    
    # Session status categories
    ACTIVE_STATUSES = ['ACTIVE']
    INACTIVE_STATUSES = ['INACTIVE', 'SNIPED', 'KILLED']
    
    def __init__(self, db: OracleConnection):
        """
        Initialize the Connection Monitor.
        
        Args:
            db: Active OracleConnection instance
            
        Example:
            with OracleConnection() as db:
                monitor = ConnectionMonitor(db)
        """
        self.db = db
        logger.info("Initialized ConnectionMonitor")
    
    def get_connection_summary(self) -> Dict[str, Any]:
        """
        Get overall connection summary statistics.
        
        Returns:
            Dictionary containing connection summary including:
            - Total sessions
            - Active vs inactive breakdown
            - Session limits
            - Usage percentage
            
        Example:
            summary = monitor.get_connection_summary()
            print(f"Total sessions: {summary['total_sessions']}")
            print(f"Active: {summary['active_sessions']}")
        """
        logger.info("Retrieving connection summary")
        
        # Query for session counts by status
        session_query = """
            SELECT 
                status,
                COUNT(*) as session_count,
                COUNT(DISTINCT username) as unique_users
            FROM 
                v$session
            WHERE 
                type = 'USER'
            GROUP BY 
                status
            ORDER BY 
                session_count DESC
        """
        
        # Query for connection limits
        limit_query = """
            SELECT 
                resource_name,
                current_utilization,
                max_utilization,
                initial_allocation,
                limit_value
            FROM 
                v$resource_limit
            WHERE 
                resource_name IN ('sessions', 'processes')
        """
        
        try:
            # Get session status counts
            session_results = self.db.execute_query(session_query)
            
            # Get resource limits
            limit_results = self.db.execute_query(limit_query)
            
            # Process session counts
            total_sessions = 0
            active_sessions = 0
            inactive_sessions = 0
            status_breakdown = {}
            
            for row in session_results:
                status = row['STATUS']
                count = row['SESSION_COUNT']
                total_sessions += count
                status_breakdown[status] = count
                
                if status in self.ACTIVE_STATUSES:
                    active_sessions += count
                elif status in self.INACTIVE_STATUSES:
                    inactive_sessions += count
            
            # Process resource limits
            sessions_limit = 0
            processes_limit = 0
            current_processes = 0
            
            for row in limit_results:
                resource = row['RESOURCE_NAME']
                if resource.upper() == 'SESSIONS':
                    sessions_limit = int(row['LIMIT_VALUE']) if row['LIMIT_VALUE'] != 'UNLIMITED' else 0
                elif resource.upper() == 'PROCESSES':
                    processes_limit = int(row['LIMIT_VALUE']) if row['LIMIT_VALUE'] != 'UNLIMITED' else 0
                    current_processes = int(row['CURRENT_UTILIZATION'])
            
            # Calculate usage percentage
            connection_usage_percent = 0
            if sessions_limit > 0:
                connection_usage_percent = (total_sessions / sessions_limit) * 100
            
            # Build summary
            summary = {
                'total_sessions': total_sessions,
                'active_sessions': active_sessions,
                'inactive_sessions': inactive_sessions,
                'status_breakdown': status_breakdown,
                'sessions_limit': sessions_limit,
                'processes_limit': processes_limit,
                'current_processes': current_processes,
                'connection_usage_percent': round(connection_usage_percent, 2),
                'available_sessions': sessions_limit - total_sessions if sessions_limit > 0 else 'UNLIMITED'
            }
            
            logger.info(f"Connection summary: {total_sessions} total sessions, {active_sessions} active")
            return summary
            
        except Exception as e:
            logger.error(f"Error retrieving connection summary: {e}")
            raise
    
    def get_sessions_by_user(self) -> List[Dict[str, Any]]:
        """
        Get session breakdown by database user.
        
        Returns:
            List of dictionaries containing per-user session statistics
            
        Example:
            users = monitor.get_sessions_by_user()
            for user in users:
                print(f"{user['USERNAME']}: {user['SESSION_COUNT']} sessions")
        """
        logger.info("Retrieving sessions by user")
        
        query = """
            SELECT 
                username,
                COUNT(*) as session_count,
                SUM(DECODE(status, 'ACTIVE', 1, 0)) as active_count,
                SUM(DECODE(status, 'INACTIVE', 1, 0)) as inactive_count,
                MAX(logon_time) as most_recent_logon,
                MIN(logon_time) as oldest_logon
            FROM 
                v$session
            WHERE 
                type = 'USER'
                AND username IS NOT NULL
            GROUP BY 
                username
            ORDER BY 
                session_count DESC
        """
        
        try:
            results = self.db.execute_query(query)
            logger.info(f"Found sessions for {len(results)} database users")
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving sessions by user: {e}")
            raise
    
    def get_sessions_by_program(self) -> List[Dict[str, Any]]:
        """
        Get session breakdown by client program.
        
        Returns:
            List of dictionaries containing per-program session statistics
            
        Example:
            programs = monitor.get_sessions_by_program()
            for prog in programs:
                print(f"{prog['PROGRAM']}: {prog['SESSION_COUNT']} sessions")
        """
        logger.info("Retrieving sessions by program")
        
        query = """
            SELECT 
                program,
                COUNT(*) as session_count,
                SUM(DECODE(status, 'ACTIVE', 1, 0)) as active_count,
                SUM(DECODE(status, 'INACTIVE', 1, 0)) as inactive_count,
                COUNT(DISTINCT username) as unique_users,
                COUNT(DISTINCT machine) as unique_machines
            FROM 
                v$session
            WHERE 
                type = 'USER'
            GROUP BY 
                program
            ORDER BY 
                session_count DESC
        """
        
        try:
            results = self.db.execute_query(query)
            logger.info(f"Found {len(results)} different client programs")
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving sessions by program: {e}")
            raise
    
    def get_long_running_sessions(self, minutes_threshold: int = 60) -> List[Dict[str, Any]]:
        """
        Identify sessions that have been active for a long time.
        
        Args:
            minutes_threshold: Minimum duration in minutes to consider "long-running"
            
        Returns:
            List of dictionaries containing long-running session details
            
        Example:
            long_sessions = monitor.get_long_running_sessions(minutes_threshold=30)
            for session in long_sessions:
                print(f"SID {session['SID']}: {session['DURATION_MINUTES']} minutes")
        """
        logger.info(f"Finding sessions running longer than {minutes_threshold} minutes")
        
        query = """
            SELECT 
                s.sid,
                s.serial#,
                s.username,
                s.program,
                s.machine,
                s.osuser,
                s.status,
                s.logon_time,
                ROUND((SYSDATE - s.logon_time) * 24 * 60, 2) as duration_minutes,
                s.last_call_et as seconds_since_last_call,
                s.sql_id,
                sq.sql_text,
                s.event,
                s.wait_class,
                s.state
            FROM 
                v$session s
                LEFT JOIN v$sql sq ON s.sql_id = sq.sql_id
            WHERE 
                s.type = 'USER'
                AND s.username IS NOT NULL
                AND (SYSDATE - s.logon_time) * 24 * 60 >= :minutes_threshold
            ORDER BY 
                duration_minutes DESC
        """
        
        try:
            params = {'minutes_threshold': minutes_threshold}
            results = self.db.execute_query(query, params)
            
            # Truncate SQL text for readability
            for row in results:
                if row.get('SQL_TEXT'):
                    row['SQL_TEXT'] = row['SQL_TEXT'][:500]
            
            logger.info(f"Found {len(results)} long-running sessions")
            return results
            
        except Exception as e:
            logger.error(f"Error finding long-running sessions: {e}")
            raise
    
    def get_idle_sessions(self, idle_minutes_threshold: int = 30) -> List[Dict[str, Any]]:
        """
        Identify idle sessions consuming connections.
        
        Args:
            idle_minutes_threshold: Minimum idle time in minutes
            
        Returns:
            List of dictionaries containing idle session details
            
        Example:
            idle = monitor.get_idle_sessions(idle_minutes_threshold=60)
            for session in idle:
                print(f"SID {session['SID']}: idle for {session['IDLE_MINUTES']} minutes")
        """
        logger.info(f"Finding idle sessions (idle > {idle_minutes_threshold} minutes)")
        
        query = """
            SELECT 
                sid,
                serial#,
                username,
                program,
                machine,
                osuser,
                status,
                logon_time,
                last_call_et as idle_seconds,
                ROUND(last_call_et / 60, 2) as idle_minutes,
                ROUND((SYSDATE - logon_time) * 24 * 60, 2) as session_duration_minutes
            FROM 
                v$session
            WHERE 
                type = 'USER'
                AND username IS NOT NULL
                AND status = 'INACTIVE'
                AND last_call_et >= :idle_seconds_threshold
            ORDER BY 
                last_call_et DESC
        """
        
        try:
            params = {'idle_seconds_threshold': idle_minutes_threshold * 60}
            results = self.db.execute_query(query, params)
            logger.info(f"Found {len(results)} idle sessions")
            return results
            
        except Exception as e:
            logger.error(f"Error finding idle sessions: {e}")
            raise
    
    def _assess_severity(self, usage_percent: float, metric_type: str = 'connection') -> str:
        """
        Assess severity level based on usage percentage.
        
        Args:
            usage_percent: Current usage percentage
            metric_type: Type of metric being assessed
            
        Returns:
            str: Severity level ('info', 'warning', or 'critical')
            
        Example:
            severity = self._assess_severity(85.5)  # Returns 'warning'
        """
        # Connection usage thresholds
        if metric_type == 'connection':
            if usage_percent >= 90:
                return 'critical'
            elif usage_percent >= 75:
                return 'warning'
            else:
                return 'info'
        
        return 'info'
    
    def _generate_recommendation(self, summary: Dict[str, Any]) -> str:
        """
        Generate DBA recommendation based on connection usage.
        
        Args:
            summary: Dictionary containing connection summary
            
        Returns:
            str: Recommended action for DBA
            
        Example:
            recommendation = self._generate_recommendation(summary)
        """
        usage_percent = summary.get('connection_usage_percent', 0)
        total_sessions = summary.get('total_sessions', 0)
        sessions_limit = summary.get('sessions_limit', 0)
        active_sessions = summary.get('active_sessions', 0)
        inactive_sessions = summary.get('inactive_sessions', 0)
        
        recommendation = f"Database has {total_sessions} sessions "
        recommendation += f"({active_sessions} active, {inactive_sessions} inactive). "
        
        if sessions_limit > 0:
            recommendation += f"Current usage: {usage_percent:.1f}% of limit ({sessions_limit}). "
        
        # Critical recommendations
        if usage_percent >= 90:
            recommendation += "⚠️ CRITICAL: Connection pool nearly exhausted! "
            recommendation += "URGENT ACTIONS: "
            recommendation += "1) Increase SESSIONS parameter in init.ora; "
            recommendation += "2) Kill idle sessions; "
            recommendation += "3) Review application connection pooling; "
            recommendation += "4) Check for connection leaks in applications."
        
        # Warning recommendations
        elif usage_percent >= 75:
            recommendation += "⚠️ WARNING: High connection usage detected. "
            recommendation += "RECOMMENDED ACTIONS: "
            recommendation += "1) Monitor for increasing trend; "
            recommendation += "2) Review idle sessions and kill if necessary; "
            recommendation += "3) Plan to increase SESSIONS parameter; "
            recommendation += "4) Audit application connection management."
        
        # Info recommendations
        else:
            recommendation += "✅ Connection usage is within normal range. "
            
            # Additional insights
            if inactive_sessions > active_sessions * 2:
                recommendation += f"Note: High ratio of inactive sessions ({inactive_sessions}) vs active ({active_sessions}). "
                recommendation += "Consider implementing connection timeouts."
        
        return recommendation
    
    def generate_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive connection monitoring report.
        
        Returns:
            Dictionary containing complete connection analysis with:
            - Summary statistics
            - Sessions by user
            - Sessions by program
            - Long-running sessions
            - Idle sessions
            - Recommendations
            
        Example:
            report = monitor.generate_report()
            print(f"Total sessions: {report['summary']['total_sessions']}")
        """
        logger.info("Generating connection monitoring report")
        
        try:
            # Get connection summary
            summary = self.get_connection_summary()
            
            # Get additional details
            sessions_by_user = self.get_sessions_by_user()
            sessions_by_program = self.get_sessions_by_program()
            long_running = self.get_long_running_sessions(minutes_threshold=60)
            idle_sessions = self.get_idle_sessions(idle_minutes_threshold=30)
            
            # Assess severity
            usage_percent = summary['connection_usage_percent']
            severity = self._assess_severity(usage_percent)
            
            # Build report structure
            report = {
                'status': 'success',
                'action': 'connection_monitoring',
                'timestamp': datetime.now().isoformat(),
                'summary': summary,
                'severity': severity,
                'data': []
            }
            
            # Add main connection metrics
            report['data'].append({
                'metric': 'connection_utilization',
                'current_value': f"{usage_percent}%",
                'baseline_value': "75% (warning threshold)",
                'severity': severity,
                'total_sessions': summary['total_sessions'],
                'active_sessions': summary['active_sessions'],
                'inactive_sessions': summary['inactive_sessions'],
                'sessions_limit': summary['sessions_limit'],
                'available_sessions': summary['available_sessions'],
                'anomaly_reason': self._generate_anomaly_reason(summary),
                'recommended_action': self._generate_recommendation(summary)
            })
            
            # Add sessions by user (top 10)
            report['sessions_by_user'] = sessions_by_user[:10]
            
            # Add sessions by program (top 10)
            report['sessions_by_program'] = sessions_by_program[:10]
            
            # Add long-running sessions
            report['long_running_sessions'] = long_running[:10]
            report['long_running_count'] = len(long_running)
            
            # Add idle sessions
            report['idle_sessions'] = idle_sessions[:10]
            report['idle_sessions_count'] = len(idle_sessions)
            
            # Add summary message
            if severity == 'critical':
                report['message'] = f"⚠️ CRITICAL: Connection usage at {usage_percent:.1f}% - immediate action required!"
            elif severity == 'warning':
                report['message'] = f"⚠️ WARNING: Connection usage at {usage_percent:.1f}% - monitor closely."
            else:
                report['message'] = f"✅ Connection usage at {usage_percent:.1f}% - within normal range."
            
            logger.info(f"Report generated: {report['message']}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating connection report: {e}")
            return {
                'status': 'error',
                'action': 'connection_monitoring',
                'timestamp': datetime.now().isoformat(),
                'message': f"Error generating report: {str(e)}"
            }
    
    def _generate_anomaly_reason(self, summary: Dict[str, Any]) -> str:
        """
        Generate human-readable anomaly reason.
        
        Args:
            summary: Dictionary containing connection summary
            
        Returns:
            str: Description of why this is an anomaly
        """
        usage = summary.get('connection_usage_percent', 0)
        total = summary.get('total_sessions', 0)
        limit = summary.get('sessions_limit', 0)
        
        if usage >= 90:
            return f"Connection usage ({usage:.1f}%) is critically high - {total} sessions out of {limit} limit"
        elif usage >= 75:
            return f"Connection usage ({usage:.1f}%) exceeds warning threshold - {total} sessions out of {limit} limit"
        else:
            return f"Connection usage is normal ({usage:.1f}%) - {total} sessions"


# Example usage and testing
if __name__ == '__main__':
    print("Connection Monitor - Test")
    print("=" * 60)
    
    try:
        with OracleConnection() as db:
            monitor = ConnectionMonitor(db)
            
            print(f"\n🔍 Monitoring database connections...")
            report = monitor.generate_report()
            
            print(f"\n📊 Summary:")
            summary = report['summary']
            print(f"   Total sessions: {summary['total_sessions']}")
            print(f"   Active: {summary['active_sessions']}")
            print(f"   Inactive: {summary['inactive_sessions']}")
            print(f"   Sessions limit: {summary['sessions_limit']}")
            print(f"   Usage: {summary['connection_usage_percent']}%")
            print(f"   Severity: {report['severity'].upper()}")
            
            print(f"\n👥 Top Users:")
            for user in report.get('sessions_by_user', [])[:5]:
                print(f"   • {user['USERNAME']}: {user['SESSION_COUNT']} sessions ({user['ACTIVE_COUNT']} active)")
            
            print(f"\n💻 Top Programs:")
            for prog in report.get('sessions_by_program', [])[:5]:
                print(f"   • {prog['PROGRAM']}: {prog['SESSION_COUNT']} sessions")
            
            if report.get('long_running_count', 0) > 0:
                print(f"\n⏱️  Long-running sessions: {report['long_running_count']}")
            
            if report.get('idle_sessions_count', 0) > 0:
                print(f"\n💤 Idle sessions: {report['idle_sessions_count']}")
            
            print(f"\n✅ Test completed successfully!")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
