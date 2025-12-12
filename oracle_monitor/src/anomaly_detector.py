"""
Anomaly Detection Module for Oracle Performance Monitoring System

This module performs statistical anomaly detection:
- Maintains historical baselines for metrics
- Detects deviations from normal patterns
- Uses statistical thresholds (mean, standard deviation)
- Prioritizes anomalies by service impact
- Stores anomaly history for learning

Module Usage:
    from anomaly_detector import AnomalyDetector
    
    detector = AnomalyDetector()
    
    # Add historical data
    detector.add_metric_sample('tablespace_usage_USERS', 75.5)
    
    # Check for anomaly
    is_anomaly, score = detector.is_anomaly('tablespace_usage_USERS', 92.0)
    if is_anomaly:
        print(f"Anomaly detected! Score: {score}")

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
import json
import os
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
import statistics

# Configure logging
logger = logging.getLogger(__name__)


class AnomalyDetector:
    """
    Statistical Anomaly Detection for Oracle metrics.
    
    This class maintains rolling windows of historical metric values
    and detects anomalies using statistical methods:
    - Z-score based detection
    - Moving averages
    - Threshold-based alerts
    - Anomaly scoring and prioritization
    
    Attributes:
        baseline_storage: Dictionary storing historical metric values
        anomaly_history: List of detected anomalies
        window_size: Number of samples to keep for baseline calculation
    """
    
    # Default configuration
    DEFAULT_WINDOW_SIZE = 100  # Number of samples to keep per metric
    DEFAULT_ZSCORE_THRESHOLD = 2.5  # Standard deviations for anomaly detection
    ANOMALY_HISTORY_FILE = 'logs/anomaly_history.json'
    BASELINE_STORAGE_FILE = 'logs/baseline_storage.json'
    
    def __init__(self, window_size: int = DEFAULT_WINDOW_SIZE,
                 zscore_threshold: float = DEFAULT_ZSCORE_THRESHOLD):
        """
        Initialize the Anomaly Detector.
        
        Args:
            window_size: Number of historical samples to maintain per metric
            zscore_threshold: Z-score threshold for anomaly detection
            
        Example:
            detector = AnomalyDetector(window_size=50, zscore_threshold=3.0)
        """
        self.window_size = window_size
        self.zscore_threshold = zscore_threshold
        
        # Storage for metric baselines (rolling windows)
        # Format: {metric_name: deque([value1, value2, ...])}
        self.baseline_storage: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=self.window_size)
        )
        
        # Storage for anomaly history
        # Format: [{timestamp, metric, value, baseline, score, severity, ...}]
        self.anomaly_history: List[Dict[str, Any]] = []
        
        # Load existing data if available
        self._load_from_disk()
        
        logger.info(f"Initialized AnomalyDetector (window: {window_size}, z-score: {zscore_threshold})")
    
    def add_metric_sample(self, metric_name: str, value: float,
                         timestamp: Optional[datetime] = None) -> None:
        """
        Add a new metric sample to the baseline storage.
        
        This method maintains a rolling window of historical values
        for each metric to calculate dynamic baselines.
        
        Args:
            metric_name: Name of the metric (e.g., 'tablespace_usage_USERS')
            value: Numeric value of the metric
            timestamp: Optional timestamp (defaults to now)
            
        Example:
            detector.add_metric_sample('connection_usage_percent', 65.5)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Add value to rolling window
        self.baseline_storage[metric_name].append({
            'value': value,
            'timestamp': timestamp.isoformat()
        })
        
        logger.debug(f"Added sample for {metric_name}: {value}")
    
    def get_baseline_stats(self, metric_name: str) -> Optional[Dict[str, float]]:
        """
        Calculate baseline statistics for a metric.
        
        Args:
            metric_name: Name of the metric
            
        Returns:
            Dictionary containing statistical measures, or None if insufficient data
            
        Example:
            stats = detector.get_baseline_stats('tablespace_usage_USERS')
            print(f"Mean: {stats['mean']}, StdDev: {stats['stddev']}")
        """
        if metric_name not in self.baseline_storage:
            return None
        
        samples = self.baseline_storage[metric_name]
        
        # Need at least 3 samples for meaningful statistics
        if len(samples) < 3:
            logger.debug(f"Insufficient samples for {metric_name}: {len(samples)}")
            return None
        
        # Extract values
        values = [sample['value'] for sample in samples]
        
        # Calculate statistics
        try:
            mean = statistics.mean(values)
            stddev = statistics.stdev(values) if len(values) > 1 else 0
            median = statistics.median(values)
            min_val = min(values)
            max_val = max(values)
            
            return {
                'mean': mean,
                'stddev': stddev,
                'median': median,
                'min': min_val,
                'max': max_val,
                'sample_count': len(values)
            }
        except Exception as e:
            logger.error(f"Error calculating baseline stats for {metric_name}: {e}")
            return None
    
    def calculate_zscore(self, metric_name: str, value: float) -> Optional[float]:
        """
        Calculate Z-score for a metric value.
        
        Z-score indicates how many standard deviations away from the mean
        a value is. Values beyond threshold (e.g., ±2.5) are anomalies.
        
        Args:
            metric_name: Name of the metric
            value: Current value to evaluate
            
        Returns:
            Z-score value, or None if insufficient baseline data
            
        Example:
            zscore = detector.calculate_zscore('connection_usage', 95.0)
            if abs(zscore) > 2.5:
                print("Anomaly detected!")
        """
        stats = self.get_baseline_stats(metric_name)
        
        if stats is None or stats['stddev'] == 0:
            return None
        
        # Z-score = (value - mean) / stddev
        zscore = (value - stats['mean']) / stats['stddev']
        
        return zscore
    
    def is_anomaly(self, metric_name: str, value: float,
                   custom_threshold: Optional[float] = None) -> Tuple[bool, float]:
        """
        Check if a metric value is anomalous.
        
        Args:
            metric_name: Name of the metric
            value: Current value to evaluate
            custom_threshold: Optional custom Z-score threshold
            
        Returns:
            Tuple of (is_anomaly, anomaly_score)
            - is_anomaly: True if value is anomalous
            - anomaly_score: Absolute Z-score value (higher = more anomalous)
            
        Example:
            is_anomaly, score = detector.is_anomaly('tablespace_usage', 92.0)
            if is_anomaly:
                print(f"Anomaly detected with score {score:.2f}")
        """
        threshold = custom_threshold if custom_threshold is not None else self.zscore_threshold
        
        # Calculate Z-score
        zscore = self.calculate_zscore(metric_name, value)
        
        # If we don't have enough baseline data, can't determine anomaly
        if zscore is None:
            return False, 0.0
        
        # Check if absolute Z-score exceeds threshold
        anomaly_score = abs(zscore)
        is_anomalous = anomaly_score > threshold
        
        logger.debug(f"Anomaly check for {metric_name}: value={value}, zscore={zscore:.2f}, anomaly={is_anomalous}")
        
        return is_anomalous, anomaly_score
    
    def assess_anomaly_severity(self, anomaly_score: float,
                               metric_type: str = 'general') -> str:
        """
        Assess severity level based on anomaly score.
        
        Args:
            anomaly_score: Absolute Z-score value
            metric_type: Type of metric (affects severity thresholds)
            
        Returns:
            str: Severity level ('info', 'warning', or 'critical')
            
        Example:
            severity = detector.assess_anomaly_severity(3.5, 'tablespace')
        """
        # Severity thresholds based on Z-score
        if metric_type in ['tablespace', 'connection']:
            # More sensitive for resource-related metrics
            if anomaly_score >= 4.0:
                return 'critical'
            elif anomaly_score >= 2.5:
                return 'warning'
            else:
                return 'info'
        else:
            # General thresholds
            if anomaly_score >= 5.0:
                return 'critical'
            elif anomaly_score >= 3.0:
                return 'warning'
            else:
                return 'info'
    
    def record_anomaly(self, metric_name: str, current_value: float,
                      baseline_value: float, severity: str,
                      anomaly_reason: str, recommended_action: str,
                      additional_context: Optional[Dict[str, Any]] = None) -> None:
        """
        Record a detected anomaly for history and learning.
        
        Args:
            metric_name: Name of the metric
            current_value: Current anomalous value
            baseline_value: Expected baseline value
            severity: Severity level ('info', 'warning', 'critical')
            anomaly_reason: Human-readable reason
            recommended_action: Suggested DBA action
            additional_context: Optional additional information
            
        Example:
            detector.record_anomaly(
                'tablespace_usage_USERS', 
                92.5, 
                75.0, 
                'warning',
                'Usage exceeds threshold',
                'Add datafile or enable auto-extend'
            )
        """
        anomaly_record = {
            'timestamp': datetime.now().isoformat(),
            'metric_name': metric_name,
            'current_value': current_value,
            'baseline_value': baseline_value,
            'severity': severity,
            'anomaly_reason': anomaly_reason,
            'recommended_action': recommended_action
        }
        
        # Add additional context if provided
        if additional_context:
            anomaly_record.update(additional_context)
        
        # Add to history
        self.anomaly_history.append(anomaly_record)
        
        # Keep only recent history (last 1000 anomalies)
        if len(self.anomaly_history) > 1000:
            self.anomaly_history = self.anomaly_history[-1000:]
        
        logger.info(f"Recorded anomaly: {metric_name} = {current_value} (severity: {severity})")
    
    def get_anomaly_history(self, metric_name: Optional[str] = None,
                           hours_back: int = 24,
                           severity_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve anomaly history with optional filtering.
        
        Args:
            metric_name: Filter by specific metric (None for all)
            hours_back: Number of hours to look back
            severity_filter: Filter by severity ('critical', 'warning', 'info')
            
        Returns:
            List of anomaly records matching the filters
            
        Example:
            # Get critical anomalies in last 6 hours
            critical = detector.get_anomaly_history(
                hours_back=6, 
                severity_filter='critical'
            )
        """
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        filtered_history = []
        for anomaly in self.anomaly_history:
            # Parse timestamp
            try:
                anomaly_time = datetime.fromisoformat(anomaly['timestamp'])
            except:
                continue
            
            # Check time filter
            if anomaly_time < cutoff_time:
                continue
            
            # Check metric filter
            if metric_name and anomaly.get('metric_name') != metric_name:
                continue
            
            # Check severity filter
            if severity_filter and anomaly.get('severity') != severity_filter:
                continue
            
            filtered_history.append(anomaly)
        
        logger.debug(f"Retrieved {len(filtered_history)} anomalies from history")
        return filtered_history
    
    def prioritize_anomalies(self, anomalies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Prioritize anomalies by potential service impact.
        
        Args:
            anomalies: List of anomaly records
            
        Returns:
            Sorted list of anomalies (highest priority first)
            
        Example:
            prioritized = detector.prioritize_anomalies(anomaly_list)
            for anomaly in prioritized[:5]:  # Top 5
                print(f"{anomaly['metric_name']}: {anomaly['severity']}")
        """
        # Priority scores
        severity_scores = {
            'critical': 100,
            'warning': 50,
            'info': 10
        }
        
        metric_type_scores = {
            'tablespace': 30,
            'connection': 25,
            'blocked_session': 20,
            'performance': 15
        }
        
        # Calculate priority score for each anomaly
        scored_anomalies = []
        for anomaly in anomalies:
            score = 0
            
            # Add severity score
            severity = anomaly.get('severity', 'info')
            score += severity_scores.get(severity, 0)
            
            # Add metric type score
            metric_name = anomaly.get('metric_name', '')
            for metric_type, type_score in metric_type_scores.items():
                if metric_type in metric_name.lower():
                    score += type_score
                    break
            
            # Add recency score (more recent = higher priority)
            try:
                anomaly_time = datetime.fromisoformat(anomaly['timestamp'])
                hours_ago = (datetime.now() - anomaly_time).total_seconds() / 3600
                recency_score = max(0, 20 - hours_ago)  # Up to 20 points for very recent
                score += recency_score
            except:
                pass
            
            scored_anomalies.append({
                'anomaly': anomaly,
                'priority_score': score
            })
        
        # Sort by priority score (descending)
        scored_anomalies.sort(key=lambda x: x['priority_score'], reverse=True)
        
        # Return just the anomalies (without scores)
        prioritized = [item['anomaly'] for item in scored_anomalies]
        
        logger.info(f"Prioritized {len(prioritized)} anomalies")
        return prioritized
    
    def _save_to_disk(self) -> None:
        """
        Save baseline storage and anomaly history to disk.
        
        Persists data for future use and learning.
        """
        try:
            # Ensure logs directory exists
            os.makedirs('logs', exist_ok=True)
            
            # Save baseline storage
            baseline_data = {}
            for metric_name, samples in self.baseline_storage.items():
                baseline_data[metric_name] = list(samples)
            
            with open(self.BASELINE_STORAGE_FILE, 'w') as f:
                json.dump(baseline_data, f, indent=2)
            
            # Save anomaly history
            with open(self.ANOMALY_HISTORY_FILE, 'w') as f:
                json.dump(self.anomaly_history, f, indent=2)
            
            logger.debug("Saved anomaly detector data to disk")
            
        except Exception as e:
            logger.error(f"Error saving to disk: {e}")
    
    def _load_from_disk(self) -> None:
        """
        Load baseline storage and anomaly history from disk.
        
        Restores previously saved data for continuity.
        """
        try:
            # Load baseline storage
            if os.path.exists(self.BASELINE_STORAGE_FILE):
                with open(self.BASELINE_STORAGE_FILE, 'r') as f:
                    baseline_data = json.load(f)
                
                for metric_name, samples in baseline_data.items():
                    self.baseline_storage[metric_name] = deque(samples, maxlen=self.window_size)
                
                logger.info(f"Loaded baseline data for {len(baseline_data)} metrics")
            
            # Load anomaly history
            if os.path.exists(self.ANOMALY_HISTORY_FILE):
                with open(self.ANOMALY_HISTORY_FILE, 'r') as f:
                    self.anomaly_history = json.load(f)
                
                logger.info(f"Loaded {len(self.anomaly_history)} anomalies from history")
                
        except Exception as e:
            logger.warning(f"Could not load from disk: {e}")
    
    def __del__(self):
        """
        Destructor - save data when object is destroyed.
        """
        self._save_to_disk()


# Example usage and testing
if __name__ == '__main__':
    print("Anomaly Detector - Test")
    print("=" * 60)
    
    # Create detector
    detector = AnomalyDetector(window_size=20, zscore_threshold=2.0)
    
    # Simulate historical data for tablespace usage
    print("\n📊 Building baseline for tablespace_usage_USERS...")
    normal_values = [72, 73, 71, 74, 72, 73, 75, 74, 73, 72, 
                    71, 73, 74, 72, 73, 74, 75, 73, 72, 74]
    
    for value in normal_values:
        detector.add_metric_sample('tablespace_usage_USERS', value)
    
    # Get baseline stats
    stats = detector.get_baseline_stats('tablespace_usage_USERS')
    if stats:
        print(f"   Mean: {stats['mean']:.2f}%")
        print(f"   StdDev: {stats['stddev']:.2f}")
        print(f"   Range: {stats['min']:.2f}% - {stats['max']:.2f}%")
    
    # Test normal value
    print("\n✅ Testing normal value (74%)...")
    is_anomaly, score = detector.is_anomaly('tablespace_usage_USERS', 74)
    print(f"   Anomaly: {is_anomaly}, Score: {score:.2f}")
    
    # Test anomalous value
    print("\n⚠️  Testing anomalous value (92%)...")
    is_anomaly, score = detector.is_anomaly('tablespace_usage_USERS', 92)
    print(f"   Anomaly: {is_anomaly}, Score: {score:.2f}")
    
    if is_anomaly:
        severity = detector.assess_anomaly_severity(score, 'tablespace')
        print(f"   Severity: {severity.upper()}")
        
        detector.record_anomaly(
            'tablespace_usage_USERS',
            92.0,
            stats['mean'],
            severity,
            'Tablespace usage significantly exceeds baseline',
            'Consider adding datafile or enabling auto-extend'
        )
    
    # Show anomaly history
    history = detector.get_anomaly_history()
    print(f"\n📜 Anomaly history: {len(history)} records")
    
    print("\n✅ Test completed successfully!")
