from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Optional
import json
import math
import re

import numpy as np
import pandas as pd


NUMERIC_COLUMNS = [
    "rank", "signal_value", "threshold_value", "price", "prior_close",
    "return_5m_pct", "return_15m_pct", "return_30m_pct", "return_60m_pct",
    "return_to_close_pct", "max_gain_pct", "max_drawdown_pct", "close_price",
    "post_signal_high", "post_signal_low", "post_signal_volume", "bar_count",
]

REQUIRED_COLUMNS = {
    "trade_date", "scan_type", "symbol", "status", "price", "rank",
    "signal_value", "return_to_close_pct", "max_gain_pct", "max_drawdown_pct",
}


@dataclass(frozen=True)
class AnalysisConfig:
    net_target_pct: float = 3.0
    estimated_round_trip_cost_pct: float = 0.5
    stop_loss_pct: float = 2.0
    minimum_group_size: int = 15

    @property
    def gross_target_pct(self) -> float:
        return self.net_target_pct + self.estimated_round_trip_cost_pct

    def to_dict(self) -> dict:
        result = asdict(self)
        result["gross_target_pct"] = self.gross_target_pct
        return result


def _as_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series.fillna(False)
    return series.astype(str).str.strip().str.lower().isin({"true", "1", "yes", "y"})


def read_signal_history(source: str | Path | object) -> pd.DataFrame:
    df = pd.read_csv(source)
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}")
    df.attrs["source_export_rows"] = int(len(df))
    return df


def detect_likely_truncated_tail(raw: pd.DataFrame) -> Optional[dict]:
    """Detect a likely clipped final date/scan block in exports capped at round row limits."""
    if len(raw) not in {100, 500, 1000, 5000, 10000, 50000} or len(raw) < 20:
        return None
    pairs = list(zip(raw["trade_date"].astype(str), raw["scan_type"].astype(str).str.lower()))
    tail_pair = pairs[-1]
    trailing_rows = 0
    for pair in reversed(pairs):
        if pair != tail_pair:
            break
        trailing_rows += 1
    if trailing_rows < 20 or all(pair == tail_pair for pair in pairs):
        return None
    return {
        "trade_date": tail_pair[0],
        "scan_type": tail_pair[1],
        "rows_in_export": int(sum(pair == tail_pair for pair in pairs)),
        "trailing_rows": int(trailing_rows),
        "source_export_rows": int(len(raw)),
    }


def exclude_likely_truncated_tail(raw: pd.DataFrame) -> tuple[pd.DataFrame, Optional[dict]]:
    info = detect_likely_truncated_tail(raw)
    if not info:
        return raw.copy(), None
    date_text = raw["trade_date"].astype(str)
    scan_text = raw["scan_type"].astype(str).str.lower()
    keep = ~((date_text == info["trade_date"]) & (scan_text == info["scan_type"]))
    filtered = raw.loc[keep].copy()
    filtered.attrs["source_export_rows"] = int(len(raw))
    filtered.attrs["excluded_likely_truncated_tail"] = info
    return filtered, info


def _instrument_proxy(symbol: str) -> str:
    """Heuristic only. The source export does not contain Alpaca asset class/type."""
    s = str(symbol or "").upper().strip()
    if any(token in s for token in (".WS", ".WT", "/WS", "-WS")):
        return "warrant_proxy"
    if any(token in s for token in (".RT", "/RT", "-RT")):
        return "right_proxy"
    if any(token in s for token in (".UN", "/U", "-U")):
        return "unit_proxy"
    # Single-letter symbols are legitimate ordinary shares; do not suffix-classify them.
    if len(s) > 1 and s.endswith("W"):
        return "warrant_proxy"
    return "ordinary_or_unknown"


def prepare_history(raw: pd.DataFrame, config: AnalysisConfig) -> pd.DataFrame:
    source_attrs = dict(raw.attrs)
    df = raw.copy()
    df.attrs.update(source_attrs)
    numeric_updates = {
        col: pd.to_numeric(df.loc[:, col], errors="coerce")
        for col in NUMERIC_COLUMNS
        if col in df.columns
    }
    if numeric_updates:
        df = df.assign(**numeric_updates)
        df.attrs.update(source_attrs)

    df["trade_date"] = pd.to_datetime(df["trade_date"], errors="coerce").dt.date
    df["scan_type"] = df["scan_type"].astype(str).str.strip().str.lower()
    df["status"] = df["status"].astype(str).str.strip().str.lower()
    df["symbol"] = df["symbol"].astype(str).str.strip().str.upper()
    df["is_completed"] = df["status"].eq("completed")
    df["instrument_proxy"] = df["symbol"].map(_instrument_proxy)

    gross_target = config.gross_target_pct
    costs = config.estimated_round_trip_cost_pct
    stop = abs(config.stop_loss_pct)

    usable = (
        df["is_completed"]
        & df["max_gain_pct"].notna()
        & df["max_drawdown_pct"].notna()
        & df["return_to_close_pct"].notna()
    )
    df["analysis_usable"] = usable
    df["net_return_to_close_pct"] = df["return_to_close_pct"] - costs
    df["net_max_gain_pct"] = df["max_gain_pct"] - costs
    df["target_available"] = usable & df["max_gain_pct"].ge(gross_target)
    df["target_sustained_to_close"] = usable & df["return_to_close_pct"].ge(gross_target)
    df["positive_net_to_close"] = usable & df["return_to_close_pct"].gt(costs)
    df["stop_touched"] = usable & df["max_drawdown_pct"].le(-stop)
    df["target_and_stop_both_seen"] = df["target_available"] & df["stop_touched"]
    df["clean_target_proxy"] = df["target_available"] & ~df["stop_touched"]
    df["spike_then_negative_close"] = df["target_available"] & df["return_to_close_pct"].lt(0)
    df["signal_excess"] = df["signal_value"] - df["threshold_value"]

    conditions = [
        ~df["analysis_usable"],
        df["target_sustained_to_close"],
        df["spike_then_negative_close"],
        df["target_available"],
        df["max_gain_pct"].ge(costs),
    ]
    labels = [
        "unusable_data",
        "target_sustained_to_close",
        "spike_then_reversal",
        "target_available_not_sustained",
        "insufficient_continuation",
    ]
    df["failure_class"] = np.select(conditions, labels, default="no_economic_continuation")

    price_bins = [-np.inf, 1, 2, 5, 20, 50, np.inf]
    price_labels = ["< $1", "$1–2", "$2–5", "$5–20", "$20–50", "$50+"]
    df["price_band"] = pd.cut(df["price"], bins=price_bins, labels=price_labels, right=False)

    rank_bins = [-np.inf, 5, 10, 20, 50, 100, np.inf]
    rank_labels = ["1–5", "6–10", "11–20", "21–50", "51–100", "101+"]
    df["rank_band"] = pd.cut(df["rank"], bins=rank_bins, labels=rank_labels, right=True)

    for horizon in (5, 15, 30, 60):
        col = f"return_{horizon}m_pct"
        if col in df.columns:
            df[f"trajectory_{horizon}m"] = pd.cut(
                df[col],
                bins=[-np.inf, -3, -1, 0, 1, 3, np.inf],
                labels=["< -3%", "-3% to -1%", "-1% to 0%", "0% to 1%", "1% to 3%", "> 3%"],
                right=False,
            )
    return df


def _safe_pct(series: pd.Series) -> float:
    if len(series) == 0:
        return float("nan")
    return float(series.astype(float).mean() * 100.0)


def performance_metrics(group: pd.DataFrame) -> dict:
    usable = group[group["analysis_usable"]].copy()
    if usable.empty:
        return {
            "n": int(len(group)), "usable_n": 0, "trading_days": 0,
            "target_available_pct": np.nan, "clean_target_proxy_pct": np.nan,
            "target_sustained_to_close_pct": np.nan, "positive_net_to_close_pct": np.nan,
            "stop_touched_pct": np.nan, "spike_reversal_pct": np.nan,
            "median_net_return_to_close_pct": np.nan, "mean_net_return_to_close_pct": np.nan,
            "median_max_gain_pct": np.nan, "median_max_drawdown_pct": np.nan,
        }
    return {
        "n": int(len(group)),
        "usable_n": int(len(usable)),
        "trading_days": int(usable["trade_date"].nunique()),
        "target_available_pct": _safe_pct(usable["target_available"]),
        "clean_target_proxy_pct": _safe_pct(usable["clean_target_proxy"]),
        "target_sustained_to_close_pct": _safe_pct(usable["target_sustained_to_close"]),
        "positive_net_to_close_pct": _safe_pct(usable["positive_net_to_close"]),
        "stop_touched_pct": _safe_pct(usable["stop_touched"]),
        "spike_reversal_pct": _safe_pct(usable["spike_then_negative_close"]),
        "median_net_return_to_close_pct": float(usable["net_return_to_close_pct"].median()),
        "mean_net_return_to_close_pct": float(usable["net_return_to_close_pct"].mean()),
        "median_max_gain_pct": float(usable["max_gain_pct"].median()),
        "median_max_drawdown_pct": float(usable["max_drawdown_pct"].median()),
    }


def segment_table(df: pd.DataFrame, by: Iterable[str]) -> pd.DataFrame:
    by = list(by)
    records: list[dict] = []
    for key, group in df.groupby(by, observed=True, dropna=False):
        if not isinstance(key, tuple):
            key = (key,)
        record = {column: value for column, value in zip(by, key)}
        record.update(performance_metrics(group))
        records.append(record)
    return pd.DataFrame(records)


def data_quality_summary(df: pd.DataFrame) -> dict:
    counts = (
        df.groupby(["trade_date", "scan_type", "status"], dropna=False)
        .size().reset_index(name="rows")
        .sort_values(["trade_date", "scan_type", "status"])
    )
    source_rows = int(df.attrs.get("source_export_rows", len(df)))
    possible_cap = source_rows in {100, 500, 1000, 5000, 10000, 50000}
    warnings: list[str] = []
    excluded_tail = df.attrs.get("excluded_likely_truncated_tail")
    if possible_cap:
        warnings.append(
            f"The source export contains exactly {source_rows:,} rows, which may indicate an export limit."
        )
    if excluded_tail:
        warnings.append(
            "The likely truncated tail segment was excluded from analysis: "
            f"{excluded_tail['trade_date']} {excluded_tail['scan_type']} "
            f"({excluded_tail['rows_in_export']:,} exported rows)."
        )
    elif possible_cap:
        warnings.append("The oldest date/scan segment may be incomplete.")
    failed = int((~df["is_completed"]).sum())
    if failed:
        warnings.append(f"{failed:,} rows are not completed and are excluded from outcome calculations.")
    required_path = {"return_5m_pct", "return_15m_pct", "return_30m_pct", "return_60m_pct"}
    if not required_path.issubset(df.columns):
        warnings.append("One or more early-return fields are missing, limiting trajectory analysis.")
    warnings.append(
        "The export contains maximum gain and maximum drawdown, but not their time order. "
        "A row that touched both target and stop cannot be labelled target-before-stop without minute-level paths."
    )
    warnings.append(
        "Bid/ask spread, depth, VWAP, relative volume, float, market cap and news fields are absent. "
        "This version identifies associations, not complete causal explanations."
    )
    return {
        "rows": int(len(df)),
        "source_export_rows": source_rows,
        "completed_rows": int(df["is_completed"].sum()),
        "failed_rows": failed,
        "trading_days": int(pd.Series(df["trade_date"]).nunique()),
        "possible_export_cap": possible_cap,
        "warnings": warnings,
        "counts": counts,
    }


def _candidate_masks(frame: pd.DataFrame) -> list[tuple[str, pd.Series, str]]:
    candidates: list[tuple[str, pd.Series, str]] = []
    price = frame["price"]
    rank = frame["rank"]
    signal = frame["signal_value"]

    for threshold in (0.5, 1, 2, 3, 5):
        candidates.append((f"Keep price ≥ ${threshold:g}", price.ge(threshold), "entry_filter"))
    for threshold in (20, 50, 100):
        candidates.append((f"Keep price < ${threshold:g}", price.lt(threshold), "entry_filter"))
    for threshold in (5, 10, 20, 50, 100):
        candidates.append((f"Keep rank ≤ {threshold}", rank.le(threshold), "entry_filter"))
    for threshold in (10, 20, 50, 100):
        candidates.append((f"Keep rank > {threshold}", rank.gt(threshold), "entry_filter"))
    candidates.append((
        "Exclude warrant/right/unit symbol proxies",
        frame["instrument_proxy"].eq("ordinary_or_unknown"),
        "entry_filter_heuristic",
    ))

    scan = str(frame["scan_type"].iloc[0]) if not frame.empty else ""
    if scan == "midday":
        for threshold in (20, 30, 40, 50):
            candidates.append((f"Keep signal return < {threshold}%", signal.lt(threshold), "entry_filter"))
            candidates.append((f"Keep signal return ≥ {threshold}%", signal.ge(threshold), "entry_filter"))
        candidates.extend([
            ("Keep signal return 13.8%–20%", signal.ge(13.776879) & signal.lt(20), "entry_filter"),
            ("Keep signal return 20%–30%", signal.ge(20) & signal.lt(30), "entry_filter"),
            ("Keep signal return 30%–40%", signal.ge(30) & signal.lt(40), "entry_filter"),
            ("Keep signal return 40%–50%", signal.ge(40) & signal.lt(50), "entry_filter"),
        ])
    elif scan == "preopen" and signal.notna().any():
        quantiles = sorted(set(float(x) for x in signal.dropna().quantile([0.25, 0.5, 0.75]).values))
        for threshold in quantiles:
            candidates.append((f"Keep pre-open score ≥ {threshold:.3f}", signal.ge(threshold), "entry_filter"))
            candidates.append((f"Keep pre-open score < {threshold:.3f}", signal.lt(threshold), "entry_filter"))
    return candidates


def candidate_rule_table(df: pd.DataFrame, config: AnalysisConfig) -> pd.DataFrame:
    records: list[dict] = []
    for scan_type, scan_df in df[df["analysis_usable"]].groupby("scan_type"):
        baseline = performance_metrics(scan_df)
        for rule, mask, rule_type in _candidate_masks(scan_df):
            retained = scan_df[mask.fillna(False)]
            if retained.empty:
                continue
            m = performance_metrics(retained)
            record = {
                "scan_type": scan_type,
                "rule": rule,
                "rule_type": rule_type,
                **m,
                "retained_pct": 100.0 * len(retained) / max(len(scan_df), 1),
                "target_available_lift_pp": m["target_available_pct"] - baseline["target_available_pct"],
                "clean_target_lift_pp": m["clean_target_proxy_pct"] - baseline["clean_target_proxy_pct"],
                "positive_net_close_lift_pp": m["positive_net_to_close_pct"] - baseline["positive_net_to_close_pct"],
                "median_net_close_lift_pp": m["median_net_return_to_close_pct"] - baseline["median_net_return_to_close_pct"],
                "stop_reduction_pp": baseline["stop_touched_pct"] - m["stop_touched_pct"],
                "baseline_n": baseline["usable_n"],
                "baseline_target_available_pct": baseline["target_available_pct"],
                "baseline_median_net_close_pct": baseline["median_net_return_to_close_pct"],
            }
            enough = m["usable_n"] >= config.minimum_group_size and m["trading_days"] >= 2
            if not enough:
                quality = "insufficient_sample"
            elif (
                record["median_net_close_lift_pp"] >= 0.5
                and record["positive_net_close_lift_pp"] >= 5
                and record["stop_reduction_pp"] >= 0
            ):
                quality = "promising_exclusion_candidate"
            elif record["stop_reduction_pp"] >= 10 and record["median_net_close_lift_pp"] >= 0:
                quality = "risk_reduction_candidate"
            else:
                quality = "exploratory_only"
            record["quality_label"] = quality
            records.append(record)
    result = pd.DataFrame(records)
    if result.empty:
        return result
    result["rule_score"] = (
        result["positive_net_close_lift_pp"].fillna(0)
        + 1.5 * result["median_net_close_lift_pp"].fillna(0)
        + 0.5 * result["stop_reduction_pp"].fillna(0)
        + 0.25 * result["target_available_lift_pp"].fillna(0)
    )
    return result.sort_values(["scan_type", "quality_label", "rule_score"], ascending=[True, True, False])


def trajectory_table(df: pd.DataFrame, horizon: int = 5) -> pd.DataFrame:
    bucket = f"trajectory_{horizon}m"
    if bucket not in df.columns:
        return pd.DataFrame()
    return segment_table(df[df["analysis_usable"]], ["scan_type", bucket])


def failure_class_table(df: pd.DataFrame) -> pd.DataFrame:
    usable = df[df["analysis_usable"]]
    out = (
        usable.groupby(["scan_type", "failure_class"], observed=True)
        .size().reset_index(name="rows")
    )
    totals = usable.groupby("scan_type").size().rename("total")
    out = out.join(totals, on="scan_type")
    out["pct"] = out["rows"] / out["total"] * 100.0
    return out.sort_values(["scan_type", "rows"], ascending=[True, False])


def build_report(df: pd.DataFrame, config: AnalysisConfig) -> str:
    quality = data_quality_summary(df)
    usable = df[df["analysis_usable"]]
    headline = segment_table(usable, ["scan_type"]).sort_values("scan_type")
    price = segment_table(usable, ["scan_type", "price_band"])
    rank = segment_table(usable, ["scan_type", "rank_band"])
    rules = candidate_rule_table(df, config)
    failures = failure_class_table(df)

    lines = [
        "# Alpaca loser-first failure analysis",
        "",
        "## Objective",
        "",
        f"Understand why alerts failed to provide a realistic **{config.net_target_pct:.1f}% net return**. "
        f"The analysis assumes **{config.estimated_round_trip_cost_pct:.1f}% round-trip execution costs**, "
        f"so the observable gross target is **{config.gross_target_pct:.1f}%**.",
        "",
        "## Data health",
        "",
        f"- Rows: {quality['rows']:,}",
        f"- Completed and usable: {int(df['analysis_usable'].sum()):,}",
        f"- Non-completed: {quality['failed_rows']:,}",
        f"- Trading dates represented: {quality['trading_days']}",
    ]
    for warning in quality["warnings"]:
        lines.append(f"- Warning: {warning}")

    lines += ["", "## Headline performance", "", headline.round(2).to_markdown(index=False)]
    lines += ["", "## Failure classes", "", failures.round(2).to_markdown(index=False)]
    lines += ["", "## Price-band evidence", "", price.round(2).to_markdown(index=False)]
    lines += ["", "## Rank-band evidence", "", rank.round(2).to_markdown(index=False)]

    if not rules.empty:
        shortlisted = rules[
            rules["quality_label"].isin(["promising_exclusion_candidate", "risk_reduction_candidate"])
        ].groupby("scan_type", group_keys=False).head(8)
        lines += [
            "", "## Candidate exclusion rules", "",
            "These are discovery-stage associations only. They must be frozen and tested on later untouched dates before live use.",
            "",
            shortlisted[[
                "scan_type", "rule", "quality_label", "usable_n", "trading_days", "retained_pct",
                "positive_net_to_close_pct", "target_available_pct", "median_net_return_to_close_pct",
                "stop_touched_pct", "positive_net_close_lift_pp", "median_net_close_lift_pp", "stop_reduction_pp",
            ]].round(2).to_markdown(index=False) if not shortlisted.empty else "No rule passed the provisional discovery thresholds.",
        ]

    lines += [
        "", "## Interpretation boundary", "",
        "- `target_available` means the post-signal high was at least the gross target above the recorded signal price.",
        "- It does not prove the target occurred before a stop-loss because the CSV does not contain the minute-by-minute path.",
        "- Early 5/15/30/60-minute returns are post-trigger outcomes. They may support trade-management rules, but must not be misrepresented as entry-time predictors.",
        "- Trigger-time spread, quote depth, VWAP, relative volume, float, market capitalisation and news data are required for a complete explanation.",
        "",
        "## Next evidence to capture",
        "",
        "Capture a frozen feature snapshot at each trigger and the full one-minute post-trigger path. Then test whether candidate negative filters remain effective on at least 20–30 later sessions.",
    ]
    return "\n".join(lines)


def write_outputs(raw: pd.DataFrame, output_dir: str | Path, config: AnalysisConfig) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    df = prepare_history(raw, config)

    paths = {
        "classified_alerts": output / "classified_alerts.csv",
        "headline_performance": output / "headline_performance.csv",
        "failure_classes": output / "failure_classes.csv",
        "price_segments": output / "price_segments.csv",
        "rank_segments": output / "rank_segments.csv",
        "trajectory_5m": output / "trajectory_5m.csv",
        "candidate_rules": output / "candidate_exclusion_rules.csv",
        "report": output / "failure_analysis_report.md",
        "config": output / "analysis_config.json",
        "data_quality": output / "data_quality.json",
    }

    df.to_csv(paths["classified_alerts"], index=False)
    segment_table(df[df["analysis_usable"]], ["scan_type"]).to_csv(paths["headline_performance"], index=False)
    failure_class_table(df).to_csv(paths["failure_classes"], index=False)
    segment_table(df[df["analysis_usable"]], ["scan_type", "price_band"]).to_csv(paths["price_segments"], index=False)
    segment_table(df[df["analysis_usable"]], ["scan_type", "rank_band"]).to_csv(paths["rank_segments"], index=False)
    trajectory_table(df, 5).to_csv(paths["trajectory_5m"], index=False)
    candidate_rule_table(df, config).to_csv(paths["candidate_rules"], index=False)
    paths["report"].write_text(build_report(df, config), encoding="utf-8")
    paths["config"].write_text(json.dumps(config.to_dict(), indent=2), encoding="utf-8")

    quality = data_quality_summary(df)
    quality_json = {k: v for k, v in quality.items() if k != "counts"}
    paths["data_quality"].write_text(json.dumps(quality_json, indent=2, default=str), encoding="utf-8")
    return paths
