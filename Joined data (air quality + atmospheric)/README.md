# Air quality + atmospheric data (2013–2020)

This folder joins the clean daily air-quality data (RSQA) with the daily atmospheric variables
(CHIRPS/CHIRTS and NASA POWER), and explores how the weather relates to the pollutants. It is the input
for the prediction model.

| Step | File | Output |
|---|---|---|
| 1. Join air quality and atmospheric data | `01_join_air_quality_atmospheric.py` | `air_quality_atmospheric_daily.csv`, `join_report.csv` |
| 2. Exploratory analysis | `02_exploratory_analysis.ipynb` | 8 figures in `figures/` + findings |

```
RSQA - Multi-Polluants (en continu)/rsqa_daily_clean.csv                 air quality, 2013–2025
Atmospheric data (CHIRPS-CHIRTS, NASA POWER)/dataset 2013 - 2020/*.csv   9 files, one per sector
                │
                ▼  01_join_air_quality_atmospheric.py
air_quality_atmospheric_daily.csv                                        24,286 sector-days, 2013–2020
                │
                ▼  02_exploratory_analysis.ipynb
figures/ + findings
```

---

## 1. How the join works

**Key: sector and day (`SECTOR_STATION` + `DATE`).** Each atmospheric file describes one of the nine
sectors of the current network, so it is joined to every air-quality row of that sector, whichever station
measured it:

| Atmospheric file | `SECTOR_STATION` | Sector | Air-quality stations joined (2013–2020) |
|---|---|---|---|
| `at_data_saint_jean.csv` | 3 | Saint-Jean-Baptiste | 3 |
| `at_data_anjou.csv` | 6 | Anjou | 7 (predecessor, 2013–2018) + 6 (2020) |
| `at_data_caserne.csv` | 17 | Caserne 17 | 29 (predecessor, 2013) + 17 (2014–2020) |
| `at_data_saint_dominique.csv` | 31 | Saint-Dominique | 61 (predecessor, 2013–2015) + 31 (2016–2020) |
| `at_data_autoroute13.csv` | 33 | Autoroute 13 | 66 (substitute) |
| `at_data_riviere.csv` | 55 | Rivière-des-Prairies | 55 |
| `at_data_saint_joseph.csv` | 80 | Saint-Joseph | 80 |
| `at_data_sainte_anne.csv` | 99 | Sainte-Anne-de-Bellevue | 99 |
| `at_data_sainte_york.csv` | 103 | York/Roberval | 103 (2016–2020) |

Why predecessors and the substitute are in the sectors: see
[`data_preparation.md`](../RSQA%20-%20Multi-Polluants%20(en%20continu)/data_preparation.md), section 4.

**Period: 2013–2020.** The CHIRPS/CHIRTS data for 2021–2025 will not be published until 2027, after this
research ends, so the air-quality rows from 2021 onwards are not part of the joined dataset.

**Checks done by the script** (it stops if one fails):

* Each atmospheric file has the 13 variables, valid `dd/mm/yy` dates, every day from 1 January 2013 to
  31 December 2020, no duplicated days, no missing values and `TMAX` ≥ `TMIN`.
* The air-quality data have one row per sector and day.
* Every air-quality row in 2013–2020 finds its atmospheric day (one-to-one join). No row is lost.

The atmospheric values are **not modified**.

**Result:** 24,286 sector-days, 9 sectors (12 stations), 2013-01-01 to 2020-12-31, 41 columns.
`join_report.csv` lists the rows per sector and station.

---

## 2. Data dictionary — `air_quality_atmospheric_daily.csv`

**Columns 1–28:** the same as `rsqa_daily_clean.csv` (station, sector, date, pollutants, classification
and flags). See the dictionary in
[`data_preparation.md`](../RSQA%20-%20Multi-Polluants%20(en%20continu)/data_preparation.md), section 9.

**Columns 29–41:** atmospheric variables of the sector on that day.

| # | Column | Description | Unit | Source |
|---|---|---|---|---|
| 29 | `TMAX` | Maximum temperature | °C | CHIRTS |
| 30 | `TMIN` | Minimum temperature | °C | CHIRTS |
| 31 | `PREC` | Daily precipitation | mm | CHIRPS |
| 32 | `ALLSKY_SFC_SW_DWN` | All-sky surface shortwave downward irradiance | MJ/m²/day | NASA POWER |
| 33 | `ALLSKY_SFC_UVA` | All-sky surface UVA irradiance | MJ/m²/day | NASA POWER |
| 34 | `ALLSKY_SFC_UVB` | All-sky surface UVB irradiance | MJ/m²/day | NASA POWER |
| 35 | `ALLSKY_SFC_UV_INDEX` | All-sky surface UV index | W m⁻² × 40 | NASA POWER |
| 36 | `RH2M` | Relative humidity at 2 m | % | NASA POWER |
| 37 | `PS` | Surface pressure | kPa | NASA POWER |
| 38 | `WS2M_RANGE` | Wind speed range at 2 m (daily max − min) | m/s | NASA POWER |
| 39 | `WD2M` | Wind direction at 2 m | degrees | NASA POWER |
| 40 | `WS10M_RANGE` | Wind speed range at 10 m (daily max − min) | m/s | NASA POWER |
| 41 | `WD10M` | Wind direction at 10 m | degrees | NASA POWER |

---

## 3. Exploratory analysis: main findings

Notebook: [`02_exploratory_analysis.ipynb`](02_exploratory_analysis.ipynb). Charts chosen with
*The Graphic Continuum* (Schwabish & Ribecca), as in the air-quality notebook.

| Family | Main finding |
|---|---|
| Relationship — correlation | O3 follows sun and heat; NO₂ follows cold and humidity; PM2.5 depends on the season. |
| Relationship — temperature | O3 climbs above 20 °C; NO₂ is highest below 0 °C; PM2.5 has a U shape; mild days are the cleanest. |
| Comparing categories — rain and wind | Heavy rain and strong wind reduce exceedances; light rain does not. |
| Part-to-whole | Two regimes: cold days dominated by NO₂ (and Mauvais), hot days dominated by O3. |
| Comparing categories — wind direction | Most exceedances with winds from S, SE and E; O3 exceedances with SW winds. |
| Comparing categories — Mauvais days | Mauvais days are cold, dark, humid and calm; NO₂ ones also have high pressure. |
| Time — persistence | Pollution episodes last one or two days; NO₂ has a weekly cycle. |

![Day type by maximum temperature](figures/05_part_to_whole_day_type_by_temperature.png)

*The share of Bon days has a U shape with temperature: cold days are dominated by NO₂, hot days by O3.*

---

## 4. Limitations

* **Spatial resolution.** Only `TMAX`, `TMIN` and `PREC` differ between sectors. All the stations fall in
  the same NASA POWER grid cell, so radiation, UV, humidity, pressure and wind are identical in every
  sector. Differences between sectors must come from the sector itself (location, traffic).
* **Not measured on site.** CHIRPS/CHIRTS and NASA POWER are gridded estimates, not station measurements.
* **Wind is a range** (daily maximum − minimum), not the mean wind speed.
* **Few summer smoke days.** The large wildfire-smoke episodes (2023, 2025) are outside 2013–2020, so the
  model will see very few summer Mauvais days.
* **Predecessors weigh more in this period.** In 2013–2020, 86% of the Anjou sector comes from station 7
  and 38% of the Saint-Dominique sector from station 61, which reads much more NO₂ than station 31.
  Results for these sectors should be checked with and without `DATA_SOURCE == "predecessor"`.
* **Day definition.** The RSQA day runs from 01:00 to 24:00 Eastern Standard Time. The atmospheric values
  are used as published for the same calendar date.

---

## ▶️ Reproduce

```bash
cd "Joined data (air quality + atmospheric)"
python 01_join_air_quality_atmospheric.py
```

Then open `02_exploratory_analysis.ipynb` and run all cells. Requires Python 3 with pandas, NumPy,
Matplotlib and Jupyter.
