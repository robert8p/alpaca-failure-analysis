from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from failure_analysis import AnalysisConfig, exclude_likely_truncated_tail, read_signal_history, write_outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="Run loser-first analysis on an Alpaca signal-history CSV.")
    parser.add_argument("csv", nargs="?", default=str(ROOT / "data" / "alpaca_live_signal_history.csv"))
    parser.add_argument("--output", default=str(ROOT / "output"))
    parser.add_argument("--net-target", type=float, default=3.0)
    parser.add_argument("--cost", type=float, default=0.5)
    parser.add_argument("--stop", type=float, default=2.0)
    parser.add_argument("--minimum-group-size", type=int, default=15)
    parser.add_argument(
        "--include-likely-truncated-tail", action="store_true",
        help="Include the final date/scan block even when a round export cap suggests it is incomplete.",
    )
    args = parser.parse_args()

    config = AnalysisConfig(
        net_target_pct=args.net_target,
        estimated_round_trip_cost_pct=args.cost,
        stop_loss_pct=args.stop,
        minimum_group_size=args.minimum_group_size,
    )
    raw = read_signal_history(args.csv)
    if not args.include_likely_truncated_tail:
        raw, excluded = exclude_likely_truncated_tail(raw)
        if excluded:
            print(
                "Excluded likely truncated tail: "
                f"{excluded['trade_date']} {excluded['scan_type']} "
                f"({excluded['rows_in_export']} rows)"
            )
    paths = write_outputs(raw, args.output, config)
    print("Analysis complete")
    for name, path in paths.items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
