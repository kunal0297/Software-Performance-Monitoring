"""Abstract base class for data sources."""
import abc
import pandas as pd

class DataSource(abc.ABC):
    """Abstract base class for data sources.
    
    Defines the contract for loading data from various sources.
    All implementations must return a DataFrame with columns:
    timestamp, cpu_usage, memory_usage, event_latency
    """

    @abc.abstractmethod
    def load(self) -> pd.DataFrame:
        """Load data as a DataFrame."""