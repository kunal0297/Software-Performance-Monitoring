import pandas as pd
import numpy as np
from performance_monitoring_system.config import MonitoringConfig
from performance_monitoring_system.ingestion.synthetic import SyntheticDataSource

def test_output_columns():
    df = SyntheticDataSource(MonitoringConfig()).load()
    assert df.columns.tolist() == ["timestamp", "cpu_usage", "memory_usage", "event_latency"]

def test_output_length():
    config = MonitoringConfig(duration=1000)
    df = SyntheticDataSource(config).load()
    assert len(df) == 1000

def test_timestamp_no_nan():
    df = SyntheticDataSource(MonitoringConfig()).load()
    assert df["timestamp"].isna().sum() == 0

def test_timestamp_monotonic():
    df = SyntheticDataSource(MonitoringConfig()).load()
    assert df["timestamp"].is_monotonic_increasing

def test_reproducibility():
    config = MonitoringConfig(seed=42)
    df1 = SyntheticDataSource(config).load()
    df2 = SyntheticDataSource(config).load()
    pd.testing.assert_frame_equal(df1, df2)

def test_cpu_bounds():
    config = MonitoringConfig()
    df = SyntheticDataSource(config).load()
    assert (df["cpu_usage"] >= 0).all() and (df["cpu_usage"] <= 100).all()

