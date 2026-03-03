import argparse
from ..config import MonitoringConfig
from ..pipeline.orchestrator import MonitoringPipeline

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the performance monitor (generates alerts and saves output)")
    parser.add_argument("--duration", type=int, default=MonitoringConfig().duration, help="How many data points to generate")
    parser.add_argument("--window", type=int, default=MonitoringConfig().rolling_window, help="Rolling baseline window size")
    parser.add_argument("--z-threshold", type=float, default=MonitoringConfig().z_threshold, help="Z-score threshold for flags")
    parser.add_argument("--consecutive-n", type=int, default=MonitoringConfig().consecutive_n, help="Number of consecutive flags required to alert")
    parser.add_argument("--cooldown", type=int, default=MonitoringConfig().cooldown_window, help="Cooldown period after an alert")
    parser.add_argument("--alpha", type=float, default=MonitoringConfig().ewma_alpha, help="EWMA smoothing factor")
    parser.add_argument("--seed", type=int, default=MonitoringConfig().seed, help="Random seed for synthetic data")
    parser.add_argument("--output-dir", type=str, default=MonitoringConfig().output_dir, help="Where to write alerts and logs")
    parser.add_argument("--data-file", type=str, default=MonitoringConfig().data_file, help="CSV/Parquet file to read instead of synthetic data")
    parser.add_argument("--metrics", nargs='+', type=str, default=MonitoringConfig().metrics, help="Metric column names to read from the file")
    parser.add_argument("--detector", type=str, choices=["zscore","cusum","both"], default=MonitoringConfig().detector_mode, help="Which detector(s) to run")
    parser.add_argument("--cusum-k", type=float, default=MonitoringConfig().cusum_k, help="CUSUM k (sensitivity)")
    parser.add_argument("--cusum-h", type=float, default=MonitoringConfig().cusum_h, help="CUSUM h (alarm threshold)")
    args = parser.parse_args()
    config = MonitoringConfig(
        duration=args.duration,
        rolling_window=args.window,
        z_threshold=args.z_threshold,
        consecutive_n=args.consecutive_n,
        cooldown_window=args.cooldown,
        ewma_alpha=args.alpha,
        seed=args.seed,
        output_dir=args.output_dir,
        data_file=args.data_file,
        metrics=args.metrics,
        detector_mode=args.detector,
        cusum_k=args.cusum_k,
        cusum_h=args.cusum_h
    )
    MonitoringPipeline(config).run()

if __name__ == "__main__":
    main()
