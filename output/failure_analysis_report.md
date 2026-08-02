# Alpaca loser-first failure analysis

## Objective

Understand why alerts failed to provide a realistic **3.0% net return**. The analysis assumes **0.5% round-trip execution costs**, so the observable gross target is **3.5%**.

## Data health

- Rows: 904
- Completed and usable: 869
- Non-completed: 35
- Trading dates represented: 3
- Warning: The source export contains exactly 1,000 rows, which may indicate an export limit.
- Warning: The likely truncated tail segment was excluded from analysis: 2026-07-29 preopen (96 exported rows).
- Warning: 35 rows are not completed and are excluded from outcome calculations.
- Warning: The export contains maximum gain and maximum drawdown, but not their time order. A row that touched both target and stop cannot be labelled target-before-stop without minute-level paths.
- Warning: Bid/ask spread, depth, VWAP, relative volume, float, market cap and news fields are absent. This version identifies associations, not complete causal explanations.

## Headline performance

| scan_type   |   n |   usable_n |   trading_days |   target_available_pct |   clean_target_proxy_pct |   target_sustained_to_close_pct |   positive_net_to_close_pct |   stop_touched_pct |   spike_reversal_pct |   median_net_return_to_close_pct |   mean_net_return_to_close_pct |   median_max_gain_pct |   median_max_drawdown_pct |
|:------------|----:|-----------:|---------------:|-----------------------:|-------------------------:|--------------------------------:|----------------------------:|-------------------:|---------------------:|---------------------------------:|-------------------------------:|----------------------:|--------------------------:|
| midday      | 388 |        388 |              3 |                  44.59 |                    23.97 |                           26.29 |                       59.54 |              50    |                 8.25 |                             0.88 |                           0.46 |                  3.18 |                     -2.01 |
| preopen     | 481 |        481 |              2 |                  73.8  |                    22.25 |                           36.8  |                       45.32 |              77.34 |                29.11 |                            -1.25 |                           0.9  |                  7.49 |                     -6.67 |

## Failure classes

| scan_type   | failure_class                  |   rows |   total |   pct |
|:------------|:-------------------------------|-------:|--------:|------:|
| midday      | insufficient_continuation      |    173 |     388 | 44.59 |
| midday      | target_sustained_to_close      |    102 |     388 | 26.29 |
| midday      | no_economic_continuation       |     42 |     388 | 10.82 |
| midday      | target_available_not_sustained |     39 |     388 | 10.05 |
| midday      | spike_then_reversal            |     32 |     388 |  8.25 |
| preopen     | target_sustained_to_close      |    177 |     481 | 36.8  |
| preopen     | spike_then_reversal            |    140 |     481 | 29.11 |
| preopen     | insufficient_continuation      |     89 |     481 | 18.5  |
| preopen     | target_available_not_sustained |     38 |     481 |  7.9  |
| preopen     | no_economic_continuation       |     37 |     481 |  7.69 |

## Price-band evidence

| scan_type   | price_band   |   n |   usable_n |   trading_days |   target_available_pct |   clean_target_proxy_pct |   target_sustained_to_close_pct |   positive_net_to_close_pct |   stop_touched_pct |   spike_reversal_pct |   median_net_return_to_close_pct |   mean_net_return_to_close_pct |   median_max_gain_pct |   median_max_drawdown_pct |
|:------------|:-------------|----:|-----------:|---------------:|-----------------------:|-------------------------:|--------------------------------:|----------------------------:|-------------------:|---------------------:|---------------------------------:|-------------------------------:|----------------------:|--------------------------:|
| midday      | < $1         |  61 |         61 |              3 |                  52.46 |                     4.92 |                           21.31 |                       22.95 |              91.8  |                27.87 |                            -5.02 |                          -3.91 |                  4.75 |                    -11.97 |
| midday      | $1–2         |  19 |         19 |              3 |                  63.16 |                    15.79 |                           15.79 |                       36.84 |              78.95 |                31.58 |                            -1.84 |                          -3.75 |                  3.85 |                     -5.91 |
| midday      | $2–5         |  44 |         44 |              3 |                  59.09 |                    34.09 |                           34.09 |                       59.09 |              59.09 |                 9.09 |                             1.72 |                           0.22 |                  5.11 |                     -2.59 |
| midday      | $5–20        | 139 |        139 |              3 |                  51.8  |                    35.97 |                           37.41 |                       72.66 |              41.01 |                 2.16 |                             1.79 |                           2.1  |                  3.87 |                     -1.7  |
| midday      | $20–50       |  71 |         71 |              3 |                  33.8  |                    23.94 |                           21.13 |                       70.42 |              33.8  |                 2.82 |                             1.2  |                           2.31 |                  2.99 |                     -0.85 |
| midday      | $50+         |  54 |         54 |              3 |                  12.96 |                     9.26 |                            7.41 |                       61.11 |              29.63 |                 0    |                             0.69 |                           0.43 |                  2.09 |                     -1.12 |
| preopen     | < $1         | 149 |        149 |              2 |                  67.79 |                    14.09 |                           29.53 |                       38.93 |              85.23 |                28.86 |                            -1.63 |                           1.19 |                  6.4  |                     -6.89 |
| preopen     | $1–2         |  53 |         53 |              2 |                  75.47 |                    20.75 |                           33.96 |                       49.06 |              79.25 |                28.3  |                            -0.57 |                           0.95 |                  8.26 |                     -6.2  |
| preopen     | $2–5         |  57 |         57 |              2 |                  75.44 |                    17.54 |                           33.33 |                       47.37 |              82.46 |                29.82 |                            -0.87 |                           0.43 |                 10.68 |                     -8.37 |
| preopen     | $5–20        | 127 |        127 |              2 |                  81.89 |                    32.28 |                           47.24 |                       51.18 |              67.72 |                29.92 |                             1.17 |                           2.96 |                 10.19 |                     -6.63 |
| preopen     | $20–50       |  51 |         51 |              2 |                  78.43 |                    25.49 |                           41.18 |                       47.06 |              74.51 |                33.33 |                            -1.03 |                          -2.41 |                  8.09 |                     -7.67 |
| preopen     | $50+         |  44 |         44 |              2 |                  61.36 |                    25    |                           34.09 |                       40.91 |              72.73 |                22.73 |                            -3.02 |                          -1.64 |                  4.65 |                     -4.85 |

## Rank-band evidence

| scan_type   | rank_band   |   n |   usable_n |   trading_days |   target_available_pct |   clean_target_proxy_pct |   target_sustained_to_close_pct |   positive_net_to_close_pct |   stop_touched_pct |   spike_reversal_pct |   median_net_return_to_close_pct |   mean_net_return_to_close_pct |   median_max_gain_pct |   median_max_drawdown_pct |
|:------------|:------------|----:|-----------:|---------------:|-----------------------:|-------------------------:|--------------------------------:|----------------------------:|-------------------:|---------------------:|---------------------------------:|-------------------------------:|----------------------:|--------------------------:|
| midday      | 1–5         |  14 |         14 |              3 |                  92.86 |                     7.14 |                           42.86 |                       50    |              92.86 |                35.71 |                             0.88 |                           9.89 |                 12.7  |                    -13.04 |
| midday      | 6–10        |  13 |         13 |              3 |                  76.92 |                    38.46 |                           61.54 |                       61.54 |              61.54 |                 7.69 |                             4.9  |                           4.18 |                 10.62 |                     -7.06 |
| midday      | 11–20       |  29 |         29 |              3 |                  51.72 |                    10.34 |                           17.24 |                       44.83 |              79.31 |                20.69 |                            -0.66 |                          -1.39 |                  3.97 |                     -4.27 |
| midday      | 21–50       |  84 |         84 |              3 |                  47.62 |                    17.86 |                           27.38 |                       47.62 |              69.05 |                11.9  |                            -0.34 |                          -1.44 |                  3.41 |                     -4.06 |
| midday      | 51–100      |  57 |         57 |              3 |                  45.61 |                    31.58 |                           22.81 |                       59.65 |              43.86 |                 3.51 |                             0.69 |                           0.32 |                  3.34 |                     -1.66 |
| midday      | 101+        | 191 |        191 |              1 |                  36.13 |                    26.7  |                           24.61 |                       67.54 |              35.08 |                 4.19 |                             1.11 |                           0.68 |                  2.94 |                     -1.24 |
| preopen     | 1–5         |  10 |         10 |              2 |                 100    |                    10    |                           30    |                       40    |              90    |                60    |                           -13.17 |                          37.32 |                 20.84 |                    -26.32 |
| preopen     | 6–10        |  10 |         10 |              2 |                  80    |                     0    |                           10    |                       10    |             100    |                70    |                           -12.85 |                         -10.63 |                  8.83 |                    -20.98 |
| preopen     | 11–20       |  20 |         20 |              2 |                  75    |                    30    |                           45    |                       55    |              70    |                20    |                             1.47 |                          -0.87 |                 12.54 |                    -14.3  |
| preopen     | 21–50       |  60 |         60 |              2 |                  76.67 |                    18.33 |                           28.33 |                       40    |              80    |                36.67 |                            -2.14 |                          -2.34 |                  7.8  |                     -7.54 |
| preopen     | 51–100      | 100 |        100 |              2 |                  74    |                    26    |                           33    |                       40    |              74    |                33    |                            -1.82 |                          -0.4  |                  7.07 |                     -6.55 |
| preopen     | 101+        | 281 |        281 |              2 |                  71.89 |                    22.42 |                           40.57 |                       49.11 |              77.22 |                24.2  |                            -0.25 |                           1.3  |                  7.29 |                     -6.12 |

## Candidate exclusion rules

These are discovery-stage associations only. They must be frozen and tested on later untouched dates before live use.

| scan_type   | rule                        | quality_label                 |   usable_n |   trading_days |   retained_pct |   positive_net_to_close_pct |   target_available_pct |   median_net_return_to_close_pct |   stop_touched_pct |   positive_net_close_lift_pp |   median_net_close_lift_pp |   stop_reduction_pp |
|:------------|:----------------------------|:------------------------------|-----------:|---------------:|---------------:|----------------------------:|-----------------------:|---------------------------------:|-------------------:|-----------------------------:|---------------------------:|--------------------:|
| midday      | Keep price ≥ $5             | risk_reduction_candidate      |        264 |              3 |          68.04 |                       69.7  |                  39.02 |                             1.3  |              36.74 |                        10.16 |                       0.42 |               13.26 |
| midday      | Keep price ≥ $2             | risk_reduction_candidate      |        308 |              3 |          79.38 |                       68.18 |                  41.88 |                             1.31 |              39.94 |                         8.65 |                       0.43 |               10.06 |
| midday      | Keep price ≥ $3             | risk_reduction_candidate      |        293 |              3 |          75.52 |                       67.92 |                  40.27 |                             1.2  |              39.25 |                         8.38 |                       0.32 |               10.75 |
| midday      | Keep rank > 50              | risk_reduction_candidate      |        248 |              3 |          63.92 |                       65.73 |                  38.31 |                             0.99 |              37.1  |                         6.19 |                       0.11 |               12.9  |
| preopen     | Keep pre-open score < 0.506 | promising_exclusion_candidate |        120 |              2 |          24.95 |                       54.17 |                  67.5  |                             1.97 |              70.83 |                         8.84 |                       3.22 |                6.51 |

## Interpretation boundary

- `target_available` means the post-signal high was at least the gross target above the recorded signal price.
- It does not prove the target occurred before a stop-loss because the CSV does not contain the minute-by-minute path.
- Early 5/15/30/60-minute returns are post-trigger outcomes. They may support trade-management rules, but must not be misrepresented as entry-time predictors.
- Trigger-time spread, quote depth, VWAP, relative volume, float, market capitalisation and news data are required for a complete explanation.

## Next evidence to capture

Capture a frozen feature snapshot at each trigger and the full one-minute post-trigger path. Then test whether candidate negative filters remain effective on at least 20–30 later sessions.