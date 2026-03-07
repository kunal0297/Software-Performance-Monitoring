from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime
from enum import Enum


class TrendDirection(Enum):
    STABLE = "stable"
    INCREASING = "increasing"
    DECREASING = "decreasing"
    VOLATILE = "volatile"


class TrendStrength(Enum):
    NONE = "none"
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


@dataclass
class TrendResult:
    metric: str
    direction: TrendDirection
    strength: TrendStrength
    slope: float
    percentage_change: float
    confidence: float
    timestamp: datetime
    
    def is_concerning(self, threshold: float = 0.1) -> bool:
        if self.direction == TrendDirection.STABLE:
            return False
        return abs(self.percentage_change) > threshold
    
    def to_dict(self) -> dict:
        return {
            'metric': self.metric,
            'direction': self.direction.value,
            'strength': self.strength.value,
            'slope': self.slope,
            'percentage_change': self.percentage_change,
            'confidence': self.confidence,
            'timestamp': self.timestamp.isoformat()
        }


class TrendDetector:
    
    def __init__(
        self,
        min_periods: int = 10,
        confidence_threshold: float = 0.7,
        strong_trend_threshold: float = 0.05
    ):
        self.min_periods = min_periods
        self.confidence_threshold = confidence_threshold
        self.strong_trend_threshold = strong_trend_threshold
        self._trend_history: Dict[str, List[TrendResult]] = {}
    
    def detect_trend(
        self,
        df: pd.DataFrame,
        metric: str,
        window: int = 50
    ) -> TrendResult:
        if metric not in df.columns:
            raise ValueError(f"Metric '{metric}' not found in DataFrame")
        
        values = df[metric].dropna()
        
        if len(values) < self.min_periods:
            return TrendResult(
                metric=metric,
                direction=TrendDirection.STABLE,
                strength=TrendStrength.NONE,
                slope=0.0,
                percentage_change=0.0,
                confidence=0.0,
                timestamp=datetime.now()
            )
        
        analysis_values = values.iloc[-min(len(values), window):]
        
        slope, intercept, r_value = self._linear_regression(analysis_values)
        
        ma_trend = self._moving_average_trend(analysis_values)
        
        pct_change = self._percentage_change(analysis_values)
        
        confidence = r_value ** 2
        
        direction = self._determine_direction(slope, ma_trend, analysis_values)
        
        strength = self._determine_strength(slope, analysis_values)
        
        result = TrendResult(
            metric=metric,
            direction=direction,
            strength=strength,
            slope=slope,
            percentage_change=pct_change,
            confidence=confidence,
            timestamp=datetime.now()
        )
        
        if metric not in self._trend_history:
            self._trend_history[metric] = []
        self._trend_history[metric].append(result)
        
        return result
    
    def _linear_regression(self, values: pd.Series) -> Tuple[float, float, float]:
        x = np.arange(len(values))
        y = values.values
        
        if len(values) < 2:
            return 0.0, 0.0, 0.0
        
        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]
        intercept = coeffs[1]
        
        if np.std(y) > 0:
            correlation = np.corrcoef(x, y)[0, 1]
            r_value = correlation if not np.isnan(correlation) else 0.0
        else:
            r_value = 0.0
        
        return slope, intercept, r_value
    
    def _moving_average_trend(self, values: pd.Series) -> float:
        if len(values) < 3:
            return 0.0
        
        short_ma = values.rolling(window=max(2, len(values) // 4), min_periods=2).mean()
        long_ma = values.rolling(window=max(3, len(values) // 2), min_periods=3).mean()
        
        recent_short = short_ma.iloc[-1]
        recent_long = long_ma.iloc[-1]
        
        if np.isnan(recent_long) or recent_long == 0:
            return 0.0
        
        return (recent_short - recent_long) / recent_long
    
    def _percentage_change(self, values: pd.Series) -> float:
        if len(values) < 2:
            return 0.0
        
        start = values.iloc[0]
        end = values.iloc[-1]
        
        if start == 0:
            return 0.0
        
        return ((end - start) / abs(start)) * 100
    
    def _determine_direction(
        self, 
        slope: float, 
        ma_trend: float,
        values: pd.Series
    ) -> TrendDirection:
        if len(values) > 1:
            cv = np.std(values) / np.mean(values) if np.mean(values) != 0 else 0
            if cv > 0.3:
                return TrendDirection.VOLATILE
        
        combined = slope + ma_trend
        
        if abs(combined) < 0.01:
            return TrendDirection.STABLE
        elif combined > 0:
            return TrendDirection.INCREASING
        else:
            return TrendDirection.DECREASING
    
    def _determine_strength(
        self, 
        slope: float, 
        values: pd.Series
    ) -> TrendStrength:
        if len(values) < 2:
            return TrendStrength.NONE
        
        mean_val = np.mean(values)
        if mean_val == 0:
            return TrendStrength.NONE
        
        normalized_slope = abs(slope) / mean_val
        
        if normalized_slope < self.strong_trend_threshold * 0.5:
            return TrendStrength.WEAK
        elif normalized_slope < self.strong_trend_threshold:
            return TrendStrength.MODERATE
        else:
            return TrendStrength.STRONG
    
    def detect_all_trends(
        self, 
        df: pd.DataFrame, 
        metrics: List[str],
        window: int = 50
    ) -> Dict[str, TrendResult]:
        results = {}
        for metric in metrics:
            if metric in df.columns:
                results[metric] = self.detect_trend(df, metric, window)
        return results
    
    def get_trend_history(self, metric: str) -> List[TrendResult]:
        return self._trend_history.get(metric, [])
    
    def is_trend_concerning(
        self, 
        df: pd.DataFrame, 
        metric: str,
        window: int = 50,
        threshold: float = 0.1
    ) -> bool:
        trend = self.detect_trend(df, metric, window)
        return trend.is_concerning(threshold)
    
    def get_summary(self) -> Dict:
        summary = {
            'total_metrics': len(self._trend_history),
            'trends': {}
        }
        
        for metric, history in self._trend_history.items():
            if history:
                latest = history[-1]
                summary['trends'][metric] = latest.to_dict()
        
        return summary
