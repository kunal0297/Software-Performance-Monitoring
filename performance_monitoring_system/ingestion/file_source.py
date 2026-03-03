from __future__ import annotations

import pandas as pd
from pathlib import Path
from typing import Optional, List
from .base import DataSource


def _validate_and_filter(df: pd.DataFrame, required_cols: list) -> pd.DataFrame:
    # Keep the requested column order and return a copy so callers can work
    # with a stable DataFrame slice.
    missing = set(required_cols) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    ordered = [c for c in required_cols if c in df.columns]
    return df[ordered].copy()


class CSVDataSource(DataSource):
    def __init__(self, path: str, metrics: Optional[List[str]] = None):
        self.path = path
        self.metrics = metrics

    def load(self) -> pd.DataFrame:
        df = pd.read_csv(self.path)
        if self.metrics is None:
            required = ["timestamp", "cpu_usage", "memory_usage", "event_latency"]
        else:
            required = ["timestamp"] + list(self.metrics)
        return _validate_and_filter(df, required)


class ParquetDataSource(DataSource):
    def __init__(self, path: str, metrics: Optional[List[str]] = None):
        self.path = path
        self.metrics = metrics

    def load(self) -> pd.DataFrame:
        try:
            import pyarrow  # noqa: F401
        except ImportError:
            raise ImportError("pyarrow is not installed. To read Parquet files run: pip install pyarrow")
        df = pd.read_parquet(self.path)
        if self.metrics is None:
            required = ["timestamp", "cpu_usage", "memory_usage", "event_latency"]
        else:
            required = ["timestamp"] + list(self.metrics)
        return _validate_and_filter(df, required)
