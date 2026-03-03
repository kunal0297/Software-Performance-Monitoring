import pandas as pd
from pathlib import Path

from performance_monitoring_system.config import MonitoringConfig
from performance_monitoring_system.pipeline.orchestrator import MonitoringPipeline


def test_pipeline_uses_config_threshold(tmp_path):
    # prepare a tiny CSV to drive detection
    csv_path = tmp_path / "data.csv"
    df = pd.DataFrame({
        "timestamp": pd.date_range("2024-01-01", periods=3, freq="1s"),
        # values chosen so that the second point is an outlier
        "cpu_usage": [10.0, 200.0, 10.0],
    })
    df.to_csv(csv_path, index=False)

    config = MonitoringConfig(
        data_file=str(csv_path),
        metrics=["cpu_usage"],
        detector_mode="zscore",
        z_threshold=0.0,  # trigger a flag on any deviation
        consecutive_n=1,   # single point sufficient for an alert
    )
    # set a very low critical threshold so that the outlier becomes CRITICAL
    config.critical_z_threshold = 0.1

    # run pipeline, outputs to tmp_path/output by default
    config.output_dir = str(tmp_path / "output")
    pipeline = MonitoringPipeline(config)
    pipeline.run()

    alerts_file = Path(config.output_dir) / "alerts.json"
    alerts = pd.read_json(alerts_file)
    # at least one critical alert should be generated given the low threshold
    assert "CRITICAL" in alerts["severity"].values
