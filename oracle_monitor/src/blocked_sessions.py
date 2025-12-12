"""
Blocked Sessions Monitoring Module for Oracle Performance Monitoring System

This module monitors and detects blocked sessions in the Oracle database:
- Identifies sessions blocked for more than threshold time (default 5 mins)
- Tracks blocker and blocked session relationships
- Provides details about blocking SQL and wait events
- Generates actionable recommendations for DBAs

Module Usage:
    from blocked_sessions import BlockedSessionsMonitor
    from db_connection import OracleConnection
    
    with OracleConnection() as db:
        monitor = BlockedSessionsMonitor(db)
        blocked_sessions = monitor.find_blocked_sessions()
        
        for session in blocked_sessions:
            print(f"Blocked SID: {session['blocked_sid']}")
            print(f"Blocker SID: {session['blocker_sid']}")
            print(f"Wait time: {session['wait_time_minutes']} minutes")

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
from config import Config
from db_connection import OracleConnection

# Configure logging
logger = logging.getLogger(__name__)


class BlockedSessionsMonitor:
    """
    Monitor for detecting and analyzing blocked sessions in Oracle database.
    
    This class identifies sessions that are waiting due to blocking locks,
    determines the blocking chain, and provides detailed information for
    troubleshooting.
    
    Attributes:
        db: OracleConnection instance for database queries
        threshold_minutes: Minimum blocking time to trigger alert (from config)
    """
    
    def __init__(self, db: OracleConnection):
        """
        Initialize the Blocked Sessions Monitor.
        
        Args:
            db: Active OracleConnection instance
            
        Example:
            with OracleConnection() as db:
                monitor = BlockedSessionsMonitor(db)
        """
        self.db = db
        self.threshold_minutes = Config.BLOCKED_SESSION_THRESHOLD_MINUTES
        logger.info(f"Initialized BlockedSessionsMonitor with {self.threshold_minutes} min threshold")
    
    def find_blocked_sessions(self) -> List[Dict[str, Any]]:
        """
        Find all sessions blocked longer than the configured threshold.
        
        This method queries Oracle's dynamic performance views to identify:
        - Sessions waiting on locks
        - The blocking session causing the wait
        - Duration of the block
        - SQL being executed
        - Lock type and mode
        
        Returns:
            List of dictionaries containing blocked session details
            
        Example:
            blocked = monitor.find_blocked_sessions()
            for session in blocked:
                print(f"SID {session['blocked_sid']} blocked by {session['blocker_sid']}")
        """
        logger.info(f"Searching for sessions blocked > {self.threshold_minutes} minutes")
        
        # SQL query to find blocked sessions with blocker information
        query = """
            SELECT 
                s1.sid as blocked_sid,
                s1.serial# as blocked_serial,
                s1.username as blocked_username,
                s1.program as blocked_program,
                s1.machine as blocked_machine,
                s1.osuser as blocked_osuser,
                s1.status as blocked_status,
                s1.event as blocked_event,
                s1.seconds_in_wait as wait_seconds,
                ROUND(s1.seconds_in_wait / 60, 2) as wait_minutes,
                s2.sid as blocker_sid,
                s2.serial# as blocker_serial,
                s2.username as blocker_username,
                s2.program as blocker_program,
                s2.status as blocker_status,
                l1.type as lock_type,
                DECODE(l1.lmode, 
                    0, 'None',
                    1, 'Null',
                    2, 'Row Share',
                    3, 'Row Exclusive',
                    4, 'Share',
                    5, 'Share Row Exclusive',
                    6, 'Exclusive',
                    'Unknown') as lock_mode_requested,
                DECODE(l2.lmode,
                    0, 'None',
                    1, 'Null',
                    2, 'Row Share',
                    3, 'Row Exclusive',
                    4, 'Share',
                    5, 'Share Row Exclusive',
                    6, 'Exclusive',
                    'Unknown') as lock_mode_held,
                sq1.sql_text as blocked_sql,
                sq2.sql_text as blocker_sql,
                sq1.sql_id as blocked_sql_id,
                sq2.sql_id as blocker_sql_id
            FROM 
                v$lock l1,
                v$session s1,
                v$lock l2,
                v$session s2,
                v$sql sq1,
                v$sql sq2
            WHERE 
                s1.sid = l1.sid
                AND s2.sid = l2.sid
                AND l1.block = 0
                AND l2.block = 1
                AND l1.id1 = l2.id1
                AND l1.id2 = l2.id2
                AND s1.sql_id = sq1.sql_id(+)
                AND s2.sql_id = sq2.sql_id(+)
                AND s1.seconds_in_wait >= :threshold_seconds
            ORDER BY 
                s1.seconds_in_wait DESC
        """
        
        try:
            # Execute query with threshold parameter
            threshold_seconds = self.threshold_minutes * 60
            results = self.db.execute_query(query, {'threshold_seconds': threshold_seconds})
            
            logger.info(f"Found {len(results)} blocked sessions")
            
            # Process results and add computed fields
            processed_results = []
            for row in results:
                # Truncate SQL text for readability (first 500 chars)
                if row.get('BLOCKED_SQL'):
                    row['BLOCKED_SQL'] = row['BLOCKED_SQL'][:500]
                if row.get('BLOCKER_SQL'):
                    row['BLOCKER_SQL'] = row['BLOCKER_SQL'][:500]
                
                # Add severity assessment
                row['SEVERITY'] = self._assess_severity(row['WAIT_MINUTES'])
                
                # Add recommended action
                row['RECOMMENDED_ACTION'] = self._generate_recommendation(row)
                
                processed_results.append(row)
            
            return processed_results
            
        except Exception as e:
            logger.error(f"Error finding blocked sessions: {e}")
            raise
    
    def _assess_severity(self, wait_minutes: float) -> str:
        """
        Assess severity level based on wait duration.
        
        Args:
            wait_minutes: Number of minutes session has been blocked
            
        Returns:
            str: Severity level ('info', 'warning', or 'critical')
            
        Example:
            severity = self._assess_severity(7.5)  # Returns 'warning'
        """
        if wait_minutes >= 15:
            return 'critical'
        elif wait_minutes >= 10:
            return 'warning'
        else:
            return 'info'
    
    def _generate_recommendation(self, session_info: Dict[str, Any]) -> str:
        """
        Generate DBA recommendation based on blocked session information.
        
        Args:
            session_info: Dictionary containing blocked session details
            
        Returns:
            str: Recommended action for DBA
            
        Example:
            recommendation = self._generate_recommendation(session_info)
        """
        blocker_sid = session_info.get('BLOCKER_SID')
        blocked_sid = session_info.get('BLOCKED_SID')
        wait_minutes = session_info.get('WAIT_MINUTES', 0)
        lock_type = session_info.get('LOCK_TYPE', 'Unknown')
        
        # Base recommendation
        recommendation = f"Session {blocked_sid} is blocked by session {blocker_sid} "
        recommendation += f"for {wait_minutes:.1f} minutes. "
        
        # Add severity-specific actions
        if wait_minutes >= 15:
            recommendation += "CRITICAL: Consider killing the blocker session if it's idle or runaway. "
            recommendation += f"SQL: ALTER SYSTEM KILL SESSION '{blocker_sid},{session_info.get('BLOCKER_SERIAL')}' IMMEDIATE;"
        elif wait_minutes >= 10:
            recommendation += "WARNING: Monitor closely. Investigate blocker's activity. "
            recommendation += "Contact application team if this is an application lock."
        else:
            recommendation += "INFO: Continue monitoring. May resolve naturally."
        
        # Add lock-specific guidance
        if lock_type == 'TM':
            recommendation += " Table-level lock detected. Check for DDL operations or missing indexes."
        elif lock_type == 'TX':
            recommendation += " Transaction lock detected. Likely row-level contention or uncommitted transaction."
        
        return recommendation
    
    def get_blocking_tree(self) -> List[Dict[str, Any]]:
        """
        Get hierarchical view of blocking relationships (blocking tree).
        
        Shows the complete chain of blocking sessions, useful when
        session A blocks B, which blocks C, etc.
        
        Returns:
            List of dictionaries representing the blocking hierarchy
            
        Example:
            tree = monitor.get_blocking_tree()
            for node in tree:
                print(f"Level {node['level']}: SID {node['sid']}")
        """
        logger.info("Building blocking tree")
        
        query = """
            SELECT 
                LEVEL as tree_level,
                LPAD(' ', (LEVEL-1)*2, ' ') || s.sid as formatted_sid,
                s.sid,
                s.serial#,
                s.username,
                s.program,
                s.status,
                s.event,
                s.seconds_in_wait,
                sq.sql_text,
                s.blocking_session
            FROM 
                v$session s
                LEFT JOIN v$sql sq ON s.sql_id = sq.sql_id
            WHERE 
                s.blocking_session IS NOT NULL
            START WITH s.blocking_session IS NULL
            CONNECT BY PRIOR s.sid = s.blocking_session
            ORDER SIBLINGS BY s.sid
        """
        
        try:
            results = self.db.execute_query(query)
            logger.info(f"Found {len(results)} nodes in blocking tree")
            return results
            
        except Exception as e:
            logger.error(f"Error building blocking tree: {e}")
            raise
    
    def get_lock_details(self, session_id: int) -> Dict[str, Any]:
        """
        Get detailed lock information for a specific session.
        
        Args:
            session_id: Oracle session ID (SID)
            
        Returns:
            Dictionary containing detailed lock information
            
        Example:
            details = monitor.get_lock_details(123)
            print(f"Session 123 holds {len(details['locks'])} locks")
        """
        logger.info(f"Getting lock details for session {session_id}")
        
        query = """
            SELECT 
                l.sid,
                l.type as lock_type,
                DECODE(l.type,
                    'TM', 'DML',
                    'TX', 'Transaction',
                    'UL', 'User',
                    l.type) as lock_type_desc,
                l.id1,
                l.id2,
                DECODE(l.lmode,
                    0, 'None',
                    1, 'Null',
                    2, 'Row Share (SS)',
                    3, 'Row Exclusive (SX)',
                    4, 'Share (S)',
                    5, 'Share Row Exclusive (SSX)',
                    6, 'Exclusive (X)',
                    'Unknown') as lock_mode,
                DECODE(l.request,
                    0, 'None',
                    1, 'Null',
                    2, 'Row Share (SS)',
                    3, 'Row Exclusive (SX)',
                    4, 'Share (S)',
                    5, 'Share Row Exclusive (SSX)',
                    6, 'Exclusive (X)',
                    'Unknown') as lock_request,
                l.ctime as lock_duration_seconds,
                l.block as is_blocking,
                o.owner,
                o.object_name,
                o.object_type
            FROM 
                v$lock l
                LEFT JOIN dba_objects o ON l.id1 = o.object_id
            WHERE 
                l.sid = :session_id
            ORDER BY 
                l.ctime DESC
        """
        
        try:
            results = self.db.execute_query(query, {'session_id': session_id})
            
            return {
                'session_id': session_id,
                'lock_count': len(results),
                'locks': results
            }
            
        except Exception as e:
            logger.error(f"Error getting lock details for session {session_id}: {e}")
            raise
    
    def generate_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive blocked sessions report.
        
        Returns:
            Dictionary containing complete analysis with:
            - List of blocked sessions
            - Summary statistics
            - Severity breakdown
            - Recommendations
            
        Example:
            report = monitor.generate_report()
            print(f"Total blocked: {report['summary']['total_blocked']}")
            print(f"Critical: {report['summary']['critical_count']}")
        """
        logger.info("Generating blocked sessions report")
        
        try:
            # Get all blocked sessions
            blocked_sessions = self.find_blocked_sessions()
            
            # Calculate summary statistics
            total_blocked = len(blocked_sessions)
            critical_count = sum(1 for s in blocked_sessions if s['SEVERITY'] == 'critical')
            warning_count = sum(1 for s in blocked_sessions if s['SEVERITY'] == 'warning')
            info_count = sum(1 for s in blocked_sessions if s['SEVERITY'] == 'info')
            
            # Calculate average wait time
            avg_wait_minutes = 0
            if blocked_sessions:
                total_wait = sum(s['WAIT_MINUTES'] for s in blocked_sessions)
                avg_wait_minutes = total_wait / total_blocked
            
            # Build report structure
            report = {
                'status': 'success',
                'action': 'find_blockers',
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_blocked': total_blocked,
                    'critical_count': critical_count,
                    'warning_count': warning_count,
                    'info_count': info_count,
                    'average_wait_minutes': round(avg_wait_minutes, 2),
                    'threshold_minutes': self.threshold_minutes
                },
                'data': []
            }
            
            # Add detailed session data
            for session in blocked_sessions:
                report['data'].append({
                    'metric': 'blocked_session',
                    'blocked_sid': session['BLOCKED_SID'],
                    'blocked_username': session['BLOCKED_USERNAME'],
                    'blocker_sid': session['BLOCKER_SID'],
                    'blocker_username': session['BLOCKER_USERNAME'],
                    'current_value': f"{session['WAIT_MINUTES']:.1f} minutes",
                    'baseline_value': f"{self.threshold_minutes} minutes (threshold)",
                    'severity': session['SEVERITY'],
                    'wait_event': session['BLOCKED_EVENT'],
                    'lock_type': session['LOCK_TYPE'],
                    'lock_mode': session['LOCK_MODE_HELD'],
                    'anomaly_reason': f"Session blocked for {session['WAIT_MINUTES']:.1f} minutes exceeds threshold of {self.threshold_minutes} minutes",
                    'recommended_action': session['RECOMMENDED_ACTION']
                })
            
            # Add summary message
            if total_blocked == 0:
                report['message'] = f"No blocked sessions found exceeding {self.threshold_minutes} minute threshold."
            else:
                report['message'] = f"Found {total_blocked} blocked sessions: {critical_count} critical, {warning_count} warning, {info_count} info."
            
            logger.info(f"Report generated: {report['message']}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating blocked sessions report: {e}")
            return {
                'status': 'error',
                'action': 'find_blockers',
                'timestamp': datetime.now().isoformat(),
                'message': f"Error generating report: {str(e)}"
            }


# Example usage and testing
if __name__ == '__main__':
    print("Blocked Sessions Monitor - Test")
    print("=" * 60)
    
    try:
        with OracleConnection() as db:
            monitor = BlockedSessionsMonitor(db)
            
            print(f"\n🔍 Searching for blocked sessions (threshold: {monitor.threshold_minutes} mins)...")
            report = monitor.generate_report()
            
            print(f"\n📊 Summary:")
            print(f"   Total blocked: {report['summary']['total_blocked']}")
            print(f"   Critical: {report['summary']['critical_count']}")
            print(f"   Warning: {report['summary']['warning_count']}")
            print(f"   Info: {report['summary']['info_count']}")
            
            if report['data']:
                print(f"\n⚠️  Blocked Sessions Details:")
                for item in report['data']:
                    print(f"\n   • Blocked SID: {item['blocked_sid']} ({item['blocked_username']})")
                    print(f"     Blocker SID: {item['blocker_sid']} ({item['blocker_username']})")
                    print(f"     Wait Time: {item['current_value']}")
                    print(f"     Severity: {item['severity'].upper()}")
                    print(f"     Recommendation: {item['recommended_action'][:100]}...")
            
            print(f"\n✅ Test completed successfully!")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
