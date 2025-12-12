"""
Unit Tests for Anomaly Detection Module

Test Steps:
1. Run: pytest tests/test_anomaly_detector.py -v
2. Verify baseline calculation and anomaly detection logic
3. Check Z-score calculations and severity assessment

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from anomaly_detector import AnomalyDetector


@pytest.fixture
def detector():
    """Fixture to provide anomaly detector"""
    return AnomalyDetector(window_size=20, zscore_threshold=2.0)


class TestAnomalyDetector:
    """Test cases for AnomalyDetector class"""
    
    def test_initialization(self, detector):
        """Test detector initialization"""
        assert detector.window_size == 20
        assert detector.zscore_threshold == 2.0
        assert len(detector.baseline_storage) == 0
    
    def test_add_metric_sample(self, detector):
        """Test adding metric samples"""
        detector.add_metric_sample('test_metric', 100.0)
        assert 'test_metric' in detector.baseline_storage
        assert len(detector.baseline_storage['test_metric']) == 1
    
    def test_baseline_calculation(self, detector):
        """Test baseline statistics calculation"""
        # Add normal values
        values = [70, 72, 71, 73, 72, 71, 74, 72, 73, 71]
        for val in values:
            detector.add_metric_sample('test_metric', val)
        
        stats = detector.get_baseline_stats('test_metric')
        assert stats is not None
        assert 'mean' in stats
        assert 'stddev' in stats
        assert 70 <= stats['mean'] <= 74
    
    def test_zscore_calculation(self, detector):
        """Test Z-score calculation"""
        # Build baseline with normal values
        normal_values = [72, 73, 71, 74, 72, 73, 75, 74, 73, 72]
        for val in normal_values:
            detector.add_metric_sample('test_metric', val)
        
        # Calculate Z-score for normal value
        zscore = detector.calculate_zscore('test_metric', 73)
        assert zscore is not None
        assert abs(zscore) < 1.0  # Should be close to mean
        
        # Calculate Z-score for anomalous value
        zscore_anomaly = detector.calculate_zscore('test_metric', 95)
        assert zscore_anomaly is not None
        assert abs(zscore_anomaly) > 2.0  # Should be far from mean
    
    def test_anomaly_detection(self, detector):
        """Test anomaly detection logic"""
        # Build baseline
        normal_values = [72, 73, 71, 74, 72, 73, 75, 74, 73, 72]
        for val in normal_values:
            detector.add_metric_sample('test_metric', val)
        
        # Test normal value
        is_anomaly, score = detector.is_anomaly('test_metric', 73)
        assert is_anomaly == False
        
        # Test anomalous value
        is_anomaly, score = detector.is_anomaly('test_metric', 95)
        assert is_anomaly == True
        assert score > 2.0
    
    def test_severity_assessment(self, detector):
        """Test severity level assessment"""
        severity_low = detector.assess_anomaly_severity(2.6, 'tablespace')
        assert severity_low == 'warning'
        
        severity_high = detector.assess_anomaly_severity(4.5, 'tablespace')
        assert severity_high == 'critical'
    
    def test_record_anomaly(self, detector):
        """Test anomaly recording"""
        detector.record_anomaly(
            'test_metric',
            95.0,
            73.0,
            'warning',
            'Test anomaly',
            'Test action'
        )
        
        assert len(detector.anomaly_history) == 1
        assert detector.anomaly_history[0]['metric_name'] == 'test_metric'
    
    def test_prioritize_anomalies(self, detector):
        """Test anomaly prioritization"""
        anomalies = [
            {
                'metric_name': 'tablespace_usage_critical',
                'severity': 'critical',
                'timestamp': '2025-12-12T10:00:00'
            },
            {
                'metric_name': 'connection_usage_warning',
                'severity': 'warning',
                'timestamp': '2025-12-12T10:05:00'
            },
            {
                'metric_name': 'other_metric_info',
                'severity': 'info',
                'timestamp': '2025-12-12T10:10:00'
            }
        ]
        
        prioritized = detector.prioritize_anomalies(anomalies)
        assert len(prioritized) == 3
        # Critical should be first
        assert prioritized[0]['severity'] == 'critical'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
