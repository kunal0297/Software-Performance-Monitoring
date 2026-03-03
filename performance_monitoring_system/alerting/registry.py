from __future__ import annotations

import json
import csv
import os
import dataclasses
from pathlib import Path
from typing import List, Optional, Dict
from .models import Alert

class AlertRegistry:
    """Registry for storing and exporting alerts."""

    def __init__(self):
        self._alerts: List[Alert] = []

    def add(self, alert: Alert) -> None:
        self._alerts.append(alert)

    def get_all(self) -> List[Alert]:
        return self._alerts

    def get_summary(self) -> dict:
        total = len(self._alerts)
        by_metric = {}
        by_severity = {}
        for alert in self._alerts:
            by_metric[alert.metric] = by_metric.get(alert.metric, 0) + 1
            by_severity[alert.severity] = by_severity.get(alert.severity, 0) + 1
        return {"total": total, "by_metric": by_metric, "by_severity": by_severity}

    def export_json(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            # Write full alert records as JSON. Use default=str to keep timestamps serializable.
            json.dump([dataclasses.asdict(a) for a in self._alerts], f, default=str)

    def export_csv(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['metric', 'severity', 'timestamp', 'value', 'z_score'])
            writer.writeheader()
            for alert in self._alerts:
                # Convert dataclass to dict and write a CSV row.
                writer.writerow(dataclasses.asdict(alert))
