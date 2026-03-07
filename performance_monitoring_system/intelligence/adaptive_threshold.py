from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime


@dataclass
class ThresholdConfig:
    base_threshold: float = 3.0
    min_threshold: float = 2.0
    max_threshold: float = 5.0
    adaptation_rate: float = 0.1
    seasonal_window: int = 100
    volatility_window: int = 50
    enable_time_of_day: bool = True
    enable_volatility: bool = True


@dataclass
class AdaptiveThreshold:
    metric: str
    current_threshold: float
    upper_bound: float
    lower_bound: float
    timestamp: datetime
    adaptation_reason: str = "initial"


class AdaptiveThresholdManager:

    def __init__(self, config: ThresholdConfig = None):
        self.config = config or ThresholdConfig()
        self._thresholds: Dict[str, AdaptiveThreshold] = {}
        self._history: Dict[str, List[AdaptiveThreshold]] = {}
        self._alert_counts: Dict[str, int] = {}
        self._baseline_stats: Dict[str, Dict[str, float]] = {}

    def initialize_threshold(self, metric: str, mean: float, std: float, timestamp: datetime = None) -> AdaptiveThreshold:
        timestamp = timestamp or datetime.now()
        
        upper = mean + (self.config.base_threshold * std)
        lower = mean - (self.config.base_threshold * std)
        
        threshold = AdaptiveThreshold(
            metric=metric,
            current_threshold=self.config.base_threshold,
            upper_bound=upper,
            lower_bound=lower,
            timestamp=timestamp,
            adaptation_reason="initialization"
        )
        
        self._thresholds[metric] = threshold
        self._history[metric] = [threshold]
        self._alert_counts[metric] = 0
        self._baseline_stats[metric] = {
            'mean': mean,
            'std': std,
            'initial_mean': mean,
            'initial_std': std
        }
        
        return threshold

    def update_threshold(self, metric: str, recent_values: pd.Series, timestamp: datetime = None) -> AdaptiveThreshold:
        timestamp = timestamp or datetime.now()
        
        if metric not in self._thresholds:
            if len(recent_values) > 0:
                return self.initialize_threshold(metric, recent_values.mean(), recent_values.std(), timestamp)
            return None
        
        current = self._thresholds[metric]
        stats = self._baseline_stats[metric]
        
        new_mean = recent_values.mean()
        new_std = recent_values.std()
        
        volatility_factor = 1.0
        if self.config.enable_volatility and stats['std'] > 0:
            volatility_ratio = new_std / stats['std']
            if volatility_ratio > 1.5:
                volatility_factor = min(1.5, volatility_ratio)
            elif volatility_ratio < 0.8:
                volatility_factor = max(0.7, volatility_ratio)
        
        alert_factor = 1.0
        alert_count = self._alert_counts.get(metric, 0)
        if alert_count > 10:
            alert_factor = 1.2
        elif alert_count == 0:
            alert_factor = 0.9
        
        new_threshold = self.config.base_threshold * volatility_factor * alert_factor
        
        new_threshold = np.clip(new_threshold, self.config.min_threshold, self.config.max_threshold)
        
        upper = new_mean + (new_threshold * new_std)
        lower = new_mean - (new_threshold * new_std)
        
        reasons = []
        if volatility_factor != 1.0:
            reasons.append(f"volatility({volatility_factor:.2f})")
        if alert_factor != 1.0:
            reasons.append(f"alerts({alert_count})")
        
        adaptation_reason = ", ".join(reasons) if reasons else "stable"
        
        updated = AdaptiveThreshold(
            metric=metric,
            current_threshold=new_threshold,
            upper_bound=upper,
            lower_bound=lower,
            timestamp=timestamp,
            adaptation_reason=adaptation_reason
        )
        
        self._thresholds[metric] = updated
        self._history[metric].append(updated)
        
        stats['mean'] = new_mean
        stats['std'] = new_std
        
        return updated

    def record_alert(self, metric: str) -> None:
        self._alert_counts[metric] = self._alert_counts.get(metric, 0) + 1

    def get_threshold(self, metric: str) -> Optional[AdaptiveThreshold]:
        return self._thresholds.get(metric)

    def get_threshold_history(self, metric: str) -> List[AdaptiveThreshold]:
        return self._history.get(metric, [])

    def get_all_thresholds(self) -> Dict[str, AdaptiveThreshold]:
        return self._thresholds.copy()

    def get_threshold_summary(self) -> Dict:
        summary = {
            'total_metrics': len(self._thresholds),
            'thresholds': {},
            'total_alerts': sum(self._alert_counts.values())
        }
        
        for metric, threshold in self._thresholds.items():
            summary['thresholds'][metric] = {
                'current_threshold': threshold.current_threshold,
                'upper_bound': threshold.upper_bound,
                'lower_bound': threshold.lower_bound,
                'adaptation_reason': threshold.adaptation_reason,
                'alert_count': self._alert_counts.get(metric, 0)
            }
        
        return summary

    def reset_threshold(self, metric: str) -> None:
        if metric in self._baseline_stats:
            stats = self._baseline_stats[metric]
            self.initialize_threshold(metric, stats['initial_mean'], stats['initial_std'])

    def export_thresholds(self) -> List[Dict]:
        result = []
        for metric, threshold in self._thresholds.items():
            result.append({
                'metric': threshold.metric,
                'current_threshold': threshold.current_threshold,
                'upper_bound': threshold.upper_bound,
                'lower_bound': threshold.lower_bound,
                'timestamp': threshold.timestamp.isoformat(),
                'adaptation_reason': threshold.adaptation_reason,
                'alert_count': self._alert_counts.get(metric, 0)
            })
        return result
