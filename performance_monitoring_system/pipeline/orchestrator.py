from pathlib import Path
import pandas as pd
from ..config import MonitoringConfig
from ..ingestion.synthetic import SyntheticDataSource
from ..ingestion.file_source import CSVDataSource, ParquetDataSource
from ..baseline.rolling import apply_rolling_baseline
from ..baseline.ewma import apply_ewma
from ..detection.zscore import detect_zscore
from ..detection.cusum import apply_cusum
from ..detection.breach import apply_breach_logic
from ..alerting.models import Alert
from ..alerting.registry import AlertRegistry
from ..alerting.logger import configure_logger, emit_alert

class MonitoringPipeline:
    """Pipeline for monitoring performance metrics."""

    def __init__(self, config: MonitoringConfig):
        self.config = config

    def run(self) -> None:
        # Choose data source: file-based or synthetic
        if self.config.data_file:
            data_path = Path(self.config.data_file)
            ext = data_path.suffix.lower()
            if ext == ".csv":
                source = CSVDataSource(self.config.data_file, self.config.metrics)
            elif ext in (".parquet", ".parq"):
                source = ParquetDataSource(self.config.data_file, self.config.metrics)
            else:
                raise ValueError(f"Unsupported file type '{ext}'. Supported: .csv, .parquet")
            df = source.load()
        else:
            df = SyntheticDataSource(self.config).load()

        logger = configure_logger(self.config.output_dir)
        registry = AlertRegistry()

        # derive metric columns dynamically (exclude timestamp)
        metric_columns = [c for c in df.columns if c != "timestamp"]
        for col in metric_columns:
            df = apply_rolling_baseline(df, col, self.config.rolling_window)
            df = apply_ewma(df, col, self.config.ewma_alpha)
            mode = self.config.detector_mode
            if mode == "zscore":
                df = detect_zscore(df, col, self.config.z_threshold)
                df = apply_breach_logic(df, col, self.config.consecutive_n, self.config.cooldown_window)
            elif mode == "cusum":
                # compute std proxy for scaling k/h
                std_series = df[f"{col}_rolling_std"].dropna()
                std_proxy = std_series.mean() if not std_series.empty else 1.0
                k = self.config.cusum_k * std_proxy
                h = self.config.cusum_h * std_proxy
                df = apply_cusum(df, col, k, h)
                # synthesize a z_score-like proxy for severity classification
                df[f"{col}_z_score"] = df[[f"{col}_cusum_pos", f"{col}_cusum_neg"]].max(axis=1) / max(std_proxy, 1e-9)
                df = apply_breach_logic(df, col, self.config.consecutive_n, self.config.cooldown_window, flag_column=f"{col}_cusum_flag")
            elif mode == "both":
                df = detect_zscore(df, col, self.config.z_threshold)
                std_series = df[f"{col}_rolling_std"].dropna()
                std_proxy = std_series.mean() if not std_series.empty else 1.0
                k = self.config.cusum_k * std_proxy
                h = self.config.cusum_h * std_proxy
                df = apply_cusum(df, col, k, h)
                df[f"{col}_combined_flag"] = df[f"{col}_z_flag"] | df[f"{col}_cusum_flag"]
                df = apply_breach_logic(df, col, self.config.consecutive_n, self.config.cooldown_window, flag_column=f"{col}_combined_flag")
            else:
                raise ValueError(f"Unknown detector mode '{mode}'. Choose 'zscore', 'cusum' or 'both'.")

            alert_rows = df[df[f"{col}_alert"] == True]
            for row in alert_rows.itertuples(index=False):
                row_dict = row._asdict()
                # determine severity based on detector mode and config thresholds
                z_score_val = row_dict.get(f"{col}_z_score", 0.0)
                # compute cusum value as max of pos/neg if present
                cusum_val = max(
                    row_dict.get(f"{col}_cusum_pos", 0.0),
                    row_dict.get(f"{col}_cusum_neg", 0.0),
                )
                mode = self.config.detector_mode
                if mode == "zscore":
                    severity = "CRITICAL" if abs(z_score_val) > self.config.critical_z_threshold else "WARNING"
                elif mode == "cusum":
                    severity = "CRITICAL" if abs(cusum_val) > self.config.critical_cusum_threshold else "WARNING"
                elif mode == "both":
                    if abs(z_score_val) > self.config.critical_z_threshold:
                        severity = "CRITICAL"
                    elif abs(cusum_val) > self.config.critical_cusum_threshold:
                        severity = "CRITICAL"
                    else:
                        severity = "WARNING"
                else:
                    severity = "WARNING"
                alert = Alert(
                    metric=col,
                    severity=severity,
                    timestamp=row_dict["timestamp"],
                    value=row_dict[col],
                    z_score=z_score_val,
                )
                registry.add(alert)
                emit_alert(logger, alert)
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)
        registry.export_json(f"{self.config.output_dir}/alerts.json")
        registry.export_csv(f"{self.config.output_dir}/alerts.csv")
        alerts = registry.get_all()
        from collections import Counter
        metric_counter = Counter(a.metric for a in alerts)
        severity_counter = Counter(a.severity for a in alerts)
        print("Run Summary:")
        print("-------------")
        print(f"Total Alerts    : {len(alerts)}")
        if metric_counter:
            for metric, count in metric_counter.items():
                print(f"{metric} Alerts : {count}")
        else:
            print("No metric-specific alerts.")
        print(f"CRITICAL        : {severity_counter.get('CRITICAL', 0)}")
        print(f"WARNING         : {severity_counter.get('WARNING', 0)}")
        print(f"Output saved to : {self.config.output_dir}")
