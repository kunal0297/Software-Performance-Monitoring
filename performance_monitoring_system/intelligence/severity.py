from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from enum import Enum


class SeverityLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class SeverityScore:
    overall_score: float
    level: SeverityLevel
    components: Dict[str, float]
    factors: Dict[str, float]
    timestamp: datetime
    recommendation: str
    
    def to_dict(self) -> dict:
        return {
            'overall_score': self.overall_score,
            'level': self.level.value,
            'components': self.components,
            'factors': self.factors,
            'timestamp': self.timestamp.isoformat(),
            'recommendation': self.recommendation
        }


@dataclass
class SeverityFactors:
    z_score: float = 0.0
    trend_magnitude: float = 0.0
    trend_direction: str = "stable"
    pattern_count: int = 0
    pattern_severity: str = "none"
    duration: int = 0
    frequency: int = 1
    impact_score: float = 0.0
    metric_importance: float = 1.0


class SeverityScorer:
    
    def __init__(
        self,
        z_score_weight: float = 0.35,
        trend_weight: float = 0.15,
        pattern_weight: float = 0.15,
        duration_weight: float = 0.15,
        frequency_weight: float = 0.10,
        impact_weight: float = 0.10,
        critical_z_threshold: float = 4.0
    ):
        self.weights = {
            'z_score': z_score_weight,
            'trend': trend_weight,
            'pattern': pattern_weight,
            'duration': duration_weight,
            'frequency': frequency_weight,
            'impact': impact_weight
        }
        self.critical_z_threshold = critical_z_threshold
        self._score_history: List[SeverityScore] = []
        self._metric_baseline_severity: Dict[str, SeverityLevel] = {}
    
    def set_metric_importance(self, metric: str, importance: float) -> None:
        self._metric_baseline_severity[metric] = importance
    
    def calculate_score(
        self,
        metric: str,
        factors: SeverityFactors,
        trend_info: Dict = None,
        pattern_info: List[Dict] = None
    ) -> SeverityScore:
        components = {}
        raw_factors = {}
        
        z_component = self._calculate_z_score_component(factors.z_score)
        components['z_score'] = z_component
        raw_factors['z_score'] = factors.z_score
        
        trend_component = self._calculate_trend_component(
            factors.trend_magnitude,
            factors.trend_direction
        )
        components['trend'] = trend_component
        raw_factors['trend_magnitude'] = factors.trend_magnitude
        raw_factors['trend_direction'] = factors.trend_direction
        
        pattern_component = self._calculate_pattern_component(
            factors.pattern_count,
            factors.pattern_severity
        )
        components['pattern'] = pattern_component
        raw_factors['pattern_count'] = factors.pattern_count
        raw_factors['pattern_severity'] = factors.pattern_severity
        
        duration_component = self._calculate_duration_component(factors.duration)
        components['duration'] = duration_component
        raw_factors['duration'] = factors.duration
        
        frequency_component = self._calculate_frequency_component(factors.frequency)
        components['frequency'] = frequency_component
        raw_factors['frequency'] = factors.frequency
        
        impact_component = self._calculate_impact_component(factors.impact_score)
        components['impact'] = impact_component
        raw_factors['impact_score'] = factors.impact_score
        
        overall_score = 0.0
        for key, weight in self.weights.items():
            overall_score += components.get(key, 0) * weight
        
        metric_importance = factors.metric_importance
        overall_score *= (0.5 + 0.5 * metric_importance)
        
        overall_score = np.clip(overall_score, 0, 100)
        
        level = self._determine_level(overall_score, factors.z_score)
        
        recommendation = self._generate_recommendation(
            level, metric, components, factors
        )
        
        score = SeverityScore(
            overall_score=overall_score,
            level=level,
            components=components,
            factors=raw_factors,
            timestamp=datetime.now(),
            recommendation=recommendation
        )
        
        self._score_history.append(score)
        
        return score
    
    def _calculate_z_score_component(self, z_score: float) -> float:
        abs_z = abs(z_score)
        
        if abs_z < 1:
            return 10 * abs_z
        elif abs_z < 2:
            return 10 + 15 * (abs_z - 1)
        elif abs_z < 3:
            return 25 + 20 * (abs_z - 2)
        elif abs_z < self.critical_z_threshold:
            return 45 + 20 * (abs_z - 3)
        else:
            return min(100, 65 + 15 * (abs_z - self.critical_z_threshold))
    
    def _calculate_trend_component(self, magnitude: float, direction: str) -> float:
        if direction == "stable":
            return 0.0
        
        base = min(50, magnitude * 100)
        
        if direction == "increasing":
            return base * 1.2
        else:
            return base
    
    def _calculate_pattern_component(self, pattern_count: int, pattern_severity: str) -> float:
        severity_multipliers = {
            'none': 0.0,
            'low': 0.3,
            'medium': 0.6,
            'high': 1.0
        }
        
        multiplier = severity_multipliers.get(pattern_severity, 0.5)
        return min(100, pattern_count * 20 * multiplier)
    
    def _calculate_duration_component(self, duration: int) -> float:
        if duration < 10:
            return 10
        elif duration < 60:
            return 30
        elif duration < 300:
            return 60
        elif duration < 600:
            return 80
        else:
            return 100
    
    def _calculate_frequency_component(self, frequency: int) -> float:
        if frequency == 1:
            return 20
        elif frequency == 2:
            return 40
        elif frequency <= 5:
            return 60
        elif frequency <= 10:
            return 80
        else:
            return 100
    
    def _calculate_impact_component(self, impact_score: float) -> float:
        return min(100, impact_score * 100)
    
    def _determine_level(self, score: float, z_score: float) -> SeverityLevel:
        if abs(z_score) >= self.critical_z_threshold + 1:
            return SeverityLevel.EMERGENCY
        elif score >= 80:
            return SeverityLevel.CRITICAL
        elif score >= 60:
            return SeverityLevel.ERROR
        elif score >= 40:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _generate_recommendation(
        self,
        level: SeverityLevel,
        metric: str,
        components: Dict[str, float],
        factors: SeverityFactors
    ) -> str:
        recommendations = {
            SeverityLevel.INFO: f"Monitor {metric} for any changes. No immediate action required.",
            SeverityLevel.WARNING: f"Investigate {metric} - some concerning patterns detected.",
            SeverityLevel.ERROR: f"Attention needed for {metric}. Consider immediate investigation.",
            SeverityLevel.CRITICAL: f"Urgent: {metric} requires immediate attention. Possible service impact.",
            SeverityLevel.EMERGENCY: f"EMERGENCY: {metric} critical threshold exceeded! Immediate response required!"
        }
        
        additional = []
        
        if components.get('z_score', 0) > 70:
            additional.append("extreme deviation detected")
        
        if components.get('trend', 0) > 50:
            additional.append("strong trend detected")
        
        if components.get('pattern', 0) > 50:
            additional.append("anomalous patterns recurring")
        
        if components.get('duration', 0) > 70:
            additional.append("prolonged anomaly duration")
        
        if additional:
            recommendations[level] += f" ({', '.join(additional)})"
        
        return recommendations.get(level, recommendations[SeverityLevel.INFO])
    
    def adjust_score(
        self,
        base_score: SeverityScore,
        adjustment_factors: Dict[str, float]
    ) -> SeverityScore:
        adjustment = 1.0
        
        for factor, value in adjustment_factors.items():
            if factor == "off_hours":
                adjustment += value * 0.2
            elif factor == "weekend":
                adjustment += value * 0.15
            elif factor == "business_critical":
                adjustment += value * 0.25
        
        new_score = np.clip(
            base_score.overall_score * adjustment,
            0, 100
        )
        
        return SeverityScore(
            overall_score=new_score,
            level=self._determine_level(new_score, 0),
            components=base_score.components.copy(),
            factors=base_score.factors.copy(),
            timestamp=datetime.now(),
            recommendation=base_score.recommendation
        )
    
    def get_score_history(self) -> List[SeverityScore]:
        return self._score_history.copy()
    
    def get_level_counts(self) -> Dict[str, int]:
        counts = {level.value: 0 for level in SeverityLevel}
        for score in self._score_history:
            counts[score.level.value] += 1
        return counts
    
    def get_summary(self) -> Dict:
        if not self._score_history:
            return {
                'total_scores': 0,
                'level_counts': {},
                'average_score': 0.0
            }
        
        return {
            'total_scores': len(self._score_history),
            'level_counts': self.get_level_counts(),
            'average_score': np.mean([s.overall_score for s in self._score_history]),
            'max_score': max(s.overall_score for s in self._score_history),
            'weights': self.weights
        }
