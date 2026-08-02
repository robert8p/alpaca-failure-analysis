# Alpaca Failure Analysis Workbench v0.1.0

A standalone, loser-first research application for Alpaca live-signal-history exports.

It does **not** place trades and does **not** modify the live scanner. Its purpose is to identify repeatable failure conditions before a new profitability model is built.

## What it does

- Reframes success as a configurable net-return target after estimated costs.
- Classifies no-continuation, insufficient-continuation, spike/reversal and unsustained-target outcomes.
- Separates target opportunity from stop-loss ambiguity.
- Analyses trigger-time segments such as price, rank and signal strength.
- Analyses early post-entry trajectories separately from entry predictors.
- Generates discovery-stage candidate exclusion rules.
- Exports classified alerts, segment tables, candidate rules and a Markdown report.

## Important limitation

The current CSV contains maximum gain and maximum drawdown but not their chronological order. It cannot prove whether a target occurred before a stop. The workbench labels those rows as ambiguous rather than inventing an execution result.

## Run locally

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

Mac/Linux activation:

```bash
source .venv/bin/activate
```

## Command-line analysis

```bash
python scripts/run_analysis.py data/alpaca_live_signal_history.csv --output output
```

## Testing

```bash
pytest -q
```
