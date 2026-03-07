from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
import pandas as pd
import numpy as np


@dataclass
class EnrichedAlert:
    metric: str
    severity: str
    value: float
    z_score: float
    timestamp: datetime
    
    context: Dict = field(default_factory=dict)
    historical_comparison: Dict = field(default_factory=dict)
    possible_causes: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    related_metrics: List[str] = field(default_factory=list)
    confidence: float = 1.0
    
    def to_dict(self) -> dict:
        return {
            'metric': self.metric,
            'severity': self.severity,
            'value': self.value,
            'z_score': self.z_score,
            'timestamp': self.timestamp.isoformat(),
            'context': self.context,
            'historical_comparison': self.historical_comparison,
            'possible_causes': self.possible_causes,
            'recommended_actions': self.recommended_actions,
            'related_metrics': self.related_metrics,
            'confidence': self.confidence
        }


@dataclass
class MetricContext:
    metric_name: str
    typical_range: tuple = None
    unit: str = ""
    category: str = "general"
    is_counter: bool = False
    is_gauge: bool = True
    critical_threshold: float = None
    warning_threshold: float = None
    description: str = ""


class AlertEnricher:
    
    def __init__(self):
        self._metric_contexts: Dict[str, MetricContext] = {}
        self._historical_data: Dict[str, pd.DataFrame] = {}
        self._alert_patterns: Dict[str, List[Dict]] = {}
        
        self._register_default_contexts()
    
    def _register_default_contexts(self) -> None:
        default_contexts = [
            MetricContext(
                metric_name="cpu_usage",
                typical_range=(0, 100),
                unit="%",
                category="resource",
                is_gauge=True,
                critical_threshold=90,
                warning_threshold=75,
                description="CPU utilization percentage"
            ),
            MetricContext(
                metric_name="memory_usage",
                typical_range=(0, 100),
                unit="%",
                category="resource",
                is_gauge=True,
                critical_threshold=90,
                warning_threshold=80,
                description="Memory utilization percentage"
            ),
            MetricContext(
                metric_name="event_latency",
                typical_range=(0, 1000),
                unit="ms",
                category="performance",
                is_gauge=True,
                critical_threshold=500,
                warning_threshold=200,
                description="Event processing latency"
            )
        ]
        
        for ctx in default_contexts:
            self._metric_contexts[ctx.metric_name] = ctx
    
    def register_metric_context(self, context: MetricContext) -> None:
        self._metric_contexts[context.metric_name] = context
    
    def set_historical_data(self, metric: str, data: pd.DataFrame) -> None:
        self._historical_data[metric] = data
    
    def enrich_alert(
        self,
        metric: str,
        severity: str,
        value: float,
        z_score: float,
        timestamp: datetime,
        current_data: pd.DataFrame = None,
        all_metrics: Dict[str, float] = None
    ) -> EnrichedAlert:
        alert = EnrichedAlert(
            metric=metric,
            severity=severity,
            value=value,
            z_score=z_score,
            timestamp=timestamp
        )
        
        alert.context = self._generate_context(metric, value, z_score)
        
        alert.historical_comparison = self._compare_with_history(metric, value, timestamp)
        
        alert.possible_causes = self._analyze_possible_causes(metric, value, z_score, all_metrics)
        
        alert.recommended_actions = self._suggest_actions(metric, severity, alert.possible_causes)
        
        alert.related_metrics = self._find_related_metrics(metric, all_metrics)
        
        alert.confidence = self._calculate_confidence(z_score, alert.historical_comparison)
        
        return alert
    
    def _generate_context(self, metric: str, value: float, z_score: float) -> Dict:
        context = {}
        
        metric_ctx = self._metric_contexts.get(metric)
        if metric_ctx:
            context['unit'] = metric_ctx.unit
            context['category'] = metric_ctx.category
            context['description'] = metric_ctx.description
            
            if metric_ctx.typical_range:
                context['typical_min'], context['typical_max'] = metric_ctx.typical_range
            
            if metric_ctx.warning_threshold:
                context['warning_threshold'] = metric_ctx.warning_threshold
            if metric_ctx.critical_threshold:
                context['critical_threshold'] = metric_ctx.critical_threshold
        
        context['absolute_value'] = value
        context['deviation'] = "high" if z_score > 0 else "low"
        context['deviation_magnitude'] = abs(z_score)
        
        return context
    
    def _compare_with_history(self, metric: str, value: float, timestamp: datetime) -> Dict:
        comparison = {
            'has_history': False,
            'percentile': 50,
            'vs_mean': 0.0,
            'vs_median': 0.0
        }
        
        if metric not in self._historical_data:
            return comparison
        
        historical = self._historical_data[metric]
        
        if metric not in historical.columns:
            return comparison
        
        values = historical[metric].dropna()
        
        if len(values) == 0:
            return comparison
        
        comparison['has_history'] = True
        comparison['historical_mean'] = float(values.mean())
        comparison['historical_std'] = float(values.std())
        comparison['historical_min'] = float(values.min())
        comparison['historical_max'] = float(values.max())
        comparison['historical_median'] = float(values.median())
        
        percentile = (values < value).sum() / len(values) * 100
        comparison['percentile'] = float(percentile)
        
        if comparison['historical_std'] > 0:
            comparison['vs_mean'] = float(
                (value - comparison['historical_mean']) / comparison['historical_std']
            )
        
        if comparison['historical_median'] > 0:
            comparison['vs_median'] = float(
                (value - comparison['historical_median']) / comparison['historical_median']
            )
        
        return comparison
    
    def _analyze_possible_causes(
        self,
        metric: str,
        value: float,
        z_score: float,
        all_metrics: Dict[str, float] = None
    ) -> List[str]:
        causes = []
        
        if metric == "cpu_usage":
            if z_score > 0:
                causes.append("High computational load or runaway process")
                causes.append("DDoS attack or excessive requests")
                causes.append("Background job consuming CPU")
                if all_metrics and 'memory_usage' in all_metrics:
                    if all_metrics['memory_usage'] > 80:
                        causes.append("Memory pressure causing CPU swap usage")
        
        elif metric == "memory_usage":
            if z_score > 0:
                causes.append("Memory leak in application")
                causes.append("Insufficient memory allocation")
                causes.append("Too many cached objects")
                causes.append("Memory fragmentation")
        
        elif metric == "event_latency":
            if z_score > 0:
                causes.append("Database query bottleneck")
                causes.append("Network latency")
                causes.append("Resource contention")
                causes.append("Garbage collection pause")
                if all_metrics and 'cpu_usage' in all_metrics:
                    if all_metrics['cpu_usage'] > 80:
                        causes.append("CPU saturation causing queue delays")
        
        if abs(z_score) > 4:
            causes.append("External factor affecting system")
            causes.append("Configuration change impact")
            causes.append("Third-party service degradation")
        
        if not causes:
            causes.append("Unknown cause - further investigation required")
        
        return causes
    
    def _suggest_actions(
        self,
        metric: str,
        severity: str,
        possible_causes: List[str]
    ) -> List[str]:
        actions = []
        
        if severity == "CRITICAL":
            actions.append("Page on-call engineer immediately")
            actions.append("Consider automated remediation")
            actions.append("Prepare incident report")
        
        if metric == "cpu_usage":
            actions.append("Check running processes with top/htop")
            actions.append("Review recent deployments for code changes")
            actions.append("Check for infinite loops in application logs")
        
        elif metric == "memory_usage":
            actions.append("Check memory usage with free -m")
            actions.append("Review application heap size settings")
            actions.append("Analyze garbage collection logs")
        
        elif metric == "event_latency":
            actions.append("Check database query performance")
            actions.append("Review API response times")
            actions.append("Analyze request queue depths")
        
        actions.append("Review recent system changes")
        actions.append("Check related monitoring dashboards")
        
        return actions
    
    def _find_related_metrics(
        self,
        metric: str,
        all_metrics: Dict[str, float] = None
    ) -> List[str]:
        related = []
        
        if all_metrics is None:
            return related
        
        related_map = {
            "cpu_usage": ["memory_usage", "event_latency"],
            "memory_usage": ["cpu_usage", "event_latency"],
            "event_latency": ["cpu_usage", "memory_usage"]
        }
        
        related = related_map.get(metric, [])
        
        return [m for m in related if m in all_metrics]
    
    def _calculate_confidence(
        self,
        z_score: float,
        historical_comparison: Dict
    ) -> float:
        confidence = 0.5
        
        if abs(z_score) > 3:
            confidence += 0.3
        elif abs(z_score) > 2:
            confidence += 0.2
        elif abs(z_score) > 1.5:
            confidence += 0.1
        
        if historical_comparison.get('has_history', False):
            confidence += 0.1
        
        if abs(z_score) > 5:
            confidence = min(confidence, 0.9)
        
        return confidence
    
    def add_alert_pattern(self, metric: str, pattern: Dict) -> None:
        if metric not in self._alert_patterns:
            self._alert_patterns[metric] = []
        self._alert_patterns[metric].append(pattern)
    
    def get_summary(self) -> Dict:
        return {
            'metrics_with_context': len(self._metric_contexts),
            'metrics_with_history': len(self._historical_data),
            'registered_patterns': sum(len(p) for p in self._alert_patterns.values())
        }
