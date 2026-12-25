# When One Heatwave Hits Many Data Centres

One heatwave can hit several data centre hubs in the same week. This model measures how much larger the extreme losses are when that is taken into account, and what it means for the price of insurance.

It covers Frankfurt, London, Amsterdam, Paris and Dublin.

## Main result

If hubs are treated as independent, the 1-in-100-year loss is USD 101m. When they are linked, as in the data, it is USD 164m: **1.6 times as high** (90% range 1.2 to 1.7). The average loss is the same, about USD 15m a year.

| If hubs are treated as independent | Too low by | 90% range |
| --- | --- | --- |
| Premium for full cover | 17% | 7 to 19% |
| Capital for a 1-in-200-year loss | 39% | 17 to 44% |
| Price of the reinsurance layer | 72% | 27 to 91% |

**History supports the linked version.** From 1980 to 2026, three or more hubs were extremely hot in the same week 19 times. The linked version expects 21 and the independent version expects 1.

**The data and the method were checked.** London temperatures match the Heathrow station (correlation 0.99, same warming trend). A second method without the copula gives a ratio of 1.8. Leaving out 2025 and 2026 gives 1.5.

**Backup between hubs helps least when it is needed most.** When work can move to other hubs, the average loss falls by 17%, but the 1-in-200-year loss rises by 8%, because the other hubs are hot too.

**A warmer climate and waste heat raise the losses quickly.** If cooling is not upgraded, the 1-in-100-year loss with linked hubs is:

| Climate | No waste heat | +0.8°C waste heat | +2.2°C waste heat |
| --- | --- | --- | --- |
| 2026 | USD 164m | USD 289m | USD 685m |
| 2035 | USD 262m | USD 445m | USD 971m |
| 2050 | USD 545m | USD 845m | USD 1,593m |

Cooling built for 3°C more heat cuts the 2035 loss with +0.8°C from USD 445m to USD 47m.

**Cover for weather only.** The insurer pays the loss that the weather alone would cause. The owner keeps the extra loss from waste heat. With +0.8°C in 2026, the owner keeps 53% of the average loss. The premium is USD 24m, against USD 48m for cover that includes waste heat.

**Future rules.** In the 2035 climate with +0.8°C, reusing 20% of the waste heat cuts the 1-in-100-year loss by 10%. Cooling built for 1°C more cuts it by 49%.

The complete result tables are in [`report.md`](report.md). Charts and the PDF mentioned in the original analysis were not included with the uploaded project files.

## Why it matters for an insurer

- Usual business interruption cover pays only after physical damage. A heat shutdown often causes no damage, so it may not be covered. Cover based on a temperature trigger is one possible answer, and it needs a model like this one.
- If hubs are linked but priced as independent, the average loss looks right and the extreme loss is too low. Capital and reinsurance are then too cheap.
- The model shows the difference in premium, in capital for a 1-in-200-year loss, and in the price of a reinsurance layer.

## How it works

1. **Hazard.** Weekly maximum temperature, June to August, from 1980. A warming trend is removed and today's level is added back. Extremes are fitted with peaks over threshold.
2. **Link between hubs.** Version A treats hubs as independent. Version B links them with a t-copula fitted to the data.
3. **Vulnerability.** A hub starts to fail above its design temperature, which is the 1-in-50-year level of 1980 to 2010.
4. **Loss.** Failed MW times cost per MW, over 100,000 simulated years.
5. **Overload (stage 2).** Work moves from failed hubs to others. Cool hubs absorb it. Hot hubs have no spare capacity, so losses grow.
6. **Insurance.** Premium = average loss + cost of capital x (1-in-200 loss - average loss). The reinsurance layer is priced at a market multiple of its expected loss.

7. **Future climate and waste heat.** The warming trend of 1980 to 2026 is assumed to continue to 2035 and 2050. Waste heat adds a fixed amount to the temperature at the site.
8. **Weather-only cover.** The same simulated weather is run with and without waste heat. The difference is the part that the owner keeps.

## Run it

Needs Python 3.10 or later with `numpy`, `scipy`, `pandas` and `matplotlib`.

```
python catmodel.py --selftest
python catmodel.py --data temperature.csv
```

**The uploaded files do not include all runtime inputs.** Before running the model, provide:

- `exposure.csv`: hub names, coordinates and capacities. The expected columns are `hub`, `latitude`, `longitude` and `capacity_mw`.
- `queries.sql`: SQL queries named `average_annual_loss`, `return_period_loss` and `years_with_loss`, used to build the report tables.
- `temperature.csv`: daily maximum temperatures for the five exposure coordinates. The model expects the multi-location CSV format downloaded from the Open-Meteo Archive (ERA5), for 1 January 1980 through 31 August 2026.

These inputs were not part of the supplied files, so the results in `report.md` are provided as the project's reported analysis and have not been independently regenerated from this repository. `--selftest` also needs `exposure.csv` and `queries.sql` because it exercises the full pipeline. Once the inputs are present, the report, charts and SQLite results table are written to `output/`.

## Files

| File | Content |
| --- | --- |
| `catmodel.py` | The whole model, the report and the self-test |
| `report.md` | Reported model results and sensitivity analysis |
| `exposure.csv` | Required input, not included: hubs, coordinates and capacity |
| `queries.sql` | Required input, not included: loss summaries from the results table |
| `temperature.csv` | Required downloaded input, not included: daily maximum temperatures |
| `README.md` | Project overview and reproduction notes |

## Inputs

| Input | Value | Source |
| --- | --- | --- |
| Temperature | ERA5 daily maximum | Open-Meteo |
| Capacity | London 1,380 MW, Amsterdam 927 MW | Cushman & Wakefield, 2026 |
| Capacity, other hubs | 964 MW each | Assumed: equal split of the remaining capacity |
| Cost per failed MW | USD 0.44m | Prometheus paper, lower bound for the London outage in 2022 |
| Failed share of capacity | 1% at design temperature, 10% at 3°C above | Assumed |
| Work that can move, spare capacity, overload | 30%, 5%, 50% | Assumed |
| Waste heat at the site | +0.8°C and +2.2°C | Sailor et al., 2026: mean and maximum air temperature effect near data centres in Phoenix |
| Cost of capital | 4.75% | Solvency II review, applies from 30 January 2027 |
| Reinsurance price | 2.27 x expected loss | Artemis, average catastrophe bond multiple, Q3 2026 |

## Limits

- The loss amounts could be too high or too low. The failure curve may be too severe, because most data centres probably came through the 2022 heatwave without a major incident. The cost per MW is a lower bound, because it leaves out penalties and the value of the customers' work.
- In the test on summers after 2010, London had 24 very hot weeks and the model expected 4 to 23. The hottest days are also warming faster than the average, which the model does not include, so it may understate today's extremes.
- The fitted t-copula is almost a normal copula (50 degrees of freedom). Using a normal copula gives the same result.
- The loss amounts are very uncertain. With only 47 summers, the 90% range for the 1-in-100-year loss with linked hubs is USD 86m to 529m. The ratio between linked and independent is much more stable.
- The waste heat values come from one study in a hot desert city. The model adds them to every site in a hub, which is a cautious assumption, because the study measured the effect only close to the data centres.
- The trend may not stay the same until 2050, and new data centres will change the capacity. Above about 3°C over design temperature, losses depend fully on the assumed failure curve.
- Weather-only cover needs a temperature measured away from the site, because a sensor near the building would also record the waste heat.
- No public loss data was found, so the loss amounts are only an order of magnitude. The comparison between A and B is the main result.
- The premium assumes that the full outage cost is insured.
- The market multiple comes from catastrophe bonds on other risks, mainly US hurricanes, wildfires and earthquakes.
- ERA5 averages temperature over about 25 km and can miss the hottest places in a city.
- Humidity, water shortage and power grid failure are left out.
