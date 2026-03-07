# Software Performance Monitoring System

A compact performance monitoring framework prepared as a Google Summer of Code submission. The code focuses on detecting software performance regressions (CPU, memory, event latency) and is written to fit into the ATLAS software monitoring workflow. It favors simple, DataFrame‑style transformations so it can be adapted for larger deployments (for example with Spark).

Included here are the code, tests and basic documentation so reviewers can evaluate functionality and suggested integration paths for ATLAS.

## Features

### Core Detection
- **Dynamic baselines** — Rolling window mean and standard deviation that adapt to legitimate software changes.
- **EWMA smoothing** — Exponentially weighted averaging to reduce noise before thresholding.
- **Z-score anomaly detection** — Identifies deviations using standard deviations.
- **CUSUM detection** — Cumulative-sum methodology for persistent small shifts (selectable via `--detector`).
- **Consecutive-breach validation** — Enforces multiple alerts to eliminate false positives.
- **Cooldown suppression** — Prevents alert storms during sustained degradation events.

### Intelligent Monitoring
- **Adaptive Threshold System** — Self-adjusting thresholds based on historical data patterns
- **Trend Detection** — Detects consistent increases/decreases over time
- **Pattern Recognition** — Identifies recurring anomaly patterns (periodic spikes, sustained drift)
- **Multi-metric Correlation** — Detects when multiple metrics show anomalies simultaneously
- **Anomaly Severity Scoring** — Computes comprehensive severity scores using multiple factors

### Real-time Alerting
- **Webhook/Callback System** — HTTP webhook notifications with retry logic
- **Alert Priority/Routing** — Rule-based routing with escalation policies
- **Alert Enrichment** — Adds contextual information, possible causes, and recommended actions

### Visualization & Monitoring
- **Dashboard Generation** — HTML reports with Chart.js visualizations
- **Continuous Monitoring Mode** — Real-time monitoring with pause/resume capability

### Architecture
- **Layered module architecture** — Separate ingestion, baseline, detection, intelligence, alerting, and reporting modules
- **Pluggable data sources** — Abstract interface for synthetic and real metric feeds
- **CLI entry point** — Command-line tool with argparse
- **PySpark-compatible design** — Pure DataFrame operations allow backend substitution

## Project Structure

```
performance_monitoring_system/
├── ingestion/
│   ├── base.py                  # Abstract DataSource interface
│   ├── synthetic.py             # Configurable synthetic metric generator
│   ├── file_source.py           # CSV/Parquet file support
│   └── __init__.py
├── baseline/
│   ├── rolling.py               # Rolling mean/std with min_periods=1
│   ├── ewma.py                  # Exponential smoothing via pandas.ewm()
│   └── __init__.py
├── detection/
│   ├── zscore.py                # Z-score thresholding with NaN guards
│   ├── breach.py                 # Consecutive-breach state machine
│   ├── cusum.py                 # CUSUM detection
│   └── __init__.py
├── intelligence/
│   ├── adaptive_threshold.py    # Adaptive threshold management
│   ├── trend.py                 # Trend detection
│   ├── pattern.py               # Pattern recognition
│   ├── correlation.py           # Multi-metric correlation
│   ├── severity.py              # Severity scoring
│   └── __init__.py
├── alerting/
│   ├── models.py                # Alert dataclass
│   ├── registry.py              # In-memory registry with JSON/CSV export
│   ├── logger.py                # Structured logging via logging.Formatter
│   ├── webhook.py               # Webhook/callback system
│   ├── routing.py               # Alert routing with escalation
│   ├── enrichment.py            # Alert enrichment with context
│   └── __init__.py
├── reporting/
│   ├── dashboard.py             # HTML dashboard generation
│   └── __init__.py
├── pipeline/
│   ├── orchestrator.py          # Orchestration of all layers
│   ├── continuous.py            # Continuous monitoring mode
│   └── __init__.py
├── cli/
│   ├── main.py                  # argparse entry point
│   └── __init__.py
├── tests/
│   ├── test_synthetic.py        # Data generation tests
│   ├── test_rolling.py          # Rolling baseline tests
│   ├── test_ewma.py             # EWMA tests
│   ├── test_zscore.py           # Z-score tests
│   ├── test_breach.py           # Breach logic tests
│   ├── test_registry.py         # Registry tests
│   ├── test_severity_thresholds.py
│   └── __init__.py
└── config.py                    # Central MonitoringConfig dataclass
```

## Installation

**Python 3.9+** is required.

```
bash
git clone https://github.com/kunal0297/Software-Performance-Monitoring.git
cd Software-Performance-Monitoring

python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -e ".[dev]"
```

## Usage

### Run with default settings

```
bash
python -m performance_monitoring_system.cli.main
```

### Run with custom parameters

```
bash
python -m performance_monitoring_system.cli.main --duration 500 --window 30 --z-threshold 2.5 --consecutive-n 2 --cooldown 15 --alpha 0.4 --seed 99 --output-dir ./my_output
```

### Available CLI flags

| Flag | Default | Description |
|---|---|---|
| `--duration` | 1000 | Number of data points to generate |
| `--window` | 50 | Rolling window size for baseline |
| `--z-threshold` | 3.0 | Z-score threshold for alerts |
| `--consecutive-n` | 3 | Consecutive anomalies to trigger alert |
| `--cooldown` | 10 | Steps before allowing next alert |
| `--alpha` | 0.3 | EWMA smoothing factor |
| `--seed` | 42 | Random seed for reproducibility |
| `--output-dir` | `./output` | Directory for alert outputs |
| `--data-file` | None | Path to CSV/Parquet file to ingest instead of synthetic data |
| `--metrics` | all | Comma-separated list of metric columns to read from file |
| `--detector` | zscore | Detector mode: `zscore`, `cusum`, or `both` |
| `--cusum-k` | 0.5 | CUSUM k parameter (sensitivity multiplier) |
| `--cusum-h` | 5.0 | CUSUM threshold (alarm multiplier) |
| `--critical-z-threshold` | 4.0 | Z-score threshold for marking severity as CRITICAL |
| `--critical-cusum-threshold` | 1.0 | CUSUM threshold for marking severity as CRITICAL |

### Example output

```
Run Summary:
Total Alerts : 7
CPU Alerts : 4
Memory Alerts : 2
Latency Alerts : 1
CRITICAL : 2
WARNING : 5
```

Output files:
- `alerts.json` — Full alert records with metric, severity, timestamp, value, z_score
- `alerts.csv` — CSV with headers: metric,severity,timestamp,value,z_score
- `alerts.log` — JSON-formatted log entries

## Using Real Metric Data

```bash
python -m performance_monitoring_system.cli.main \
  --data-file metrics.csv \
  --metrics cpu_usage memory_usage event_latency \
  --detector both \
  --html-report
```

### Supported formats:

- CSV
- Parquet (requires pyarrow)

### Required column:

- `timestamp`

### Optional metric columns:

Defined via `--metrics`. By default, the system will auto-detect all numeric columns.

## Running Tests

```
bash
pytest performance_monitoring_system/tests/ -v
```

| Module | What is tested |
|---|---|
| `test_synthetic.py` | Schema, length, reproducibility, temporal monotonicity, CPU bounds |
| `test_rolling.py` | Immutability, column presence, mean/std correctness, upper/lower bounds |
| `test_ewma.py` | Immutability, constant-series behavior, convergence, residuals |
| `test_zscore.py` | Zero-std safety, NaN guards, threshold logic, flag correctness |
| `test_breach.py` | Consecutive counting, streak reset, cooldown enforcement, state transitions |
| `test_registry.py` | Aggregation, JSON export, CSV headers, summary counts |

## GSoC Submission Context

This repository is supplied as the submission package for a Google Summer of Code project. It contains runnable examples, a test suite, and basic docs to make it easy for reviewers to run the code and verify behavior. The included synthetic tests illustrate expected behavior; integration with ATLAS metric feeds would require only a thin adapter for data ingestion.

## Detection Pipeline

```
Raw metrics (cpu_usage, memory_usage, event_latency)
        ↓
Rolling baseline (mean, std, upper_bound, lower_bound)
        ↓
EWMA smoothing (ewma, residual)
        ↓
Z-score detection (z_score, flag)
        ↓
Breach logic (consecutive, cooldown)
        ↓
Intelligent Analysis (adaptive thresholds, trends, patterns, correlations)
        ↓
Alert Enrichment (context, causes, actions)
        ↓
Alert Routing (webhooks, escalation)
        ↓
Alert registry
        ↓
JSON / CSV / Log export
        ↓
Dashboard Generation
```

## Design Constraints (PySpark Readiness)

1. All transform functions are **pure** — they return a new DataFrame, never mutate the input.
2. No index-dependent operations — column names only, no `.loc[]` or pandas index semantics.
3. Stateless module contracts — ingestion, baseline, detection, alerting operate independently.
4. Rolling window and EWMA use pandas built-ins (`.rolling()`, `.ewm()`) for compatibility.

## Configuration Reference

All parameters are defined in `performance_monitoring_system/config.py` as a MonitoringConfig dataclass. CLI flags map directly to these fields, allowing full customization without code modifications.

## License

MIT

## Acknowledgements

Developed for the ATLAS Experiment's Software Performance Optimization Team (SPOT).
