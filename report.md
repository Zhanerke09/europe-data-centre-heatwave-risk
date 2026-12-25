# Results

Data: 1980 to 2026, 47 summers. 100,000 simulated years. Losses in USD million.

**1-in-100-year loss: 101.4 (A, independent) and 163.5 (B, linked). Gap: 1.61 times (90% range 1.21 to 1.68).**

*The original loss chart was not included with the uploaded files.*

## Losses
| stage | version | aal_musd | rp10_musd | rp50_musd | rp100_musd | rp200_musd | pct_years_with_loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A | 14.77 | 36.66 | 77.62 | 101.38 | 130.82 | 67.62 |
| 1 | B | 14.89 | 41.13 | 115.98 | 163.52 | 214.44 | 49.28 |
| 2 | A | 10.35 | 25.66 | 54.33 | 70.96 | 91.58 | 67.62 |
| 2 | B | 12.32 | 29.40 | 110.39 | 166.75 | 232.29 | 49.28 |

Stage 2 gap: 2.35 times (90% range 1.64 to 2.47).

## Insurance (stage 1)
| version | average_loss | capital_1in200 | full_cover_premium | layer_expected_loss | layer_price | layer_rate_on_line_pct |
| --- | --- | --- | --- | --- | --- | --- |
| A | 14.769 | 130.825 | 20.282 | 0.288 | 0.654 | 0.664 |
| B | 14.886 | 214.436 | 24.365 | 1.045 | 2.371 | 2.408 |

The layer pays losses between 116.0 and 214.4. Priced as independent, it is 72% too cheap.

How far too low each figure is if hubs are treated as independent:

| measure | priced_with_A | priced_with_B | too_low_pct | range_90_pct |
| --- | --- | --- | --- | --- |
| Premium for full cover | 20.3 | 24.4 | 16.8 | 7 to 19 |
| Capital, 1-in-200 loss | 130.8 | 214.4 | 39.0 | 17 to 44 |
| Reinsurance layer | 0.7 | 2.4 | 72.4 | 27 to 91 |

## Insurance (stage 2)
| version | average_loss | capital_1in200 | full_cover_premium | layer_expected_loss | layer_price | layer_rate_on_line_pct |
| --- | --- | --- | --- | --- | --- | --- |
| A | 10.347 | 91.577 | 14.205 | 0.101 | 0.230 | 0.189 |
| B | 12.323 | 232.286 | 22.771 | 1.275 | 2.895 | 2.375 |

The layer pays losses between 110.4 and 232.3.

## Future climate and waste heat (stage 1)
| year | waste_heat_c | cooling_upgrade_c | average_loss | A_rp100 | B_rp100 | B_range_90 | gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026 | 0.0 | 0.0 | 14.9 | 101.4 | 163.5 | 86 to 529 | 1.6 |
| 2026 | 0.8 | 0.0 | 31.9 | 176.1 | 288.9 | 162 to 767 | 1.6 |
| 2026 | 2.2 | 0.0 | 103.2 | 400.8 | 685.1 | 415 to 1,359 | 1.7 |
| 2035 | 0.0 | 0.0 | 28.3 | 160.7 | 262.0 | 131 to 783 | 1.6 |
| 2035 | 0.8 | 0.0 | 57.0 | 265.0 | 444.9 | 239 to 1,119 | 1.7 |
| 2035 | 2.2 | 0.0 | 167.6 | 564.4 | 970.9 | 587 to 1,999 | 1.7 |
| 2050 | 0.0 | 0.0 | 75.9 | 324.8 | 545.5 | 252 to 1,479 | 1.7 |
| 2050 | 0.8 | 0.0 | 139.5 | 494.3 | 844.7 | 414 to 2,008 | 1.7 |
| 2050 | 2.2 | 0.0 | 360.7 | 975.2 | 1,592.8 | 883 to 3,339 | 1.6 |
| 2035 | 0.8 | 3.0 | 2.7 | 31.2 | 47.3 | 17 to 247 | 1.5 |
| 2050 | 0.8 | 3.0 | 10.4 | 77.5 | 121.6 | 47 to 588 | 1.6 |

*The original future-scenario chart was not included with the uploaded files.*

## Cover for weather only
The insurer pays the loss that the weather alone would cause. The owner keeps the extra loss from waste heat.

| year | waste_heat_c | average_total | average_insured | average_retained | retained_pct | weather_1in200 | premium_weather_only | all_heat_1in200 | premium_all_heat | retained_rp100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026 | 0.8 | 31.9 | 14.9 | 17.0 | 53.3 | 214.4 | 24.4 | 366.0 | 47.7 | 126.3 |
| 2026 | 2.2 | 103.2 | 14.9 | 88.3 | 85.6 | 214.4 | 24.4 | 824.1 | 137.4 | 524.7 |
| 2035 | 0.8 | 57.0 | 28.3 | 28.7 | 50.4 | 333.8 | 42.8 | 549.4 | 80.4 | 182.9 |
| 2035 | 2.2 | 167.6 | 28.3 | 139.3 | 83.1 | 333.8 | 42.8 | 1,133.4 | 213.5 | 705.3 |
| 2050 | 0.8 | 139.5 | 75.9 | 63.6 | 45.6 | 664.5 | 103.8 | 997.4 | 180.2 | 300.4 |
| 2050 | 2.2 | 360.7 | 75.9 | 284.8 | 79.0 | 664.5 | 103.8 | 1,778.3 | 428.0 | 1,085.6 |

## Future rules (2035 climate, +0.8 degC waste heat)
| rule | average_loss | rp100 | rp200 | premium | rp100_change_pct |
| --- | --- | --- | --- | --- | --- |
| No new rules | 57.0 | 444.9 | 549.4 | 80.4 | 0.0 |
| 20% of waste heat reused | 49.7 | 401.5 | 499.2 | 71.1 | -9.7 |
| 50% of waste heat reused | 40.4 | 343.8 | 430.5 | 58.9 | -22.7 |
| Cooling built for 1 degC more | 23.5 | 228.1 | 293.3 | 36.3 | -48.7 |
| Cooling built for 2 degC more | 8.7 | 107.4 | 144.9 | 15.1 | -75.9 |
| 20% reused and cooling 1 degC more | 20.2 | 203.1 | 263.1 | 31.7 | -54.3 |

## Hubs
| hub | capacity_mw | warming_c_per_decade | design_temp_c | now_1in50_c | gpd_shape |
| --- | --- | --- | --- | --- | --- |
| Frankfurt | 964.00 | 0.89 | 38.77 | 41.05 | -0.46 |
| London | 1,380.00 | 0.64 | 34.22 | 36.65 | -0.19 |
| Amsterdam | 927.00 | 0.61 | 31.17 | 33.83 | -0.18 |
| Paris | 964.00 | 0.97 | 38.92 | 41.34 | -0.21 |
| Dublin | 964.00 | 0.24 | 29.13 | 30.07 | -0.21 |

Link (correlation) between hubs; t-copula degrees of freedom: 50

| hub | Frankfurt | London | Amsterdam | Paris | Dublin |
| --- | --- | --- | --- | --- | --- |
| Frankfurt | 1.00 | 0.62 | 0.83 | 0.83 | 0.34 |
| London | 0.62 | 1.00 | 0.77 | 0.79 | 0.77 |
| Amsterdam | 0.83 | 0.77 | 1.00 | 0.82 | 0.50 |
| Paris | 0.83 | 0.79 | 0.82 | 1.00 | 0.51 |
| Dublin | 0.34 | 0.77 | 0.50 | 0.51 | 1.00 |

## Checks
1. Weeks above the predicted 95% level, 16 test summers after 2010 (208 weeks):

| hub | expected | observed | range_90 | inside_range |
| --- | --- | --- | --- | --- |
| Frankfurt | 10.40 | 14 | 3 to 26 | yes |
| London | 10.40 | 24 | 4 to 23 | NO |
| Amsterdam | 10.40 | 12 | 3 to 28 | yes |
| Paris | 10.40 | 17 | 4 to 25 | yes |
| Dublin | 10.40 | 17 | 4 to 24 | yes |

2. Weeks with several hubs hot together, same test summers:

| hubs_hot | observed | version_A | version_B | range_A | range_B |
| --- | --- | --- | --- | --- | --- |
| 2 or more | 20 | 4.54 | 13.49 | 1 to 17 | 6 to 29 |
| 3 or more | 11 | 0.22 | 7.14 | 0 to 2 | 2 to 18 |
| 4 or more | 6 | 0.01 | 3.53 | 0 to 0 | 1 to 11 |

3. Average loss, A against B: 14.769 and 14.886
4. Past heatwaves:

| year | week_from | hubs_above_design | capacity_failed_pct | loss_usd_m |
| --- | --- | --- | --- | --- |
| 2003 | 10 Aug | 1 | 0.22 | 5.08 |
| 2018 | 27 Jul | 1 | 0.47 | 10.73 |
| 2019 | 20 Jul | 4 | 4.53 | 103.63 |
| 2022 | 13 Jul | 3 | 3.13 | 71.66 |
| 2025 | 29 Jun | 2 | 0.50 | 11.41 |
| 2026 | 22 Jun | 3 | 2.26 | 51.81 |

A year as costly as the 2019 week is a 1-in-104-year event in A and 1-in-40 in B.

5. Weeks with several hubs hot together, full record:

| hubs_hot | observed | version_A | range_A | version_B | range_B |
| --- | --- | --- | --- | --- | --- |
| 2 or more | 38 | 13.5 | 9 to 19 | 39.6 | 35 to 45 |
| 3 or more | 19 | 0.7 | 0 to 2 | 20.6 | 17 to 25 |
| 4 or more | 13 | 0.0 | 0 to 0 | 9.9 | 6 to 14 |
| 5 or more | 4 | 0.0 | 0 to 0 | 3.2 | 1 to 6 |

6. Second method and recent summers left out:

| check | A_rp100 | B_rp100 | ratio |
| --- | --- | --- | --- |
| Real weeks resampled, no copula | 85.56 | 156.69 | 1.83 |
| Without summer 2025 | 102.75 | 163.05 | 1.59 |
| Without summer 2026 | 104.24 | 160.85 | 1.54 |
| Without 2025 and 2026 | 109.66 | 164.93 | 1.50 |

7. 1-in-100 loss with half the simulated years: A 100.7, B 166.3

## Sensitivity
| case | A_rp100 | B_rp100 | gap_stage1 | gap_stage2 |
| --- | --- | --- | --- | --- |
| Base case | 100.74 | 160.30 | 1.59 | 2.30 |
| Extreme threshold 85% | 138.68 | 207.78 | 1.50 | 2.25 |
| Extreme threshold 95% | 104.46 | 163.93 | 1.57 | 2.24 |
| Normal copula | 100.74 | 161.80 | 1.61 | 2.33 |
| Low failure curve | 51.51 | 81.46 | 1.58 | 2.15 |
| High failure curve | 193.65 | 312.63 | 1.61 | 2.46 |
| Half cost per MW | 50.37 | 80.15 | 1.59 | 2.30 |
| Double cost per MW | 201.49 | 320.60 | 1.59 | 2.30 |
| Equal capacity in all hubs | 97.24 | 158.32 | 1.63 | 2.29 |
| Stage 2: little can move | 100.74 | 160.30 | 1.59 | 1.69 |
| Stage 2: more can move | 100.74 | 160.30 | 1.59 | 3.50 |
| Stage 2: less spare capacity | 100.74 | 160.30 | 1.59 | 2.40 |
| Stage 2: more spare capacity | 100.74 | 160.30 | 1.59 | 2.16 |
