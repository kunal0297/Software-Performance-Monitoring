import json
import csv
import tempfile
from pathlib import Path
from datetime import datetime
from performance_monitoring_system.alerting.models import Alert
from performance_monitoring_system.alerting.registry import AlertRegistry

def test_summary_counts():
    registry = AlertRegistry()
    registry.add(Alert('cpu_usage', 'WARNING', datetime.now(), 50.0, 3.5))
    registry.add(Alert('cpu_usage', 'WARNING', datetime.now(), 52.0, 3.8))
    registry.add(Alert('cpu_usage', 'CRITICAL', datetime.now(), 60.0, 4.5))
    registry.add(Alert('memory_usage', 'WARNING', datetime.now(), 70.0, 3.1))
    summary = registry.get_summary()
    assert summary['total'] == 4
    assert summary['by_metric']['cpu_usage'] == 3
    assert summary['by_severity']['CRITICAL'] == 1

def test_export_json(tmp_path):
    registry = AlertRegistry()
    registry.add(Alert('cpu_usage', 'WARNING', datetime.now(), 50.0, 3.5))
    registry.add(Alert('cpu_usage', 'CRITICAL', datetime.now(), 60.0, 4.5))
    path = tmp_path / "alerts.json"
    registry.export_json(str(path))
    with open(path) as f:
        data = json.load(f)
    assert len(data) == 2

def test_export_csv(tmp_path):
    registry = AlertRegistry()
    registry.add(Alert('cpu_usage', 'WARNING', datetime.now(), 50.0, 3.5))
    registry.add(Alert('memory_usage', 'CRITICAL', datetime.now(), 70.0, 4.2))
    path = tmp_path / "alerts.csv"
    registry.export_csv(str(path))
    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    assert len(rows) == 2
    assert 'metric' in reader.fieldnames
    assert 'severity' in reader.fieldnames
