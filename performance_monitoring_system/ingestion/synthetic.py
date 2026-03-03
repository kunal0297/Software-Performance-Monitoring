import numpy as np
import pandas as pd
from datetime import datetime
from ..config import MonitoringConfig
from .base import DataSource

class SyntheticDataSource(DataSource):
    """Generates synthetic data for performance monitoring."""

    def __init__(self, config: MonitoringConfig):
        self.config = config

    def load(self) -> pd.DataFrame:
        rng = np.random.default_rng(self.config.seed)
        # Baseline values
        cpu_baseline = 40.0
        memory_baseline = 55.0
        latency_baseline = 100.0
        # Noise standard deviations
        cpu_std = 3.0
        memory_std = 2.5
        latency_std = 10.0
        # Generate metrics with drift and spikes
        cpu_noise = rng.normal(0, cpu_std, self.config.duration)
        memory_noise = rng.normal(0, memory_std, self.config.duration)
        latency_noise = rng.normal(0, latency_std, self.config.duration)
        
        cpu_usage = np.zeros(self.config.duration)
        memory_usage = np.zeros(self.config.duration)
        event_latency = np.zeros(self.config.duration)
        
        for i in range(self.config.duration):
            drift = i * self.config.drift_rate
            spike_cpu = self.config.spike_magnitude * cpu_std if rng.uniform() < self.config.spike_probability else 0.0
            spike_memory = self.config.spike_magnitude * memory_std if rng.uniform() < self.config.spike_probability else 0.0
            spike_latency = self.config.spike_magnitude * latency_std if rng.uniform() < self.config.spike_probability else 0.0
            
            cpu_usage[i] = cpu_baseline + cpu_noise[i] + drift * cpu_std + spike_cpu
            memory_usage[i] = memory_baseline + memory_noise[i] + drift * memory_std + spike_memory
            event_latency[i] = latency_baseline + latency_noise[i] + drift * latency_std + spike_latency
        
        # Create timestamps
        timestamps = pd.date_range(start=pd.Timestamp("2024-01-01"), periods=self.config.duration, freq="1s")
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'cpu_usage': cpu_usage,
            'memory_usage': memory_usage,
            'event_latency': event_latency
        })
        return df
