# Phase 2 evidence required

The current export is adequate for identifying loss concentration, but not for causal or executable conclusions.

At each frozen trigger, capture:

- bid, ask, spread bps, bid size, ask size and executable £100 slippage estimate;
- VWAP and distance from VWAP;
- distance from intraday high and low;
- 1/5/15/30-minute returns and acceleration known at the trigger;
- relative volume, volume acceleration, trade count and trade-count acceleration;
- realised volatility, range, upper wick and pullback depth;
- quote imbalance and trade-direction imbalance;
- asset type, exchange, price band, fractionability, market capitalisation and float;
- halt status/history, sector, market return and timestamp of latest relevant news;
- one-minute bars after the trigger, including target-hit and stop-hit timestamps.

Analysis must be date-separated: discovery, validation and sealed holdout. Rules selected on one period must not be repeatedly tuned against the holdout.
