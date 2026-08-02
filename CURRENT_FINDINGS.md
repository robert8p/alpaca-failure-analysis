# Current findings from `alpaca_live_signal_history.csv`

## Scope

- Source export: 1,000 rows.
- The likely truncated 29 July pre-open tail was excluded.
- Usable observations: 869.
- Midday: 388 observations across three dates.
- Pre-open: 481 observations across two complete dates.
- Assumption: 3.0% required net profit plus 0.5% round-trip cost, so the observable gross target is 3.5%.

These findings are discovery-stage only. The dates are too few for production filters.

## What made the lower-ranked midday stocks unprofitable?

The lower-ranked stocks were often not directionally wrong. Their main problem was **insufficient continuation**.

- Ranks 51–100: 59.7% finished more than estimated costs above entry, but median maximum gain was 3.34%, just below the 3.5% gross target.
- Ranks 101+: 67.5% finished net positive, but median maximum gain was only 2.94%. This band appears on only one date, so it is particularly uncertain.

This suggests the lower ranks frequently drifted upward but did not move far enough to produce the required net 3% return.

Ranks 21–50 had a different problem:

- Median net return to close: -0.34%.
- Stop reference touched at some point: 69.1%.
- Only 47.6% finished net positive.

This band combined weak continuation with materially higher adverse movement.

## Price was a stronger initial separator than rank

Midday alerts below $1 were the clearest failure group:

- Median net return to close: -5.02%.
- Stop reference touched: 91.8%.
- Spike then negative close: 27.9%.
- Only 22.9% finished net positive.

Midday alerts from $5 to $20 were much more stable:

- Median net return to close: +1.79%.
- 72.7% finished net positive.
- Stop reference touched: 41.0%.
- Spike then negative close: 2.2%.

Keeping price at or above $2 retained 79.4% of midday alerts while:

- increasing the net-positive close rate from 59.5% to 68.2%;
- reducing stop-touch incidence from 50.0% to 39.9%;
- improving median net return from +0.88% to +1.31%.

This is a credible candidate risk filter, but it has not been validated outside these three dates.

## Why the top pre-open stocks were also unprofitable

The strongest pre-open ranks were not failing because they lacked upside. They failed because they were **overextended and reversed violently**.

Ranks 1–5:

- 100% had at least 3.5% later upside available.
- Median maximum gain: +20.84%.
- Median net return to close: -13.17%.
- Median drawdown: -26.32%.
- 60% spiked and then closed negative.

Ranks 6–10 were similarly poor:

- Median net return to close: -12.85%.
- Stop reference touched: 100%.
- 70% spiked and then closed negative.

This points to an entry/exit and overextension problem, not a stock-discovery problem.

A provisional result suggests lower pre-open scores below about 0.506 were more sustainable than stronger scores, but this is based on only two complete sessions and should not become a live rule yet.

## The two dominant failure mechanisms

1. **Midday lower ranks:** the direction was often positive, but the move was too small to clear 3.5% gross.
2. **Pre-open strongest ranks:** substantial upside existed, but severe adverse movement and reversals made entry at the recorded alert price unsafe.

## What must be captured next

The existing CSV cannot test target-before-stop or explain spread/slippage. The next scanner export should include a frozen trigger-time snapshot and the full one-minute path:

- bid, ask, spread and depth;
- VWAP distance and distance from intraday high;
- recent return and volume acceleration;
- relative volume, trade frequency and quote imbalance;
- asset type, float, market capitalisation and halt/news context;
- exact target-hit and stop-hit timestamps.

The workbench package includes an optional Supabase capture schema for these fields.
