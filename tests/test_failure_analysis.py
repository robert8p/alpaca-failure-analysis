import pandas as pd

from failure_analysis import (
    AnalysisConfig,
    candidate_rule_table,
    failure_class_table,
    prepare_history,
    segment_table,
)


def sample_rows():
    return pd.DataFrame([
        {
            "trade_date": "2026-01-02", "scan_type": "midday", "symbol": "AAA", "rank": 1,
            "signal_value": 15, "threshold_value": 13.8, "price": 10, "prior_close": 8,
            "status": "completed", "return_to_close_pct": 4.0, "max_gain_pct": 5.0,
            "max_drawdown_pct": -1.0, "return_5m_pct": 1.0,
        },
        {
            "trade_date": "2026-01-02", "scan_type": "midday", "symbol": "BBBW", "rank": 2,
            "signal_value": 25, "threshold_value": 13.8, "price": 0.5, "prior_close": 0.4,
            "status": "completed", "return_to_close_pct": -4.0, "max_gain_pct": 4.0,
            "max_drawdown_pct": -8.0, "return_5m_pct": -3.0,
        },
        {
            "trade_date": "2026-01-03", "scan_type": "midday", "symbol": "CCC", "rank": 20,
            "signal_value": 16, "threshold_value": 13.8, "price": 5, "prior_close": 4,
            "status": "completed", "return_to_close_pct": 0.2, "max_gain_pct": 2.0,
            "max_drawdown_pct": -1.5, "return_5m_pct": 0.0,
        },
    ])


def test_classification():
    df = prepare_history(sample_rows(), AnalysisConfig())
    assert df.loc[0, "failure_class"] == "target_sustained_to_close"
    assert df.loc[1, "failure_class"] == "spike_then_reversal"
    assert df.loc[2, "failure_class"] == "insufficient_continuation"
    assert bool(df.loc[1, "target_and_stop_both_seen"])


def test_segment_metrics():
    df = prepare_history(sample_rows(), AnalysisConfig())
    result = segment_table(df, ["scan_type"])
    assert int(result.iloc[0]["usable_n"]) == 3
    assert round(float(result.iloc[0]["target_available_pct"]), 2) == 66.67


def test_failure_table_and_rules():
    df = prepare_history(sample_rows(), AnalysisConfig(minimum_group_size=1))
    failures = failure_class_table(df)
    assert failures["rows"].sum() == 3
    rules = candidate_rule_table(df, AnalysisConfig(minimum_group_size=1))
    assert not rules.empty
    assert "quality_label" in rules.columns


def test_truncated_tail_detection():
    from failure_analysis import detect_likely_truncated_tail, exclude_likely_truncated_tail
    rows = []
    for i in range(50):
        rows.append({
            "trade_date": "2026-01-03", "scan_type": "midday", "symbol": f"A{i}", "rank": i + 1,
            "signal_value": 15, "threshold_value": 13.8, "price": 5, "prior_close": 4,
            "status": "completed", "return_to_close_pct": 1, "max_gain_pct": 2, "max_drawdown_pct": -1,
        })
    for i in range(50):
        rows.append({
            "trade_date": "2026-01-02", "scan_type": "preopen", "symbol": f"B{i}", "rank": i + 1,
            "signal_value": 1, "threshold_value": 0, "price": 5, "prior_close": 4,
            "status": "completed", "return_to_close_pct": 1, "max_gain_pct": 2, "max_drawdown_pct": -1,
        })
    raw = pd.DataFrame(rows)
    info = detect_likely_truncated_tail(raw)
    assert info and info["trade_date"] == "2026-01-02"
    filtered, excluded = exclude_likely_truncated_tail(raw)
    assert len(filtered) == 50
    assert excluded["scan_type"] == "preopen"
