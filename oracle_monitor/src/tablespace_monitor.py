"""
Tablespace Monitoring Module for Oracle Performance Monitoring System

This module monitors tablespace usage and growth trends:
- Tracks current tablespace utilization
- Detects when usage exceeds thresholds (90% warning, 95% critical)
- Analyzes historical growth trends
- Provides auto-extension recommendations
- Suggests corrective actions for space issues

Module Usage:
    from tablespace_monitor import TablespaceMonitor
    from db_connection import OracleConnection
    
    with OracleConnection() as db:
        monitor = TablespaceMonitor(db)
        report = monitor.generate_report()
        
        for tablespace in report['data']:
            if tablespace['severity'] == 'critical':
                print(f"CRITICAL: {tablespace['tablespace_name']} at {tablespace['usage_percent']}%")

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


class TablespaceMonitor:
    """
    Monitor for tracking tablespace usage and growth trends in Oracle database.
    
    This class provides comprehensive tablespace monitoring including:
    - Current usage statistics
    - Growth trend analysis
    - Threshold-based alerting
    - Auto-extend capability checks
    - Space management recommendations
    
    Attributes:
        db: OracleConnection instance for database queries
        alert_threshold: Warning threshold percentage (default 90%)
        critical_threshold: Critical threshold percentage (default 95%)
    """
    
    def __init__(self, db: OracleConnection):
        """
        Initialize the Tablespace Monitor.
        
        Args:
            db: Active OracleConnection instance
            
        Example:
            with OracleConnection() as db:
                monitor = TablespaceMonitor(db)
        """
        self.db = db
        self.alert_threshold = Config.TABLESPACE_ALERT_THRESHOLD
        self.critical_threshold = Config.TABLESPACE_CRITICAL_THRESHOLD
        logger.info(f"Initialized TablespaceMonitor (alert: {self.alert_threshold}%, critical: {self.critical_threshold}%)")
    
    def get_tablespace_usage(self) -> List[Dict[str, Any]]:
        """
        Get current usage statistics for all tablespaces.
        
        Retrieves comprehensive usage information including:
        - Total allocated space
        - Used space
        - Free space
        - Usage percentage
        - Auto-extend capability
        - Maximum size
        
        Returns:
            List of dictionaries containing tablespace usage details
            
        Example:
            usage = monitor.get_tablespace_usage()
            for ts in usage:
                print(f"{ts['TABLESPACE_NAME']}: {ts['USAGE_PERCENT']}% used")
        """
        logger.info("Retrieving tablespace usage information")
        
        # Comprehensive query for tablespace usage
        query = """
            WITH tablespace_size AS (
                SELECT 
                    tablespace_name,
                    SUM(bytes)/1024/1024 as total_mb,
                    SUM(DECODE(autoextensible, 'YES', maxbytes, bytes))/1024/1024 as max_mb,
                    COUNT(*) as datafile_count,
                    MAX(DECODE(autoextensible, 'YES', 1, 0)) as is_autoextensible
                FROM dba_data_files
                GROUP BY tablespace_name
            ),
            tablespace_free AS (
                SELECT 
                    tablespace_name,
                    SUM(bytes)/1024/1024 as free_mb
                FROM dba_free_space
                GROUP BY tablespace_name
            )
            SELECT 
                ts.tablespace_name,
                ts.total_mb,
                ts.max_mb,
                NVL(tf.free_mb, 0) as free_mb,
                ts.total_mb - NVL(tf.free_mb, 0) as used_mb,
                ROUND(((ts.total_mb - NVL(tf.free_mb, 0)) / ts.total_mb) * 100, 2) as usage_percent,
                ROUND((NVL(tf.free_mb, 0) / ts.total_mb) * 100, 2) as free_percent,
                ts.datafile_count,
                DECODE(ts.is_autoextensible, 1, 'YES', 'NO') as autoextensible,
                CASE 
                    WHEN ts.max_mb > ts.total_mb THEN ROUND(ts.max_mb - ts.total_mb, 2)
                    ELSE 0
                END as extendable_mb,
                dt.status,
                dt.contents as tablespace_type
            FROM 
                tablespace_size ts
                LEFT JOIN tablespace_free tf ON ts.tablespace_name = tf.tablespace_name
                LEFT JOIN dba_tablespaces dt ON ts.tablespace_name = dt.tablespace_name
            ORDER BY 
                usage_percent DESC
        """
        
        try:
            results = self.db.execute_query(query)
            logger.info(f"Retrieved usage for {len(results)} tablespaces")
            
            # Add computed fields for each tablespace
            for row in results:
                row['SEVERITY'] = self._assess_severity(row['USAGE_PERCENT'])
                row['RECOMMENDED_ACTION'] = self._generate_recommendation(row)
                row['PROJECTED_FULL_DATE'] = self._estimate_full_date(row)
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving tablespace usage: {e}")
            raise
    
    def get_tablespace_growth_trend(self, tablespace_name: Optional[str] = None, 
                                   days_back: int = 30) -> List[Dict[str, Any]]:
        """
        Analyze tablespace growth trends over time.
        
        This method analyzes historical growth patterns by examining
        AWR (Automatic Workload Repository) statistics if available.
        
        Args:
            tablespace_name: Specific tablespace to analyze (None for all)
            days_back: Number of days to look back for trend analysis
            
        Returns:
            List of dictionaries containing growth trend data
            
        Example:
            trends = monitor.get_tablespace_growth_trend('USERS', days_back=7)
            for trend in trends:
                print(f"Growth rate: {trend['growth_mb_per_day']} MB/day")
        """
        logger.info(f"Analyzing growth trends for {tablespace_name or 'all tablespaces'}")
        
        # Query to analyze growth from DBA_HIST_TBSPC_SPACE_USAGE
        # Note: This requires AWR/Diagnostic Pack license
        query = """
            WITH tablespace_history AS (
                SELECT 
                    tablespace_name,
                    snap_id,
                    tablespace_size * dt.block_size / 1024 / 1024 as size_mb,
                    tablespace_usedsize * dt.block_size / 1024 / 1024 as used_mb,
                    s.begin_interval_time
                FROM 
                    dba_hist_tbspc_space_usage h
                    JOIN dba_tablespaces dt ON h.tablespace_name = dt.tablespace_name
                    JOIN dba_hist_snapshot s ON h.snap_id = s.snap_id
                WHERE 
                    s.begin_interval_time >= SYSDATE - :days_back
                    AND (:ts_name IS NULL OR h.tablespace_name = :ts_name)
            ),
            first_last AS (
                SELECT 
                    tablespace_name,
                    MIN(begin_interval_time) as first_time,
                    MAX(begin_interval_time) as last_time,
                    MIN(used_mb) as first_used_mb,
                    MAX(used_mb) as last_used_mb
                FROM tablespace_history
                GROUP BY tablespace_name
            )
            SELECT 
                tablespace_name,
                first_time,
                last_time,
                first_used_mb,
                last_used_mb,
                last_used_mb - first_used_mb as growth_mb,
                ROUND((last_used_mb - first_used_mb) / 
                      NULLIF(EXTRACT(DAY FROM (last_time - first_time)), 0), 2) as growth_mb_per_day,
                ROUND(((last_used_mb - first_used_mb) / NULLIF(first_used_mb, 0)) * 100, 2) as growth_percent
            FROM first_last
            WHERE last_time > first_time
            ORDER BY growth_mb_per_day DESC
        """
        
        try:
            params = {
                'days_back': days_back,
                'ts_name': tablespace_name
            }
            results = self.db.execute_query(query, params)
            logger.info(f"Retrieved growth trends for {len(results)} tablespaces")
            return results
            
        except Exception as e:
            # AWR views might not be available or licensed
            logger.warning(f"Unable to retrieve growth trends (AWR may not be available): {e}")
            return []
    
    def get_top_space_consumers(self, tablespace_name: str, top_n: int = 10) -> List[Dict[str, Any]]:
        """
        Identify top space-consuming objects in a tablespace.
        
        Args:
            tablespace_name: Name of the tablespace to analyze
            top_n: Number of top consumers to return
            
        Returns:
            List of dictionaries containing object space usage
            
        Example:
            consumers = monitor.get_top_space_consumers('USERS', top_n=5)
            for obj in consumers:
                print(f"{obj['OWNER']}.{obj['OBJECT_NAME']}: {obj['SIZE_MB']} MB")
        """
        logger.info(f"Finding top {top_n} space consumers in {tablespace_name}")
        
        query = """
            SELECT 
                owner,
                segment_name as object_name,
                segment_type as object_type,
                ROUND(bytes/1024/1024, 2) as size_mb,
                ROUND(bytes/1024/1024/1024, 2) as size_gb,
                tablespace_name,
                ROUND((bytes / SUM(bytes) OVER (PARTITION BY tablespace_name)) * 100, 2) as percent_of_tablespace
            FROM 
                dba_segments
            WHERE 
                tablespace_name = :tablespace_name
            ORDER BY 
                bytes DESC
            FETCH FIRST :top_n ROWS ONLY
        """
        
        try:
            params = {
                'tablespace_name': tablespace_name,
                'top_n': top_n
            }
            results = self.db.execute_query(query, params)
            logger.info(f"Found {len(results)} top space consumers")
            return results
            
        except Exception as e:
            logger.error(f"Error finding top space consumers: {e}")
            raise
    
    def _assess_severity(self, usage_percent: float) -> str:
        """
        Assess severity level based on usage percentage.
        
        Args:
            usage_percent: Current usage percentage
            
        Returns:
            str: Severity level ('info', 'warning', or 'critical')
            
        Example:
            severity = self._assess_severity(92.5)  # Returns 'warning'
        """
        if usage_percent >= self.critical_threshold:
            return 'critical'
        elif usage_percent >= self.alert_threshold:
            return 'warning'
        else:
            return 'info'
    
    def _generate_recommendation(self, tablespace_info: Dict[str, Any]) -> str:
        """
        Generate DBA recommendation based on tablespace usage.
        
        Args:
            tablespace_info: Dictionary containing tablespace details
            
        Returns:
            str: Recommended action for DBA
            
        Example:
            recommendation = self._generate_recommendation(ts_info)
        """
        ts_name = tablespace_info['TABLESPACE_NAME']
        usage_percent = tablespace_info['USAGE_PERCENT']
        autoextensible = tablespace_info['AUTOEXTENSIBLE']
        extendable_mb = tablespace_info.get('EXTENDABLE_MB', 0)
        free_mb = tablespace_info['FREE_MB']
        
        recommendation = f"Tablespace {ts_name} is at {usage_percent}% utilization. "
        
        # Critical recommendations
        if usage_percent >= self.critical_threshold:
            recommendation += "⚠️ CRITICAL: Immediate action required! "
            
            if autoextensible == 'YES' and extendable_mb > 0:
                recommendation += f"Auto-extend is enabled with {extendable_mb:.2f} MB available for expansion. "
                recommendation += "Monitor closely as it will extend automatically. "
            else:
                recommendation += "Auto-extend is NOT enabled or at maximum size. "
                recommendation += "URGENT ACTIONS: "
                recommendation += "1) Add datafile: ALTER TABLESPACE {ts_name} ADD DATAFILE SIZE 1G AUTOEXTEND ON; "
                recommendation += "2) Or enable auto-extend on existing files; "
                recommendation += "3) Or archive/purge old data; "
                recommendation += "4) Consider reorganizing fragmented objects."
        
        # Warning recommendations
        elif usage_percent >= self.alert_threshold:
            recommendation += "⚠️ WARNING: Plan capacity expansion soon. "
            
            if autoextensible == 'YES' and extendable_mb > 0:
                recommendation += f"Auto-extend available: {extendable_mb:.2f} MB remaining capacity. "
            else:
                recommendation += "Consider: "
                recommendation += "1) Enable auto-extend on datafiles; "
                recommendation += "2) Add new datafile; "
                recommendation += "3) Review and archive old data; "
                recommendation += "4) Check for space waste (unused indexes, LOBs)."
        
        # Info recommendations
        else:
            recommendation += "✅ Usage is within normal range. "
            recommendation += f"Free space: {free_mb:.2f} MB. Continue monitoring."
        
        return recommendation
    
    def _estimate_full_date(self, tablespace_info: Dict[str, Any], 
                           growth_rate_mb_per_day: Optional[float] = None) -> Optional[str]:
        """
        Estimate when tablespace will reach 100% based on growth rate.
        
        Args:
            tablespace_info: Dictionary containing tablespace details
            growth_rate_mb_per_day: Growth rate in MB per day (if known)
            
        Returns:
            str: Estimated date when tablespace will be full, or None
            
        Example:
            full_date = self._estimate_full_date(ts_info, growth_rate=50.0)
        """
        if not growth_rate_mb_per_day or growth_rate_mb_per_day <= 0:
            return None
        
        free_mb = tablespace_info['FREE_MB']
        extendable_mb = tablespace_info.get('EXTENDABLE_MB', 0)
        
        # Calculate total available space
        total_available_mb = free_mb + extendable_mb
        
        # Calculate days until full
        days_until_full = total_available_mb / growth_rate_mb_per_day
        
        # Calculate estimated date
        estimated_date = datetime.now() + timedelta(days=days_until_full)
        
        return estimated_date.strftime('%Y-%m-%d')
    
    def generate_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive tablespace monitoring report.
        
        Returns:
            Dictionary containing complete tablespace analysis with:
            - Current usage for all tablespaces
            - Growth trends (if available)
            - Severity breakdown
            - Detailed recommendations
            
        Example:
            report = monitor.generate_report()
            print(f"Total tablespaces: {report['summary']['total_tablespaces']}")
            print(f"Critical: {report['summary']['critical_count']}")
        """
        logger.info("Generating tablespace monitoring report")
        
        try:
            # Get current usage
            tablespaces = self.get_tablespace_usage()
            
            # Calculate summary statistics
            total_tablespaces = len(tablespaces)
            critical_count = sum(1 for ts in tablespaces if ts['SEVERITY'] == 'critical')
            warning_count = sum(1 for ts in tablespaces if ts['SEVERITY'] == 'warning')
            info_count = sum(1 for ts in tablespaces if ts['SEVERITY'] == 'info')
            
            # Calculate overall usage
            total_allocated_mb = sum(ts['TOTAL_MB'] for ts in tablespaces)
            total_used_mb = sum(ts['USED_MB'] for ts in tablespaces)
            overall_usage_percent = (total_used_mb / total_allocated_mb * 100) if total_allocated_mb > 0 else 0
            
            # Build report structure
            report = {
                'status': 'success',
                'action': 'tablespace_monitoring',
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_tablespaces': total_tablespaces,
                    'critical_count': critical_count,
                    'warning_count': warning_count,
                    'info_count': info_count,
                    'overall_usage_percent': round(overall_usage_percent, 2),
                    'total_allocated_gb': round(total_allocated_mb / 1024, 2),
                    'total_used_gb': round(total_used_mb / 1024, 2),
                    'alert_threshold': self.alert_threshold,
                    'critical_threshold': self.critical_threshold
                },
                'data': []
            }
            
            # Add detailed tablespace data
            for ts in tablespaces:
                # Try to get growth trends
                growth_trends = self.get_tablespace_growth_trend(ts['TABLESPACE_NAME'], days_back=7)
                growth_rate = None
                if growth_trends:
                    growth_rate = growth_trends[0].get('GROWTH_MB_PER_DAY')
                
                # Get top consumers for critical/warning tablespaces
                top_consumers = []
                if ts['SEVERITY'] in ['critical', 'warning']:
                    top_consumers = self.get_top_space_consumers(ts['TABLESPACE_NAME'], top_n=5)
                
                report['data'].append({
                    'metric': 'tablespace_usage',
                    'tablespace_name': ts['TABLESPACE_NAME'],
                    'current_value': f"{ts['USAGE_PERCENT']}%",
                    'baseline_value': f"{self.alert_threshold}% (warning threshold)",
                    'severity': ts['SEVERITY'],
                    'total_mb': ts['TOTAL_MB'],
                    'used_mb': ts['USED_MB'],
                    'free_mb': ts['FREE_MB'],
                    'autoextensible': ts['AUTOEXTENSIBLE'],
                    'extendable_mb': ts['EXTENDABLE_MB'],
                    'datafile_count': ts['DATAFILE_COUNT'],
                    'growth_rate_mb_per_day': growth_rate,
                    'projected_full_date': self._estimate_full_date(ts, growth_rate) if growth_rate else None,
                    'top_consumers': top_consumers,
                    'anomaly_reason': self._generate_anomaly_reason(ts),
                    'recommended_action': ts['RECOMMENDED_ACTION']
                })
            
            # Add summary message
            if critical_count > 0:
                report['message'] = f"⚠️ CRITICAL: {critical_count} tablespace(s) above {self.critical_threshold}% threshold require immediate attention!"
            elif warning_count > 0:
                report['message'] = f"⚠️ WARNING: {warning_count} tablespace(s) above {self.alert_threshold}% threshold."
            else:
                report['message'] = f"✅ All {total_tablespaces} tablespaces are within normal thresholds."
            
            logger.info(f"Report generated: {report['message']}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating tablespace report: {e}")
            return {
                'status': 'error',
                'action': 'tablespace_monitoring',
                'timestamp': datetime.now().isoformat(),
                'message': f"Error generating report: {str(e)}"
            }
    
    def _generate_anomaly_reason(self, tablespace_info: Dict[str, Any]) -> str:
        """
        Generate human-readable anomaly reason.
        
        Args:
            tablespace_info: Dictionary containing tablespace details
            
        Returns:
            str: Description of why this is an anomaly
        """
        usage = tablespace_info['USAGE_PERCENT']
        ts_name = tablespace_info['TABLESPACE_NAME']
        severity = tablespace_info['SEVERITY']
        
        if severity == 'critical':
            return f"Tablespace {ts_name} usage ({usage}%) exceeds critical threshold ({self.critical_threshold}%)"
        elif severity == 'warning':
            return f"Tablespace {ts_name} usage ({usage}%) exceeds warning threshold ({self.alert_threshold}%)"
        else:
            return f"Tablespace {ts_name} usage is normal ({usage}%)"


# Example usage and testing
if __name__ == '__main__':
    print("Tablespace Monitor - Test")
    print("=" * 60)
    
    try:
        with OracleConnection() as db:
            monitor = TablespaceMonitor(db)
            
            print(f"\n🔍 Monitoring tablespaces (alert: {monitor.alert_threshold}%, critical: {monitor.critical_threshold}%)...")
            report = monitor.generate_report()
            
            print(f"\n📊 Summary:")
            print(f"   Total tablespaces: {report['summary']['total_tablespaces']}")
            print(f"   Critical: {report['summary']['critical_count']}")
            print(f"   Warning: {report['summary']['warning_count']}")
            print(f"   Info: {report['summary']['info_count']}")
            print(f"   Overall usage: {report['summary']['overall_usage_percent']}%")
            print(f"   Total allocated: {report['summary']['total_allocated_gb']} GB")
            
            if report['data']:
                print(f"\n📁 Tablespace Details:")
                for item in report['data'][:10]:  # Show top 10
                    print(f"\n   • {item['tablespace_name']}")
                    print(f"     Usage: {item['current_value']} ({item['severity'].upper()})")
                    print(f"     Size: {item['total_mb']:.2f} MB (Used: {item['used_mb']:.2f} MB, Free: {item['free_mb']:.2f} MB)")
                    print(f"     Auto-extend: {item['autoextensible']}")
                    if item['growth_rate_mb_per_day']:
                        print(f"     Growth: {item['growth_rate_mb_per_day']:.2f} MB/day")
                    if item['severity'] in ['critical', 'warning']:
                        print(f"     ⚠️  {item['anomaly_reason']}")
            
            print(f"\n✅ Test completed successfully!")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
