# Air quality + atmospheric data (2013–2020)

This folder joins the clean daily air-quality data (RSQA) with the daily atmospheric variables
(CHIRPS/CHIRTS and NASA POWER), and explores how the weather relates to the pollutants. It is the input
for the prediction model.

| Step | File | Output |
|---|---|---|
| 1. Join air quality and atmospheric data | `01_join_air_quality_atmospheric.py` | `air_quality_atmospheric_daily.csv`, `join_report.csv` |
| 2. Exploratory analysis | `02_exploratory_analysis.ipynb` | 8 figures in `figures/` + findings |
| 3. Classification models | `03_classification_models.ipynb` | Model comparison, variable importance (figures 09–13) |
| 4. Future projection, test (2041–2060) | `04_future_projection.ipynb` | Temperature-only model under SSP2-4.5, SSP3-7.0 and SSP5-8.5 (figures 15–18), `future_day_type_projection.csv` |
| 5a. Synthetic data battery (2041–2060) | `05_build_future_battery.py` | `future_battery_2041_2060.csv.gz`, `control_battery_2013_2020.csv.gz` (not in the repository), `battery_year_map.csv` |
| 5b. Future projection, one 21-input model per sector | `05_future_projection_full_model.ipynb` | Day types by sector under the three scenarios, and a year-by-month calendar per scenario (figures 19–25), `future_day_type_projection_21_inputs.csv` |

```
RSQA - Multi-Polluants (en continu)/rsqa_daily_clean.csv                 air quality, 2013–2025
Atmospheric data (CHIRPS-CHIRTS, NASA POWER)/dataset 2013 - 2020/*.csv   9 files, one per sector
                │
                ▼  01_join_air_quality_atmospheric.py
air_quality_atmospheric_daily.csv                                        24,286 sector-days, 2013–2020
                │
                ▼  02_exploratory_analysis.ipynb
figures/ + findings
                │
                ▼  03_classification_models.ipynb
model comparison + which weather variables explain polluted days
                │
                ▼  04_future_projection.ipynb  (+ Climate scenarios/synthetic_series/*.csv)
day types in 2041–2060 under three climate scenarios (test, temperature only)
                │
                ▼  05_build_future_battery.py  →  05_future_projection_full_model.ipynb
day types in 2041–2060 by sector (one 21-input model per sector)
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

**Derived variables.** After the checks, the script adds 14 variables computed from the atmospheric
data and the date. They are computed on the complete daily series of each sector before the join, so a
previous-day value is always the real previous calendar day, even when the air-quality station changes
(for example, Anjou in 2019). Each one follows a decision reported in the literature:

| Variables | Why | Source |
|---|---|---|
| `SEASON`, `DAY_OF_WEEK`, `IS_WEEKEND` | Pollutants and their relationship with the weather change with the season, and traffic follows a weekly cycle. | Bose & Roy Chowdhury (2023); Shelton et al. (2022); Valencia et al. (2020); Galán-Madruga et al. (2025) |
| `WD2M_SIN`, `WD2M_COS`, `WD10M_SIN`, `WD10M_COS` | Wind direction is circular (0° and 360° are the same direction), so it is expressed as sine and cosine, as wind components are used in the literature. | Wang et al. (2023) |
| `PREC_3D`, `PREC_7D` | CHIRPS is supported by rain gauges at monthly accumulation, not daily, so multi-day totals are more reliable than the daily value. | Williams et al. (2024) |
| `PS_CHANGE_24H`, `TMAX_LAG1`, `RH2M_LAG1`, `WS10M_RANGE_LAG1` | The weather of the days before an episode (passing pressure systems, stagnant air) affects pollution. | Seo et al. (2018) |
| `IN_CHIRTS_DAILY_PERIOD` | The published CHIRTS-daily record covers 1983–2016, so `TMAX` and `TMIN` for 2017–2020 come from another version; this flag lets them be checked separately. | Funk et al. (2019); Verdin et al. (2020); Williams et al. (2024) |

Standardisation, deseasonalisation and the train/test split are **not** done here: they belong to the
model stage. The relationships between weather and pollutants are non-linear and interact with each
other (Hu et al., 2021; Weng et al., 2022), so the variables are kept in their original units for a
model that can handle that.

**Result:** 24,286 sector-days, 9 sectors (12 stations), 2013-01-01 to 2020-12-31, 55 columns.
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

**Columns 42–55:** derived variables (section 1).

| # | Column | Description | Unit |
|---|---|---|---|
| 42–43 | `WD2M_SIN`, `WD2M_COS` | Sine and cosine of the wind direction at 2 m | −1 to 1 |
| 44–45 | `WD10M_SIN`, `WD10M_COS` | Sine and cosine of the wind direction at 10 m | −1 to 1 |
| 46 | `PREC_3D` | Precipitation of the day and the 2 previous days | mm |
| 47 | `PREC_7D` | Precipitation of the day and the 6 previous days | mm |
| 48 | `PS_CHANGE_24H` | Surface pressure minus that of the previous day | kPa |
| 49 | `TMAX_LAG1` | Maximum temperature of the previous day | °C |
| 50 | `RH2M_LAG1` | Relative humidity of the previous day | % |
| 51 | `WS10M_RANGE_LAG1` | Wind-speed range at 10 m of the previous day | m/s |
| 52 | `IN_CHIRTS_DAILY_PERIOD` | `True` up to 2016-12-31 (published CHIRTS-daily record) | — |
| 53 | `SEASON` | Winter (Dec–Feb), Spring, Summer, Fall | — |
| 54 | `DAY_OF_WEEK` | Day of the week (0 = Monday, 6 = Sunday) | — |
| 55 | `IS_WEEKEND` | `True` on Saturday and Sunday | — |

`PREC_3D`, `PREC_7D` and the previous-day variables are empty in the first days of 2013, because the
atmospheric files start on 1 January 2013.

---

## 3. Exploratory analysis: main findings

Notebook: [`02_exploratory_analysis.ipynb`](02_exploratory_analysis.ipynb). Charts chosen with
*The Graphic Continuum* (Schwabish & Ribecca), as in the air-quality notebook.

| Family | Main finding |
|---|---|
| Relationship — correlation | O3 follows sun and heat; NO₂ follows cold and humidity; PM2.5 depends on the season. |
| Relationship — temperature | O3 climbs above 20 °C; NO₂ is highest below 0 °C; PM2.5 has a U shape; mild days are the cleanest. |
| Comparing categories — rain and wind | Heavy rain and strong wind reduce exceedances; light rain does not. |
| Part-to-whole | Two regimes: cold days dominated by NO₂ (and Bad), hot days dominated by O3. |
| Comparing categories — wind direction | Most exceedances with winds from S, SE and E; O3 exceedances with SW winds. |
| Comparing categories — Bad days | Bad days are cold, dark, humid and calm; NO₂ ones also have high pressure. |
| Time — persistence | Pollution episodes last one or two days; NO₂ has a weekly cycle. |

![Day type by maximum temperature](figures/05_part_to_whole_day_type_by_temperature.png)

*The share of Good days has a U shape with temperature: cold days are dominated by NO₂, hot days by O3.*

---

## 4. Classification models: main results

Notebook: [`03_classification_models.ipynb`](03_classification_models.ipynb). The models receive only
weather, calendar and sector (no pollutant values, which would be leakage) and answer two questions:
**A.** Good / Acceptable / Bad (`TIPO_DIA`) and **B.** exceeds at least one WHO guideline (`EXCEEDS_WHO`).
They are trained on 2013–2018 (settings chosen on 2018) and tested once on **2019–2020**, with class weights
for the rare classes and scored with balanced accuracy and macro F1.

| Model | Question A · macro F1 | Question B · macro F1 |
|---|---|---|
| Logistic regression (baseline) | 0.46 | 0.67 |
| **Random forest** | **0.57** | **0.74** |
| Gradient boosting (histogram-based) | 0.54 | 0.74 |
| Dummy (always the most frequent class) | 0.30 | 0.45 |

* **Random forest** has the best macro F1 in both questions. In question A it finds 63% of the Bad
  days; gradient boosting finds only 17%.
* **Temperature** is the most important group of variables in both questions, followed by **wind**
  (speed range and direction) and **humidity**. Rain and sunlight add little.
* Polluted days are mainly **cold, humid and calm**, with falling or steady pressure.

![Variable importance](figures/12_permutation_importance.png)

SHAP values are computed in the last cell when the `shap` package is installed (`pip install shap`).

---

## 5. Future projection with a temperature-only model (test)

Notebook: [`04_future_projection.ipynb`](04_future_projection.ipynb). It applies the **logistic regression**
to the synthetic daily temperature series of
[`Climate scenarios/synthetic_series/`](../Climate%20scenarios/synthetic_series/) (RMAWGEN, 2041–2060,
scenarios SSP2-4.5, SSP3-7.0 and SSP5-8.5) and answers question **A** (Good / Acceptable / Bad).

* Logistic regression is used because in notebook 03 it found the most Bad days (89%), and temperature
  was the most important group of variables.
* The synthetic series only contain maximum and minimum temperature, so the model is retrained with
  `TMAX`, `TMIN`, `TMAX_LAG1`, month, day of the week and sector, with the same method as notebook 03. Without
  the other weather variables it is weaker: macro F1 **0.38** vs 0.46, and it finds 69% of the Bad days.
* The series are about **+2.9 °C (TMAX)** and **+2.5 to +2.8 °C (TMIN)** warmer than 2013–2020; the three
  scenarios are almost the same in this period.
* The model predicts many more Bad days than really happen (class weights), so the results are read as
  **changes** against the model's own 2013–2020 reference (each year predicted by a model trained on the
  other years):

| | Model 2013–2020 | SSP2-4.5 | SSP3-7.0 | SSP5-8.5 |
|---|---|---|---|---|
| Good | 58.7% | 55.5% | 55.8% | 55.9% |
| Acceptable | 25.5% | 30.9% | 30.7% | 30.7% |
| Bad | 15.8% | 13.6% | 13.4% | 13.5% |

* **Fewer Bad days** (−2.2 to −2.4 points) and **more Acceptable days** (+5.2 to +5.4 points), mostly in
  **winter**: warmer winters bring fewer of the cold days that concentrated the NO₂ episodes.
* The projection keeps **emissions as in 2013–2020** and isolates the effect of temperature. As a
  straight-line model, the logistic regression does not capture the rise of ozone on very hot summer days,
  and the result comes from one climate model and one generator run.

![Day types by season](figures/18_future_by_season.png)

---

## 6. Future projection with 21-input models by sector (2041–2060)

Script: [`05_build_future_battery.py`](05_build_future_battery.py) · Notebook:
[`05_future_projection_full_model.ipynb`](05_future_projection_full_model.ipynb).

**Assumption: constant conditions for the other atmospheric variables.** Only `TMAX` and `TMIN` change (RMAWGEN
synthetic series of each scenario). Rain, sunlight, humidity, pressure and wind keep their 2013–2020 behaviour,
and emissions are kept as in 2013–2020.

**Battery.** Each future year receives the other variables of one observed year (2013–2020) chosen at random,
on the same calendar date and for the nine sectors at once; the derived variables are recomputed with the
functions of `01_join_air_quality_atmospheric.py`. This is repeated **10 times** (fixed seed). A **control
battery** mixes the observed 2013–2020 temperatures with the other variables of a different year in the same
way, and is the reference for the future.

The batteries are large (about 84 MB and 11 MB) and are **not stored in the repository**: run
`python 05_build_future_battery.py` (about one minute) before opening the notebook. `battery_year_map.csv`
records which observed year was used for each year and realization.

**Models.** One **logistic regression per sector**, with the 21 inputs of notebook 03, trained only with that
sector's days. Together they score a macro F1 of **0.482** on 2019–2020 (general model 0.464) and find 79% of
the Bad days. Each sector has only 10 to 99 Bad days in 2013–2020, so the per-sector results for
Bad days are uncertain.

All sectors together (mean of the 10 realizations):

| | Control 2013–2020 | SSP2-4.5 | SSP3-7.0 | SSP5-8.5 |
|---|---|---|---|---|
| Good | 62.1% | 59.5% | 59.8% | 59.8% |
| Acceptable | 28.3% | 30.4% | 30.3% | 30.3% |
| Bad | 9.6% | 10.1% | 9.9% | 9.9% |

By sector (SSP5-8.5, change in Bad days against each sector's control):

| Change | Sectors |
|---|---|
| More Bad days (all 10 realizations) | Rivière-des-Prairies (+2.4 points), Saint-Dominique (+0.8) |
| Probably more | Autoroute 13 (+0.9; one realization gives a small drop) |
| No clear change | York/Roberval, Saint-Joseph, Anjou, Saint-Jean-Baptiste |
| Fewer Bad days (all 10 realizations) | Sainte-Anne-de-Bellevue (−0.8), Caserne 17 (−0.4) |

* In most sectors the main change is that **Good days become Acceptable** (+2.6 to +5.5 points); in
  Saint-Dominique and Rivière-des-Prairies, part of the Acceptable days become Bad.
* The three scenarios give the same direction in every sector.
* The levels are not realistic (class weights); only changes against the control are interpreted. The other
  variables are not projected and are not physically consistent with the new temperatures.

![Change by sector](figures/21_full_model_change_by_sector.png)

---

## 7. Limitations

* **Spatial resolution.** Only `TMAX`, `TMIN` and `PREC` differ between sectors. All the stations fall in
  the same NASA POWER grid cell, so radiation, UV, humidity, pressure and wind are identical in every
  sector. Differences between sectors must come from the sector itself (location, traffic). Using one
meteorological source for a whole city has given satisfactory results in urban air-quality modelling
(Valencia et al., 2020).
* **Not measured on site.** CHIRPS/CHIRTS and NASA POWER are gridded estimates, not station measurements.
* **Wind is a range** (daily maximum − minimum), not the mean wind speed.
* **Few summer smoke days.** The large wildfire-smoke episodes (2023, 2025) are outside 2013–2020, so the
  model will see very few summer Bad days.
* **Predecessors weigh more in this period.** In 2013–2020, 86% of the Anjou sector comes from station 7
  and 38% of the Saint-Dominique sector from station 61, which reads much more NO₂ than station 31.
  Results for these sectors should be checked with and without `DATA_SOURCE == "predecessor"`.
* **CHIRTS after 2016.** The published CHIRTS-daily record ends in 2016 (Verdin et al., 2020; Williams
  et al., 2024), but the files include `TMAX` and `TMIN` up to 2020 (12,607 rows). The version used for
  2017–2020 must be documented; until then, results can be checked with `IN_CHIRTS_DAILY_PERIOD`.
* **Minimum temperature.** CHIRTS-daily `TMIN` follows the observed variation but can have a systematic
  bias (Parsons et al., 2022).
* **Daily precipitation.** CHIRPS is designed for monthly accumulation (Williams et al., 2024); daily
  `PREC` should be read with care, and `PREC_3D` / `PREC_7D` are preferred.
* **Day definition.** The RSQA day runs from 01:00 to 24:00 Eastern Standard Time. The atmospheric values
  are used as published for the same calendar date.

---

## References

* Bose, A., & Roy Chowdhury, I. (2023). Investigating the association between air pollutants' concentration and meteorological parameters in a rapidly growing urban center of West Bengal, India: a statistical modeling-based approach. *Modeling Earth Systems and Environment, 9*(2), 2877–2892. https://doi.org/10.1007/s40808-022-01670-6
* Çelikten, H. (2026). Evaluating machine learning (RF, XGBoost) and statistical model (MLR) for PM10 and air quality prediction: A case from Kars, Türkiye. *Atmospheric Pollution Research, 17*, 102975.
* Funk, C., Peterson, P., Peterson, S., et al. (2019). A high-resolution 1983–2016 Tmax climate data record based on infrared temperatures and stations by the Climate Hazard Center. *Journal of Climate, 32*(17), 5639–5658.
* Galán-Madruga, D., Broomandi, P., Satyanaga, A., et al. (2025). A methodological framework for estimating ambient PM2.5 particulate matter concentrations in the UK. *Journal of Environmental Sciences, 150*, 676–691. https://doi.org/10.1016/j.jes.2023.11.019
* Gorzelnik, T., Bogacki, M., & Oleniacz, R. (2024). Identification of factors influencing episodes of high PM10 concentrations in the air in Krakow (Poland) using random forest method. *Sustainability, 16*(20), 9015.
* Hu, C., Kang, P., Jaffe, D. A., et al. (2021). Understanding the impact of meteorology on ozone in 334 cities of China. *Atmospheric Environment, 248*, 118221. https://doi.org/10.1016/j.atmosenv.2021.118221
* Li, T., et al. (2023). Contributions of various driving factors to air pollution events: Interpretability analysis from machine learning perspective. *Environment International, 173*, 107861.
* Liu, Q., Cui, B., & Liu, Z. (2024). Air quality class prediction using machine learning methods based on monitoring data and secondary modeling. *Atmosphere, 15*(5), 553.
* Parsons, D., Stern, D., Ndanguza, D., & Sylla, M. B. (2022). Evaluation of satellite-based air temperature estimates at eight diverse sites in Africa. *Climate, 10*(7), 98. https://doi.org/10.3390/cli10070098
* Ravindiran, G., et al. (2026). A cluster-aware synthetic resampling and machine learning framework for multi-class Air Quality Index classification. *Environmental Monitoring and Assessment, 198*, 270.
* Schiller, J., Stiller, S., & Ryo, M. (2025). Artificial intelligence in environmental and Earth system sciences: explainability and trustworthiness. *Artificial Intelligence Review, 58*, 316.
* Sekula, P., et al. (2022). Random forests assessment of the role of atmospheric circulation in PM10 in an urban area with complex topography. *Sustainability, 14*(6), 3388.
* Seo, J., Park, D.-S. R., Kim, J. Y., et al. (2018). Effects of meteorology and emissions on urban air quality: a quantitative statistical approach to long-term records (1999–2016) in Seoul, South Korea. *Atmospheric Chemistry and Physics, 18*(21), 16121–16137. https://doi.org/10.5194/acp-18-16121-2018
* Shelton, S., Liyanage, G., Jayasekara, S., et al. (2022). Seasonal variability of air pollutants and their relationships to meteorological parameters in an urban environment. *Advances in Meteorology, 2022*, 5628911. https://doi.org/10.1155/2022/5628911
* Valencia, V. H., Hertel, O., Ketzel, M., & Levin, G. (2020). Modeling urban background air pollution in Quito, Ecuador. *Atmospheric Pollution Research, 11*(4), 646–666. https://doi.org/10.1016/j.apr.2019.12.014
* Verdin, A., Funk, C., Peterson, P., et al. (2020). Development and validation of the CHIRTS-daily quasi-global high-resolution daily temperature data set. *Scientific Data, 7*, 303.
* Wang, Z., Chen, P., Wang, R., An, Z., & Qiu, L. (2023). Estimation of PM2.5 concentrations with high spatiotemporal resolution in Beijing using the ERA5 dataset and machine learning models. *Advances in Space Research, 71*(8), 3150–3165. https://doi.org/10.1016/j.asr.2022.12.016
* Wei, Q., et al. (2025). Simulation and prediction of PM2.5 concentrations and analysis of driving factors using interpretable tree-based models in Shanghai, China. *Environmental Research, 270*, 121003.
* Weng, X., Forster, G. L., & Nowack, P. (2022). A machine learning approach to quantify meteorological drivers of ozone pollution in China from 2015 to 2019. *Atmospheric Chemistry and Physics, 22*(12), 8385–8402. https://doi.org/10.5194/acp-22-8385-2022
* Williams, E., Funk, C., Peterson, P., & Tuholske, C. (2024). High resolution climate change observations and projections for the evaluation of heat-related extremes. *Scientific Data, 11*, 261.
* Zhang, L., et al. (2024). Explainable ensemble machine learning revealing the effect of meteorology and sources on ozone formation in megacity Hangzhou, China. *Science of the Total Environment, 922*, 171295.

---

## Reproduce

```bash
cd "Joined data (air quality + atmospheric)"
python 01_join_air_quality_atmospheric.py
```

Then open `02_exploratory_analysis.ipynb`, `03_classification_models.ipynb` and `04_future_projection.ipynb`
and run all cells. Notebook 04 reads the synthetic series from `../Climate scenarios/synthetic_series/`.

For notebook 05, first build the batteries, then run all cells of `05_future_projection_full_model.ipynb`:

```bash
python 05_build_future_battery.py
``` Requires
Python 3 with pandas, NumPy, Matplotlib, scikit-learn and Jupyter (`shap` is optional).
