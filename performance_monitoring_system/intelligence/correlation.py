from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime
from enum import Enum


class CorrelationType(Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    CAUSAL = "causal"
    NONE = "none"


@dataclass
class CorrelationResult:
    metric1: str
    metric2: str
    correlation_type: CorrelationType
    correlation_coefficient: float
    p_value: float
    is_significant: bool
    anomaly_overlap: float
    timestamp: datetime
    
    def to_dict(self) -> dict:
        return {
            'metric1': self.metric1,
            'metric2': self.metric2,
            'correlation_type': self.correlation_type.value,
            'correlation_coefficient': self.correlation_coefficient,
            'p_value': self.p_value,
            'is_significant': self.is_significant,
            'anomaly_overlap': self.anomaly_overlap,
            'timestamp': self.timestamp.isoformat()
        }


@dataclass
class MultiMetricAlert:
    alert_id: str
    metrics: List[str]
    severity: str
    timestamp: datetime
    correlation: CorrelationResult
    description: str
    possible_causes: List[str]
    recommended_actions: List[str]
    
    def to_dict(self) -> dict:
        return {
            'alert_id': self.alert_id,
            'metrics': self.metrics,
            'severity': self.severity,
            'timestamp': self.timestamp.isoformat(),
            'correlation': self.correlation.to_dict(),
            'description': self.description,
            'possible_causes': self.possible_causes,
            'recommended_actions': self.recommended_actions
        }


class CorrelationAnalyzer:
    
    def __init__(
        self,
        correlation_threshold: float = 0.7,
        significance_level: float = 0.05,
        min_anomaly_overlap: float = 0.3
    ):
        self.correlation_threshold = correlation_threshold
        self.significance_level = significance_level
        self.min_anomaly_overlap = min_anomaly_overlap
        
        self._correlation_cache: Dict[Tuple[str, str], CorrelationResult] = {}
        self._correlation_history: List[CorrelationResult] = []
        self._multi_metric_alerts: List[MultiMetricAlert] = []
        self._alert_counter = 0
    
    def analyze_correlation(
        self,
        df: pd.DataFrame,
        metric1: str,
        metric2: str,
        anomaly_flags1: pd.Series = None,
        anomaly_flags2: pd.Series = None
    ) -> CorrelationResult:
        cache_key = (metric1, metric2)
        reverse_key = (metric2, metric1)
        
        if reverse_key in self._correlation_cache:
            cached = self._correlation_cache[reverse_key]
            return CorrelationResult(
                metric1=metric1,
                metric2=metric2,
                correlation_type=cached.correlation_type,
                correlation_coefficient=cached.correlation_coefficient,
                p_value=cached.p_value,
                is_significant=cached.is_significant,
                anomaly_overlap=cached.anomaly_overlap,
                timestamp=cached.timestamp
            )
        
        if cache_key in self._correlation_cache:
            return self._correlation_cache[cache_key]
        
        values1 = df[metric1].dropna()
        values2 = df[metric2].dropna()
        
        min_len = min(len(values1), len(values2))
        values1 = values1.iloc[:min_len]
        values2 = values2.iloc[:min_len]
        
        if values1.std() == 0 or values2.std() == 0:
            coefficient = 0.0
            p_value = 1.0
        else:
            correlation = values1.corr(values2)
            coefficient = correlation if not np.isnan(correlation) else 0.0
            
            n = len(values1)
            if n > 2 and abs(coefficient) < 1:
                t_stat = coefficient * np.sqrt((n - 2) / (1 - coefficient ** 2))
                from scipy import stats
                p_value = 2 * (1 - stats.t.cdf(abs(t_stat), n - 2))
            else:
                p_value = 0.0
        
        if abs(coefficient) < 0.3:
            corr_type = CorrelationType.NONE
        elif coefficient > 0:
            corr_type = CorrelationType.POSITIVE
        else:
            corr_type = CorrelationType.NEGATIVE
        
        overlap = 0.0
        if anomaly_flags1 is not None and anomaly_flags2 is not None:
            flags1 = anomaly_flags1.iloc[:min_len]
            flags2 = anomaly_flags2.iloc[:min_len]
            
            if len(flags1) > 0:
                overlap = (flags1 & flags2).sum() / max(flags1.sum(), 1)
        
        is_significant = (
            abs(coefficient) >= self.correlation_threshold and
            p_value < self.significance_level
        )
        
        result = CorrelationResult(
            metric1=metric1,
            metric2=metric2,
            correlation_type=corr_type,
            correlation_coefficient=coefficient,
            p_value=p_value,
            is_significant=is_significant,
            anomaly_overlap=overlap,
            timestamp=datetime.now()
        )
        
        self._correlation_cache[cache_key] = result
        self._correlation_history.append(result)
        
        return result
    
    def analyze_all_pairs(
        self,
        df: pd.DataFrame,
        metrics: List[str],
        anomaly_flags: Dict[str, pd.Series] = None
    ) -> List[CorrelationResult]:
        results = []
        
        for i, m1 in enumerate(metrics):
            for m2 in metrics[i+1:]:
                flags1 = anomaly_flags.get(m1) if anomaly_flags else None
                flags2 = anomaly_flags.get(m2) if anomaly_flags else None
                
                result = self.analyze_correlation(df, m1, m2, flags1, flags2)
                results.append(result)
        
        return results
    
    def detect_multi_metric_anomalies(
        self,
        df: pd.DataFrame,
        metrics: List[str],
        anomaly_flags: Dict[str, pd.Series]
    ) -> List[MultiMetricAlert]:
        alerts = []
        
        recent_window = min(10, len(df))
        
        for i in range(len(df) - recent_window, len(df)):
            anomalous_metrics = []
            for metric in metrics:
                flags = anomaly_flags.get(metric)
                if flags is not None and i < len(flags):
                    if flags.iloc[i]:
                        anomalous_metrics.append(metric)
            
            if len(anomalous_metrics) >= 2:
                self._alert_counter += 1
                alert_id = f"multi_{self._alert_counter}_{i}"
                
                if len(anomalous_metrics) >= 2:
                    corr_result = self.analyze_correlation(
                        df,
                        anomalous_metrics[0],
                        anomalous_metrics[1],
                        anomaly_flags.get(anomalous_metrics[0]),
                        anomaly_flags.get(anomalous_metrics[1])
                    )
                else:
                    corr_result = None
                
                severity = "WARNING"
                if len(anomalous_metrics) >= 3:
                    severity = "CRITICAL"
                
                description = f"Multiple metrics anomalous: {', '.join(anomalous_metrics)}"
                causes, actions = self._suggest_causes_and_actions(
                    anomalous_metrics, corr_result
                )
                
                alert = MultiMetricAlert(
                    alert_id=alert_id,
                    metrics=anomalous_metrics,
                    severity=severity,
                    timestamp=datetime.now(),
                    correlation=corr_result,
                    description=description,
                    possible_causes=causes,
                    recommended_actions=actions
                )
                
                alerts.append(alert)
                self._multi_metric_alerts.append(alert)
        
        return alerts
    
    def _suggest_causes_and_actions(
        self,
        metrics: List[str],
        correlation: CorrelationResult
    ) -> Tuple[List[str], List[str]]:
        causes = []
        actions = []
        
        metrics_set = set(metrics)
        
        if {'cpu_usage', 'memory_usage'} <= metrics_set:
            causes.append("Memory leak or excessive memory consumption")
            causes.append("Insufficient system resources")
            actions.append("Check for memory-intensive processes")
            actions.append("Review application memory usage patterns")
        
        if {'cpu_usage', 'event_latency'} <= metrics_set:
            causes.append("High CPU load causing processing delays")
            causes.append("CPU-bound processing bottleneck")
            actions.append("Profile CPU usage by component")
            actions.append("Consider scaling horizontally")
        
        if {'memory_usage', 'event_latency'} <= metrics_set:
            causes.append("Garbage collection overhead")
            causes.append("Swap thrashing due to memory pressure")
            actions.append("Check GC logs and memory allocation")
            actions.append("Increase available memory")
        
        if len(metrics_set) >= 3:
            causes.append("System-wide performance degradation")
            causes.append("External resource constraint")
            actions.append("Review system-level metrics and logs")
            actions.append("Check for external service issues")
        
        if correlation and correlation.correlation_coefficient > 0.8:
            causes.append(f"Strong positive correlation between {correlation.metric1} and {correlation.metric2}")
        
        if not causes:
            causes.append("Unknown cause - further investigation required")
            actions.append("Review recent changes in the system")
            actions.append("Check monitoring dashboards for patterns")
        
        return causes, actions
    
    def get_strong_correlations(self) -> List[CorrelationResult]:
        return [
            r for r in self._correlation_history
            if r.is_significant
        ]
    
    def get_multi_metric_alerts(self) -> List[MultiMetricAlert]:
        return self._multi_metric_alerts
    
    def get_summary(self) -> Dict:
        return {
            'total_correlations': len(self._correlation_cache),
            'significant_correlations': len(self.get_strong_correlations()),
            'multi_metric_alerts': len(self._multi_metric_alerts),
            'metrics_analyzed': list(set(
                r.metric1 for r in self._correlation_cache.values()
            ))
        }
    
    def clear_cache(self) -> None:
        self._correlation_cache.clear()
