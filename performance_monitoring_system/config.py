from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class MonitoringConfig:
    """Configuration for the performance monitoring system."""
    duration: int = field(default=1000, metadata={'doc': 'Duration of the synthetic data generation in seconds.'})
    rolling_window: int = field(default=50, metadata={'doc': 'Window size for rolling calculations.'})
    ewma_alpha: float = field(default=0.3, metadata={'doc': 'Smoothing factor for EWMA.'})
    z_threshold: float = field(default=3.0, metadata={'doc': 'Z-score threshold for anomaly detection.'})
    consecutive_n: int = field(default=3, metadata={'doc': 'Number of consecutive alerts to trigger an action.'})
    cooldown_window: int = field(default=10, metadata={'doc': 'Cooldown period after an alert is triggered.'})
    seed: int = field(default=42, metadata={'doc': 'Random seed for reproducibility.'})
    drift_rate: float = field(default=0.002, metadata={'doc': 'Rate of drift in the synthetic data.'})
    spike_probability: float = field(default=0.02, metadata={'doc': 'Probability of a spike occurring in the data.'})
    spike_magnitude: float = field(default=5.0, metadata={'doc': 'Magnitude of the spike when it occurs.'})
    output_dir: str = field(default="./output", metadata={'doc': 'Directory to save output files.'})
    data_file: Optional[str] = field(default=None, metadata={'doc': 'Optional path to input data file (CSV or Parquet).'})
    metrics: Optional[List[str]] = field(default=None, metadata={'doc': 'Optional list of metric columns to read from file.'})
    detector_mode: str = field(default="zscore", metadata={'doc': 'Detector mode: zscore, cusum, or both.'})
    cusum_k: float = field(default=0.5, metadata={'doc': 'CUSUM parameter k (sensitivity multiplier).'})
    cusum_h: float = field(default=5.0, metadata={'doc': 'CUSUM threshold h (alarm multiplier).'})
    critical_z_threshold: float = field(default=4.0, metadata={'doc': 'Critical z-score threshold for severity.'})
    critical_cusum_threshold: float = field(default=1.0, metadata={'doc': 'Critical threshold for CUSUM-based severity.'})
    html_report: bool = field(default=False, metadata={'doc': 'Generate HTML dashboard report.'})
