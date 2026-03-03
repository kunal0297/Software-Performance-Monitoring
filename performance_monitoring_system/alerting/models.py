from dataclasses import dataclass
from datetime import datetime
import pandas as pd

@dataclass
class Alert:
    metric: str
    severity: str
    timestamp: datetime
    value: float
    z_score: float

    @classmethod
    def from_row(cls, metric: str, row: pd.Series) -> "Alert":
        # severity should typically be computed by the caller and supplied in row
        z_score = row.get(f"{metric}_z_score", 0.0)
        severity = row.get("severity", "WARNING")
        return cls(
            metric=metric,
            severity=severity,
            timestamp=row["timestamp"],
            value=row[metric],
            z_score=z_score
        )
