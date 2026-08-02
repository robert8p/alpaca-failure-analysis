from __future__ import annotations

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd
import plotly.express as px
import streamlit as st

from failure_analysis import (
    AnalysisConfig,
    build_report,
    candidate_rule_table,
    data_quality_summary,
    detect_likely_truncated_tail,
    exclude_likely_truncated_tail,
    failure_class_table,
    prepare_history,
    read_signal_history,
    segment_table,
    trajectory_table,
)

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data" / "alpaca_live_signal_history.csv"

st.set_page_config(page_title="Alpaca Failure Analysis", page_icon="🔎", layout="wide")
st.markdown(
    """
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1450px;}
.hero {padding: 1.4rem 1.6rem; border: 1px solid rgba(128,128,128,.25); border-radius: 18px;
       background: linear-gradient(135deg, rgba(61,90,254,.12), rgba(0,200,180,.08)); margin-bottom: 1rem;}
.hero h1 {margin: 0; font-size: 2rem;}
.hero p {margin: .45rem 0 0 0; opacity: .78;}
[data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.22); padding: .8rem; border-radius: 14px;}
.small-note {opacity: .72; font-size: .92rem;}
</style>
<div class="hero">
  <h1>Loser-first signal analysis</h1>
  <p>Find the conditions that repeatedly turn a valid momentum trigger into an unprofitable trade.</p>
</div>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Trade assumptions")
    net_target = st.number_input("Required net profit (%)", min_value=0.1, max_value=25.0, value=3.0, step=0.1)
    cost = st.number_input("Estimated round-trip costs (%)", min_value=0.0, max_value=5.0, value=0.5, step=0.1)
    stop = st.number_input("Reference stop-loss (%)", min_value=0.1, max_value=20.0, value=2.0, step=0.1)
    minimum_group = st.number_input("Minimum segment size", min_value=5, max_value=500, value=15, step=5)
    st.caption("The gross target is net target + estimated costs.")

    uploaded = st.file_uploader("Upload signal-history CSV", type=["csv"])
    use_default = st.checkbox("Use bundled current export", value=True, disabled=uploaded is not None)
    exclude_truncated = st.checkbox("Exclude likely truncated tail segment", value=True)

config = AnalysisConfig(float(net_target), float(cost), float(stop), int(minimum_group))

try:
    if uploaded is not None:
        raw = read_signal_history(uploaded)
        source_name = uploaded.name
    elif use_default and DEFAULT_CSV.exists():
        raw = read_signal_history(DEFAULT_CSV)
        source_name = DEFAULT_CSV.name
    else:
        st.info("Upload an Alpaca live-signal-history CSV to begin.")
        st.stop()
    detected_tail = detect_likely_truncated_tail(raw)
    if exclude_truncated:
        raw, excluded_tail = exclude_likely_truncated_tail(raw)
    else:
        excluded_tail = None
    df = prepare_history(raw, config)
except Exception as exc:
    st.error(f"Could not analyse the CSV: {exc}")
    st.stop()

quality = data_quality_summary(df)
usable = df[df["analysis_usable"]].copy()

st.caption(f"Source: {source_name} · Gross target: {config.gross_target_pct:.1f}% · Stop reference: {config.stop_loss_pct:.1f}%")
if detected_tail and excluded_tail:
    st.info(
        f"Excluded likely truncated segment: {excluded_tail['trade_date']} {excluded_tail['scan_type']} "
        f"({excluded_tail['rows_in_export']:,} exported rows)."
    )
elif detected_tail:
    st.warning(
        f"Included a likely truncated segment: {detected_tail['trade_date']} {detected_tail['scan_type']}. "
        "Treat pooled results cautiously."
    )

cols = st.columns(5)
cols[0].metric("Rows", f"{len(df):,}")
cols[1].metric("Usable outcomes", f"{len(usable):,}")
cols[2].metric("Trading dates", f"{usable['trade_date'].nunique():,}")
cols[3].metric("Gross target", f"{config.gross_target_pct:.1f}%")
cols[4].metric("Ambiguous target + stop", f"{int(usable['target_and_stop_both_seen'].sum()):,}")

for warning in quality["warnings"]:
    st.warning(warning)

page = st.tabs([
    "Executive view", "Failure anatomy", "Entry-time segments", "Post-entry trajectory", "Candidate filters", "Data gaps", "Downloads"
])

with page[0]:
    headline = segment_table(usable, ["scan_type"])
    st.subheader("What happened after each trigger")
    display_cols = [
        "scan_type", "usable_n", "trading_days", "target_available_pct", "clean_target_proxy_pct",
        "positive_net_to_close_pct", "median_net_return_to_close_pct", "median_max_gain_pct",
        "median_max_drawdown_pct", "stop_touched_pct", "spike_reversal_pct",
    ]
    st.dataframe(headline[display_cols].round(2), use_container_width=True, hide_index=True)

    left, right = st.columns(2)
    with left:
        fig = px.bar(
            headline,
            x="scan_type",
            y=["target_available_pct", "clean_target_proxy_pct", "positive_net_to_close_pct"],
            barmode="group",
            labels={"value": "% of alerts", "variable": "Measure", "scan_type": "Scan"},
            title="Opportunity versus execution risk",
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        fig = px.bar(
            headline,
            x="scan_type",
            y=["median_max_gain_pct", "median_max_drawdown_pct", "median_net_return_to_close_pct"],
            barmode="group",
            labels={"value": "Return (%)", "variable": "Measure", "scan_type": "Scan"},
            title="Median path and close outcome",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.info(
        "A target being available is not the same as a trade being executable. If target and stop were both touched, "
        "the current export cannot determine which occurred first."
    )

with page[1]:
    failures = failure_class_table(df)
    st.subheader("Primary outcome classes")
    fig = px.bar(
        failures,
        x="failure_class", y="pct", color="scan_type", barmode="group",
        labels={"pct": "% of usable alerts", "failure_class": "Outcome class", "scan_type": "Scan"},
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(failures.round(2), use_container_width=True, hide_index=True)

    st.subheader("Individual losing alerts")
    losing_classes = ["spike_then_reversal", "target_available_not_sustained", "insufficient_continuation", "no_economic_continuation"]
    chosen = st.multiselect("Failure classes", losing_classes, default=losing_classes)
    detail_cols = [
        "trade_date", "scan_type", "symbol", "rank", "price", "signal_value", "failure_class",
        "max_gain_pct", "max_drawdown_pct", "return_5m_pct", "return_15m_pct", "return_30m_pct",
        "return_60m_pct", "return_to_close_pct", "net_return_to_close_pct", "stop_touched",
    ]
    detail = usable[usable["failure_class"].isin(chosen)][detail_cols].sort_values(
        ["scan_type", "net_return_to_close_pct"]
    )
    st.dataframe(detail.round(3), use_container_width=True, hide_index=True, height=460)

with page[2]:
    st.subheader("Features known at the trigger")
    dimension = st.selectbox("Segment by", ["price_band", "rank_band", "instrument_proxy"], format_func=lambda x: x.replace("_", " ").title())
    seg = segment_table(usable, ["scan_type", dimension])
    seg = seg[seg["usable_n"] >= config.minimum_group_size]
    st.dataframe(seg.round(2), use_container_width=True, hide_index=True)
    if not seg.empty:
        fig = px.scatter(
            seg,
            x="median_net_return_to_close_pct", y="target_available_pct",
            size="usable_n", color="scan_type", hover_name=dimension,
            labels={
                "median_net_return_to_close_pct": "Median net return to close (%)",
                "target_available_pct": "Gross target available (%)",
                "usable_n": "Alerts",
            },
            title="Segments: sustained return versus target opportunity",
        )
        st.plotly_chart(fig, use_container_width=True)
    st.caption("Instrument classification is a symbol-suffix heuristic because the CSV does not contain Alpaca asset type.")

with page[3]:
    st.subheader("Post-entry trajectory diagnostics")
    horizon = st.select_slider("Early observation horizon", options=[5, 15, 30, 60], value=5)
    trajectory = trajectory_table(df, horizon)
    trajectory = trajectory[trajectory["usable_n"] >= config.minimum_group_size]
    st.dataframe(trajectory.round(2), use_container_width=True, hide_index=True)
    if not trajectory.empty:
        bucket = f"trajectory_{horizon}m"
        fig = px.bar(
            trajectory,
            x=bucket, y="positive_net_to_close_pct", color="scan_type", barmode="group",
            labels={"positive_net_to_close_pct": "Positive net at close (%)", bucket: f"Return after {horizon} minutes"},
        )
        st.plotly_chart(fig, use_container_width=True)
    st.warning(
        "These returns occur after the trigger. Use them only to investigate trade management or exits, not as entry-time predictors."
    )

with page[4]:
    st.subheader("Discovery-stage negative filters")
    rules = candidate_rule_table(df, config)
    if rules.empty:
        st.info("No candidate rules could be calculated.")
    else:
        labels = st.multiselect(
            "Rule quality",
            sorted(rules["quality_label"].unique()),
            default=[x for x in ["promising_exclusion_candidate", "risk_reduction_candidate"] if x in rules["quality_label"].unique()],
        )
        shown = rules[rules["quality_label"].isin(labels)] if labels else rules
        display = shown[[
            "scan_type", "rule", "quality_label", "usable_n", "trading_days", "retained_pct",
            "target_available_pct", "clean_target_proxy_pct", "positive_net_to_close_pct",
            "median_net_return_to_close_pct", "stop_touched_pct", "positive_net_close_lift_pp",
            "median_net_close_lift_pp", "stop_reduction_pp", "rule_score",
        ]]
        st.dataframe(display.round(2), use_container_width=True, hide_index=True, height=520)
        st.error(
            "Do not install these filters in the live scanner yet. The export spans too few dates and may be capped. "
            "Freeze promising rules and test them on later untouched sessions first."
        )

with page[5]:
    st.subheader("What this CSV cannot yet explain")
    st.markdown(
        """
The current export can reveal **where losses concentrate**, but not fully explain why. Add a frozen trigger-time feature snapshot containing:

- executable bid, ask, spread and displayed depth;
- VWAP distance, intraday-high distance and recent return acceleration;
- relative volume, volume acceleration, trade count and quote imbalance;
- realised volatility, upper-wick and pullback measures;
- asset type, fractionability, market capitalisation and float;
- halt status/history, sector, broad-market return and news timestamp;
- a complete one-minute post-trigger path with target/stop timestamps.

The next test should compare winners and losers **within the same date, scan, price band and liquidity band**, then validate any exclusions on later dates.
"""
    )

with page[6]:
    st.subheader("Download reproducible outputs")
    report = build_report(df, config)
    classified = df.to_csv(index=False).encode("utf-8")
    rules = candidate_rule_table(df, config).to_csv(index=False).encode("utf-8")
    failures = failure_class_table(df).to_csv(index=False).encode("utf-8")

    st.download_button("Download report (Markdown)", report.encode("utf-8"), "failure_analysis_report.md", "text/markdown")
    st.download_button("Download classified alerts", classified, "classified_alerts.csv", "text/csv")
    st.download_button("Download candidate rules", rules, "candidate_exclusion_rules.csv", "text/csv")
    st.download_button("Download failure classes", failures, "failure_classes.csv", "text/csv")

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("failure_analysis_report.md", report)
        z.writestr("classified_alerts.csv", classified)
        z.writestr("candidate_exclusion_rules.csv", rules)
        z.writestr("failure_classes.csv", failures)
    st.download_button("Download all outputs", buffer.getvalue(), "failure_analysis_outputs.zip", "application/zip")
