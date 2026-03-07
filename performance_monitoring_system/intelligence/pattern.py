from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime
from enum import Enum
from collections import deque


class PatternType(Enum):
    PERIODIC_SPIKE = "periodic_spike"
    SUSTAINED_DRIFT = "sustained_drift"
    SUDDEN_CHANGE = "sudden_change"
    GRADUAL_CHANGE = "gradual_change"
    LEVEL_SHIFT = "level_shift"
    VARIANCE_CHANGE = "variance_change"
    NORMAL = "normal"


@dataclass
class PatternMatch:
    metric: str
    pattern_type: PatternType
    start_index: int
    end_index: int
    confidence: float
    severity: str
    description: str
    metadata: Dict
    
    def to_dict(self) -> dict:
        return {
            'metric': self.metric,
            'pattern_type': self.pattern_type.value,
            'start_index': self.start_index,
            'end_index': self.end_index,
            'confidence': self.confidence,
            'severity': self.severity,
            'description': self.description,
            'metadata': self.metadata
        }


class PatternRecognizer:
    
    def __init__(
        self,
        spike_window: int = 10,
        drift_threshold: float = 0.05,
        change_threshold: float = 2.0,
        min_pattern_length: int = 5,
        periodicity_tolerance: float = 0.3
    ):
        self.spike_window = spike_window
        self.drift_threshold = drift_threshold
        self.change_threshold = change_threshold
        self.min_pattern_length = min_pattern_length
        self.periodicity_tolerance = periodicity_tolerance
        
        self._pattern_history: Dict[str, List[PatternMatch]] = {}
        self._recent_values: Dict[str, deque] = {}
    
    def recognize_patterns(
        self,
        df: pd.DataFrame,
        metric: str,
        alert_flags: pd.Series = None
    ) -> List[PatternMatch]:
        if metric not in df.columns:
            raise ValueError(f"Metric '{metric}' not found in DataFrame")
        
        values = df[metric].dropna()
        
        if len(values) < self.min_pattern_length:
            return []
        
        patterns = []
        
        spike_patterns = self._detect_periodic_spikes(values)
        patterns.extend(spike_patterns)
        
        drift_patterns = self._detect_sustained_drift(values)
        patterns.extend(drift_patterns)
        
        change_patterns = self._detect_sudden_changes(values)
        patterns.extend(change_patterns)
        
        shift_patterns = self._detect_level_shifts(values)
        patterns.extend(shift_patterns)
        
        variance_patterns = self._detect_variance_changes(values)
        patterns.extend(variance_patterns)
        
        if metric not in self._pattern_history:
            self._pattern_history[metric] = []
        self._pattern_history[metric].extend(patterns)
        
        return patterns
    
    def _detect_periodic_spikes(self, values: pd.Series) -> List[PatternMatch]:
        patterns = []
        
        mean = values.mean()
        std = values.std()
        
        if std == 0:
            return patterns
        
        spike_threshold = mean + (2 * std)
        spike_indices = values[values > spike_threshold].index.tolist()
        
        if len(spike_indices) < 3:
            return patterns
        
        intervals = []
        for i in range(1, len(spike_indices)):
            interval = spike_indices[i] - spike_indices[i-1]
            intervals.append(interval)
        
        if not intervals:
            return patterns
        
        mean_interval = np.mean(intervals)
        std_interval = np.std(intervals)
        
        if mean_interval > 0 and std_interval / mean_interval < self.periodicity_tolerance:
            patterns.append(PatternMatch(
                metric="",
                pattern_type=PatternType.PERIODIC_SPIKE,
                start_index=spike_indices[0],
                end_index=spike_indices[-1],
                confidence=1.0 - (std_interval / mean_interval) if mean_interval > 0 else 0.5,
                severity="medium",
                description=f"Periodic spikes detected with interval ~{mean_interval:.1f} time units",
                metadata={
                    'spike_count': len(spike_indices),
                    'mean_interval': mean_interval,
                    'std_interval': std_interval
                }
            ))
        
        return patterns
    
    def _detect_sustained_drift(self, values: pd.Series) -> List[PatternMatch]:
        patterns = []
        
        if len(values) < self.min_pattern_length * 2:
            return patterns
        
        x = np.arange(len(values))
        y = values.values
        
        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]
        
        mean_val = np.mean(y)
        if mean_val != 0:
            normalized_slope = abs(slope) / mean_val
            
            if normalized_slope > self.drift_threshold:
                direction = "upward" if slope > 0 else "downward"
                confidence = min(1.0, normalized_slope / (self.drift_threshold * 2))
                
                patterns.append(PatternMatch(
                    metric="",
                    pattern_type=PatternType.SUSTAINED_DRIFT,
                    start_index=0,
                    end_index=len(values) - 1,
                    confidence=confidence,
                    severity="high" if normalized_slope > self.drift_threshold * 2 else "medium",
                    description=f"Sustained {direction} drift detected",
                    metadata={
                        'slope': slope,
                        'normalized_slope': normalized_slope,
                        'total_change': slope * len(values)
                    }
                ))
        
        return patterns
    
    def _detect_sudden_changes(self, values: pd.Series) -> List[PatternMatch]:
        patterns = []
        
        if len(values) < self.min_pattern_length:
            return patterns
        
        diffs = values.diff().abs()
        
        mean = values.mean()
        std = values.std()
        
        if std == 0:
            return patterns
        
        change_threshold = self.change_threshold * std
        sudden_change_indices = diffs[diffs > change_threshold].index.tolist()
        
        if len(sudden_change_indices) > 0:
            for idx in sudden_change_indices:
                change_magnitude = diffs[idx]
                direction = "increase" if values[idx] > values[idx-1] else "decrease"
                
                patterns.append(PatternMatch(
                    metric="",
                    pattern_type=PatternType.SUDDEN_CHANGE,
                    start_index=idx - 1,
                    end_index=idx,
                    confidence=0.9,
                    severity="high",
                    description=f"Sudden {change_magnitude:.2f} {direction} detected",
                    metadata={
                        'change_magnitude': change_magnitude,
                        'direction': direction,
                        'previous_value': values[idx-1],
                        'new_value': values[idx]
                    }
                ))
        
        return patterns
    
    def _detect_level_shifts(self, values: pd.Series) -> List[PatternMatch]:
        patterns = []
        
        if len(values) < self.min_pattern_length * 2:
            return patterns
        
        segment_size = len(values) // 3
        
        if segment_size < self.min_pattern_length:
            return patterns
        
        mean1 = values.iloc[:segment_size].mean()
        mean2 = values.iloc[segment_size:2*segment_size].mean()
        mean3 = values.iloc[2*segment_size:].mean()
        
        std = values.std()
        
        if std == 0:
            return patterns
        
        for i, (m1, m2) in enumerate([(mean1, mean2), (mean2, mean3)]):
            shift = abs(m2 - m1)
            shift_std = shift / std
            
            if shift_std > self.change_threshold:
                direction = "up" if m2 > m1 else "down"
                shift_point = (i + 1) * segment_size
                
                patterns.append(PatternMatch(
                    metric="",
                    pattern_type=PatternType.LEVEL_SHIFT,
                    start_index=shift_point - segment_size,
                    end_index=min(shift_point + segment_size, len(values) - 1),
                    confidence=min(1.0, shift_std / (self.change_threshold * 2)),
                    severity="high" if shift_std > self.change_threshold * 1.5 else "medium",
                    description=f"Level shift {direction} detected at index {shift_point}",
                    metadata={
                        'shift_magnitude': shift,
                        'shift_std': shift_std,
                        'direction': direction,
                        'before_level': m1,
                        'after_level': m2
                    }
                ))
        
        return patterns
    
    def _detect_variance_changes(self, values: pd.Series) -> List[PatternMatch]:
        patterns = []
        
        if len(values) < self.min_pattern_length * 2:
            return patterns
        
        segment_size = len(values) // 3
        
        if segment_size < self.min_pattern_length:
            return patterns
        
        std1 = values.iloc[:segment_size].std()
        std2 = values.iloc[segment_size:2*segment_size].std()
        std3 = values.iloc[2*segment_size:].std()
        
        base_std = values.std()
        
        if base_std == 0:
            return patterns
        
        for i, (s1, s2) in enumerate([(std1, std2), (std2, std3)]):
            if s1 == 0:
                continue
                
            variance_ratio = s2 / s1
            
            if variance_ratio > 2.0 or variance_ratio < 0.5:
                change_type = "increase" if variance_ratio > 1 else "decrease"
                variance_point = (i + 1) * segment_size
                
                patterns.append(PatternMatch(
                    metric="",
                    pattern_type=PatternType.VARIANCE_CHANGE,
                    start_index=variance_point - segment_size,
                    end_index=min(variance_point + segment_size, len(values) - 1),
                    confidence=min(1.0, abs(variance_ratio - 1) / 2),
                    severity="medium",
                    description=f"Variance {change_type} detected (ratio: {variance_ratio:.2f})",
                    metadata={
                        'variance_ratio': variance_ratio,
                        'change_type': change_type,
                        'before_std': s1,
                        'after_std': s2
                    }
                ))
        
        return patterns
    
    def get_pattern_history(self, metric: str) -> List[PatternMatch]:
        return self._pattern_history.get(metric, [])
    
    def get_pattern_summary(self) -> Dict:
        summary = {
            'total_patterns': sum(len(p) for p in self._pattern_history.values()),
            'by_type': {},
            'by_severity': {'low': 0, 'medium': 0, 'high': 0}
        }
        
        for metric, patterns in self._pattern_history.items():
            for pattern in patterns:
                pattern_type = pattern.pattern_type.value
                summary['by_type'][pattern_type] = summary['by_type'].get(pattern_type, 0) + 1
                summary['by_severity'][pattern.severity] += 1
        
        return summary
    
    def is_pattern_concerning(self, patterns: List[PatternMatch]) -> bool:
        for pattern in patterns:
            if pattern.severity == "high":
                return True
            if pattern.confidence > 0.8 and pattern.severity == "medium":
                return True
        return False
