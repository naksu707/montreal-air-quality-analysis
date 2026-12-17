<div align="center">

# Montréal Air Quality Analysis
### Daily air quality, weather and pollution-day prediction for Montréal (2013–2025)

<p align="center">
<img src="https://img.shields.io/badge/Python-8B74C4?style=for-the-badge&logo=python&logoColor=FDDE70" alt="Python" />
<img src="https://img.shields.io/badge/pandas-734D72?style=for-the-badge&logo=pandas&logoColor=FDDE70" alt="pandas" />
<img src="https://img.shields.io/badge/Jupyter-FB8A6A?style=for-the-badge&logo=jupyter&logoColor=white" alt="Jupyter" />
<img src="https://img.shields.io/badge/scikit--learn-FDDE70?style=for-the-badge&logo=scikitlearn&logoColor=734D72" alt="scikit-learn" />
</p>

**In collaboration with Concordia University (Montréal) · Next-Generation Cities Institute (NGCI)**

</div>

> [!NOTE]
> **Status: in progress** · Air-quality data built and cleaned · Exploratory analysis done · Atmospheric data 2013–2020 received and joined · Prediction models done · Future projection 2041–2060 done

---

## About

How often does Montréal breathe clean air, which pollutant is responsible when it does not, and can the weather tell us in advance?

This project builds a **clean daily air-quality dataset** from the city's monitoring network (RSQA), joins it with **atmospheric variables**, and trains a model that classifies each day as **good, acceptable or bad**. The predictions will be displayed in **[CityLayers](https://ngci.encs.concordia.ca/citylayers/login)**, the urban data platform of NGCI at Concordia.

---

## Workflow

| # | Stage | Output | Status |
|---|---|---|---|
| 1 | **Build** the daily dataset from 13 yearly hourly files | `rsqa_daily_air_quality.csv` | Done |
| 2 | **Review and clean** the daily data | `rsqa_daily_clean.csv` + quality log | Done |
| 3 | **Explore** the daily data visually (*The Graphic Continuum*) | 12 figures + findings | Done |
| 4 | **Join** air quality with atmospheric variables (2013–2020) and explore their relationship | `air_quality_atmospheric_daily.csv` + 8 figures | Done |
| 5 | **Model**: classify days as Good / Acceptable / Bad | Trained models + evaluation, projection 2041–2060 | Done |
| 6 | **Visualize**: predictions in CityLayers | Map layers | Planned |

---

## Data

### Air quality: RSQA (Réseau de surveillance de la qualité de l'air)

| Dataset | Content | Source |
|---|---|---|
| **RSQA – Multi-pollutants (continuous)**, 2013–2025 | Hourly NO₂, O₃ and PM2.5, about 1.25 M rows | [donnees.montreal.ca](https://donnees.montreal.ca/fr/dataset/rsqa-polluants-gazeux) |
| **RSQA – Liste des stations** | Location, status and monitoring region of each station | [donnees.montreal.ca](https://donnees.montreal.ca/fr/dataset/rsqa-liste-des-stations) |

*Licence: CC-BY 4.0, Ville de Montréal.*

### Atmospheric variables (2013–2020)

| Variables | Source |
|---|---|
| Maximum and minimum temperature | **CHIRTS** (Climate Hazards Center, UC Santa Barbara) |
| Precipitation | **CHIRPS** (Climate Hazards Center, UC Santa Barbara) |
| Solar radiation, UV, relative humidity, surface pressure, wind | **NASA POWER** (NASA Langley Research Center) |

### Deliberately excluded

- **RSQA – Indice de la qualité de l'air (historique):** it is computed from the same measurements, so using it as an input or target would cause **data leakage**. It may be used later only as an external check.
- **PM10, CO, SO₂, H₂S, BTEX, black carbon and ultrafine particles:** too many gaps or too short a series across the open stations (PM10 is about 90% missing).
- **Atmospheric data 2021–2025:** CHIRPS/CHIRTS will not publish 2021–2025 until 2027, after this research ends, so the join with air quality and the model cover **2013–2020**.

---

## Monitoring network

The analysis covers the **9 sectors of the current network**, one per open station, and the sector boundaries are not changed. Only the open stations define the sectors because the model is meant to support decisions with the data that will keep being published. Temporary stations were excluded because they move between sites.

| Sector | Open station | Coverage | Data from a closed station (`DATA_SOURCE`) |
|---|---|---|---|
| Saint-Jean-Baptiste | 3 | 2013–2025 | — |
| Anjou | 6 | 2020–2025 | **7 Chénier**, 2013–2018 (`predecessor`, no O₃) |
| Caserne 17 | 17 | 2014–2025 | **29 Parc Pilon**, January–April 2013 (`predecessor`) |
| Saint-Dominique | 31 | 2016–2025 | **61 Maisonneuve**, 2013–2015 (`predecessor`, no PM2.5) |
| Autoroute 13 | 33 | no data | **66 Aéroport de Montréal**, 2013–2025 (`substitute`) |
| Rivière-des-Prairies | 55 | 2013–2025 | — |
| Saint-Joseph | 80 | 2013–2025 | — |
| Sainte-Anne-de-Bellevue | 99 | 2013–2025 | — |
| York/Roberval | 103 | 2016–2025 | none: fewer years, less resolving power |

> **Predecessors.** When an open station started after 2013, its sector is trained with the closed station that measured in the same sector before it (0.4–1.3 km away), only for the days before the open station started. The predecessor's data keep their real station number and location: they are not relabelled as the open station's data, but used to train the sector. Station 61 reads much higher NO₂ than station 31 (median 28.0 vs 16.7 µg/m³), so results for the Saint-Dominique sector are also checked without it.
>
> **Why station 66 represents the Autoroute 13 sector.** Station **33 (Autoroute 13)** is listed as open but has **no data** in any of the 13 files: it is a new near-road station whose data are not yet published. Station **66** is listed as closed only because it was **removed in January 2026** for construction at Montréal-Trudeau airport (it is to be relocated), and it has a **complete 2013–2025 series**. It is **2.1 km** from station 33, in the same sector, while every other open station is more than 12 km away. Caveat: station 66 is influenced by air traffic, station 33 by road traffic.
>
> **Sectors without a predecessor.** York/Roberval (103) has data only from 2016. It is still used to train its zone, with less resolving power.
>
> The columns `SECTOR_STATION`, `SECTOR_NAME` and `DATA_SOURCE` record the sector each row represents. Details in [`data_preparation.md`](RSQA%20-%20Multi-Polluants%20(en%20continu)/data_preparation.md) (section 4).

![Air quality monitoring stations in Montréal](img/initial_map_mtl.png)

*Monitoring stations across the Montréal agglomeration by status: closed (fermé), historically closed (fermé-historique), open (ouvert) and temperature-only (temp).*

![Air pollution monitoring regions in Montréal](img/mapa_regiones_monitoreo_mtl.jpg)

*Air pollution monitoring regions of the agglomeration (2026), with the representative station of each region.*

---

## Data preparation

Full details, decisions and column dictionary: **[`data_preparation.md`](RSQA%20-%20Multi-Polluants%20(en%20continu)/data_preparation.md)**.

**From hourly to daily**
- NO₂ and O₃ converted from ppb to µg/m³ (25 °C, 1 atm).
- A pollutant's daily value requires **at least 18 valid hours**.
- **NO₂ and PM2.5:** 24-hour mean. **O₃:** daily maximum 8-hour mean (`O3_MDA8`), as defined by the WHO.
- Non-measurement codes, decimal commas, mixed date formats, duplicate hours and empty filler rows were standardized or removed.

**Cleaning**
- 6 station-days with NO₂ stuck at exactly 0 for 24 hours were set to missing.
- 7 isolated local PM2.5 spikes were **kept and flagged**, not deleted.
- Real network-wide episodes, such as the **June 2023 wildfire smoke**, were kept. The IQR rule was not used to delete values because it would remove real high-pollution days.
- Missing values come from sensor downtime, or from a pollutant a predecessor did not measure, and are **not imputed**.

**Result:** 40,635 station-days, 9 sectors (12 stations), no duplicates and 28 columns.

---

## Day classification

Each station-day is classified against the **WHO 2021 Air Quality Guidelines**:

| Pollutant | Daily metric | WHO 2021 guideline |
|---|---|---|
| NO₂ | 24-hour mean | 25 µg/m³ |
| PM2.5 | 24-hour mean | 15 µg/m³ |
| O₃ | Daily maximum 8-hour mean | 100 µg/m³ |

`WHO_INDEX` = 100 × the highest ratio between a pollutant's daily value and its guideline. It is a project index, not the official Québec IQA.

| Class | Rule | Station-days | Share |
|---|---|---|---|
| **Good** | index ≤ 100 | 32,023 | 78.8% |
| **Acceptable** | 100 < index ≤ 200 | 8,012 | 19.7% |
| **Bad** | index > 200 | 600 | 1.5% |

**What the data shows**
- **O₃** is the dominant pollutant on most days but never drives a *Bad* day; *Bad* days come from **NO₂** (372) and **PM2.5** (228).
- The share of *Good* days rose from about 66–81% (2013–2018) to about 80–83% (from 2019). Part of the low early share comes from the predecessor station 61.
- *Bad* days peak in **2025** (network-wide PM2.5 episodes) and in **2013–2015**.

**Regulatory context:** Québec's **IQA** (MELCCFP) uses per-pollutant sub-indices with categories *Bon*, *Acceptable* and *Mauvais*, and Canada's **AQHI** combines the three pollutants (Québec uses Info-Smog instead). The project follows the stricter WHO 2021 guidelines and keeps the three IQA categories, in English: *Good* (*Bon*), *Acceptable* and *Bad* (*Mauvais*).

---

## Exploratory analysis

Notebook: **[`03_exploratory_analysis.ipynb`](RSQA%20-%20Multi-Polluants%20(en%20continu)/03_exploratory_analysis.ipynb)** · figures in [`figures/`](RSQA%20-%20Multi-Polluants%20(en%20continu)/figures/).

Each chart was chosen with ***The Graphic Continuum*** (Schwabish & Ribecca), which groups charts by the question they answer: distribution, time, comparing categories, part-to-whole, relationship and geospatial. Charts that compare years use only the five stations that cover the whole period (3, 55, 66, 80, 99); charts that compare places use the nine sectors, each joining its predecessor and its open station into one series.

| Family | Main finding |
|---|---|
| Distribution | NO₂ exceeds its guideline most often (≈ 16% of days); NO₂ and PM2.5 are right-skewed, O₃ is symmetric. |
| Time — trend | NO₂ −26% and PM2.5 −22% between 2013–2015 and 2023–2025; O₃ did not improve. |
| Time — season | NO₂ peaks in winter, O₃ in spring–summer, PM2.5 in winter and early summer. |
| Time — week | NO₂ is ≈ 40% lower on Sundays than mid-week: a traffic signature. |
| Time — calendar | Exceedances shifted from winter (NO₂) to summer (wildfire smoke) from 2023. |
| Comparing categories | Central sectors and Autoroute 13 exceed a guideline on ≈ 1 day in 4–5; the west end on ≈ 1 in 8. Saint-Dominique reaches 34% because of its predecessor years (station 61). |
| Part-to-whole | *Bad* days come from NO₂ in winter and from PM2.5 in summer, never from O₃. |
| Relationship | Pollutant relationships change sign between winter and summer. |
| Geospatial | Air quality is worst near traffic (centre, east and Autoroute 13) and best at the west end and north. |

![Exceedance rate by sector](RSQA%20-%20Multi-Polluants%20(en%20continu)/figures/12_geospatial_station_map.png)

*Share of days above at least one WHO guideline, by zone of influence of each station (2013–2025).*

![Share of days above a WHO guideline by year and month](RSQA%20-%20Multi-Polluants%20(en%20continu)/figures/06_time_calendar_heatmap.png)

*Until 2022 exceedances were concentrated in winter; from 2023, summer wildfire smoke takes over.*

---

## Atmospheric data

Daily files for each of the 9 sectors (`at_data_<station>.csv`, 2,922 days from 2013 to 2020) with:

`TMAX`, `TMIN`, `PREC`, solar radiation (`ALLSKY_SFC_SW_DWN`), UV (`ALLSKY_SFC_UVA`, `ALLSKY_SFC_UVB`, `ALLSKY_SFC_UV_INDEX`), relative humidity (`RH2M`), surface pressure (`PS`), wind speed range (`WS2M_RANGE`, `WS10M_RANGE`) and wind direction (`WD2M`, `WD10M`).

**Joining with air quality:** by `DATE` and `SECTOR_STATION`. Each sector file also goes with its predecessor rows, and the Autoroute 13 file (`at_data_autoroute13.csv`) goes with the rows of station 66, 2.1 km away. The joined dataset and its exploratory analysis are in [`Joined data (air quality + atmospheric)/`](Joined%20data%20(air%20quality%20%2B%20atmospheric)/README.md): **24,286 sector-days** from 2013 to 2020. Main findings: O₃ follows sun and heat, NO₂ follows cold, humid and calm days, and the share of *Good* days has a U shape with temperature.

**Known limitations**
- **Coarse resolution:** all stations fall in one NASA POWER grid cell, so those variables are identical for every station. Only temperature and precipitation differ.
- **Not measured on site:** CHIRPS/CHIRTS are gridded estimates, not station measurements.
- **Wind is a range** (daily max − min), not mean wind speed.
- **Shorter period:** atmospheric data ends in 2020, while air quality runs to 2025.

**2021–2025:** CHIRPS/CHIRTS data for 2021–2025 will not be published until 2027, after this research ends, so they are not used (see *Deliberately excluded*). The join and the model use 2013–2020; the 2021–2025 air-quality data remain part of the exploratory analysis.

## Prediction model

Notebook: [`03_classification_models.ipynb`](Joined%20data%20(air%20quality%20%2B%20atmospheric)/03_classification_models.ipynb). Three models (logistic
regression, random forest and gradient boosting) learn the type of each sector-day from the weather, the
calendar and the sector (21 inputs, no pollutant values). They are trained on 2013–2018 and tested once on
**2019–2020**.

**Two questions to train, one to predict.** The models were trained and compared on two questions:

| Question | Target | Classes | Macro F1 (logistic regression · random forest · gradient boosting) |
|---|---|---|---|
| **A.** How polluted was the day? | `TIPO_DIA` | *Good* / *Acceptable* / *Bad* | 0.46 · 0.57 · 0.54 |
| **B.** Did the day exceed at least one WHO guideline? | `EXCEEDS_WHO` | No / Yes | 0.67 · 0.74 · 0.74 |

Question B is easier for the models, and both questions point to the same variables (temperature, humidity
and wind). **The projection 2041–2060 uses only question A**, because it contains question B and says more:
a day above a guideline is an *Acceptable* or *Bad* day, so question A gives both the share of days above a
guideline and the share of *Bad* days (the two numbers of each zone in the maps). Question B cannot tell an
*Acceptable* day from a *Bad* one. The confusion matrices and the reasons below refer to question A.

![Confusion matrices of the three models on 2019–2020](<Joined%20data%20(air%20quality%20%2B%20atmospheric)/figures/09_confusion_question_a.png>)

*Confusion matrices of question A on 2019–2020. Each row is the real type of day and each column the type the model
predicted; the diagonal holds the days classified correctly (% of each real class, number of days in brackets).*

| Model | Macro F1 | *Bad* days found | *Acceptable* days found | *Good* days found |
|---|---|---|---|---|
| **Logistic regression** | 0.46 | **89%** (63 of 71) | 51% | 71% |
| Random forest | 0.57 | 63% (45 of 71) | 69% | 77% |
| Gradient boosting | 0.54 | 17% (12 of 71) | 68% | 83% |

**Why logistic regression.** Random forest has the best overall score (macro F1), but the model is used to
project polluted days, and the logistic regression was chosen because:

1. **It misses the fewest *Bad* days.** It finds 89% of them, against 63% for random forest and 17% for
   gradient boosting. *Bad* days are the ones with the largest effect on health, so missing one costs more
   than a false alarm.
2. **Its effects change smoothly with temperature.** The future series are about 3 °C warmer than 2013–2020,
   so some future days are warmer than any training day (maximum up to 40 °C against 36 °C observed; minimum
   up to 30 °C against 25 °C). The logistic regression continues the trend it learned
   on those days, while tree models (random forest, gradient boosting) give the same answer as for the warmest
   day they have seen.
3. **It is simple and readable:** each input has one coefficient, so the direction of each effect can be
   checked and explained.

**The cost of this choice** is a large number of false alarms. Of the 512 days it calls *Bad*, only 63 were
(12%), and it calls *Acceptable* or *Bad* many days that were *Good*. This is why, in the projection, its
levels are higher than the observed ones and the change against the control is the value to read. For the
projection it is trained **once per sector** (macro F1 0.48, 79% of the *Bad* days found); see
[`Joined data (air quality + atmospheric)/README.md`](Joined%20data%20(air%20quality%20%2B%20atmospheric)/README.md), sections 4 and 6.

---

## Future projection (2041–2060)

How would the share of polluted days change if only the temperature changed? The synthetic daily temperature
series of three climate scenarios (WorldClim CMIP6, GISS-E2-1-G, RMAWGEN generator; SSP2-4.5, SSP3-7.0 and
SSP5-8.5) are combined with the rest of the weather of 2013–2020 (10 realizations), and **one logistic
regression per sector** predicts the type of each day. Emissions are kept as in 2013–2020. Method and
limitations: [`Joined data (air quality + atmospheric)/README.md`](Joined%20data%20(air%20quality%20%2B%20atmospheric)/README.md), section 6.

**Maps by zone of influence of each station.** Each map shows the share of days predicted above at least one
WHO guideline. The control 2013–2020 is the baseline: the same models fed with the observed temperatures. The
four maps share **one colour scale** (30–50%, yellow → orange → red), so a zone that turns more orange or red
gains polluted days. In the scenario maps the change against the control is written in brackets. The models predict
more polluted days than really happen, so the change, not the level, is the value to read. Maps and script in
[`maps/`](maps/).

| Control 2013–2020 | SSP2-4.5 · 2041–2060 |
|---|---|
| ![Control 2013–2020 exceedance by zone](maps/exceedance_zones_control_2013_2020.png) | ![SSP2-4.5 exceedance by zone](maps/exceedance_zones_ssp245_2041_2060.png) |
| **SSP3-7.0 · 2041–2060** | **SSP5-8.5 · 2041–2060** |
| ![SSP3-7.0 exceedance by zone](maps/exceedance_zones_ssp370_2041_2060.png) | ![SSP5-8.5 exceedance by zone](maps/exceedance_zones_ssp585_2041_2060.png) |

*All zones except Saint-Dominique gain days above a guideline (+0.8 to +4.8 points); the largest rise is in
Sainte-Anne-de-Bellevue and Anjou. The three scenarios draw almost the same map.*

> **Note on the colour scales.** The observed map of the exploratory analysis (figure 12) uses a 10–50% scale,
> because the measured shares go from 13% to 34%. The four maps above use a 30–50% scale, because the predicted
> shares go from 34% to 46%; the narrower range makes the change between the control and each scenario easier
> to see. The colours of figure 12 and of these maps are therefore not comparable with each other.

**Calendar of days above a WHO guideline, by scenario** (all sectors, mean of 10 realizations):

![Calendar SSP2-4.5](<Joined%20data%20(air%20quality%20%2B%20atmospheric)/figures/23_calendar_ssp245.png>)

![Calendar SSP3-7.0](<Joined%20data%20(air%20quality%20%2B%20atmospheric)/figures/24_calendar_ssp370.png>)

![Calendar SSP5-8.5](<Joined%20data%20(air%20quality%20%2B%20atmospheric)/figures/25_calendar_ssp585.png>)

*December to March stay the months with most days above a guideline and July to September the cleanest; against
the control, the largest increases are in March and April.*

---

## Repository structure

```text
montreal-air-quality-analysis/
├── RSQA - Multi-Polluants (en continu)/
│   ├── dataset 2013 - 2025/              # 13 yearly hourly files (raw)
│   ├── 01_build_daily_dataset.py         # Step 1: hourly → daily
│   ├── 02_data_review_cleaning.ipynb     # Step 2: review and cleaning
│   ├── 03_exploratory_analysis.ipynb     # Step 3: exploratory visual analysis
│   ├── figures/                          # Charts from step 3
│   ├── data_preparation.md               # Decisions and column dictionary
│   ├── rsqa_daily_air_quality.csv        # Daily dataset (before cleaning)
│   ├── rsqa_daily_clean.csv              # Clean daily dataset ← use this one
│   ├── rsqa_daily_quality_log.csv        # Cleaning log
│   └── rsqa_station_report.csv           # Coverage per station
├── RSQA - liste des stations/            # Station list and agglomeration limits (GeoJSON)
├── Atmospheric data (CHIRPS-CHIRTS, NASA POWER)/
│   ├── dataset 2013 - 2020/              # One file per station
│   └── README.md                         # Variables and limitations
├── Joined data (air quality + atmospheric)/
│   ├── 01_join_air_quality_atmospheric.py   # Step 4: join by sector and day (2013–2020)
│   ├── 02_exploratory_analysis.ipynb        # Step 4: weather vs pollutants
│   ├── figures/                             # Charts from step 4
│   ├── air_quality_atmospheric_daily.csv    # Joined dataset ← input for the model
│   ├── join_report.csv                      # Rows per sector and station
│   ├── 03_classification_models.ipynb       # Step 5: classification models
│   ├── 04_future_projection.ipynb           # Test: temperature-only projection
│   ├── 05_build_future_battery.py           # Synthetic data battery 2041–2060
│   ├── 05_future_projection_full_model.ipynb  # Projection with one model per sector
│   └── README.md                            # Join decisions, dictionary and findings
├── docs/                                 # Reference papers and reports
├── img/                                  # Maps used in this README
└── maps/                                 # Maps in PDF and PNG
    ├── make_maps.py                      # Exceedance maps by zone (control and scenarios)
    └── zones/                            # Zone of influence of each station (shapefile)
```

---

## Reproduce

```bash
cd "RSQA - Multi-Polluants (en continu)"
python 01_build_daily_dataset.py
```

Then open `02_data_review_cleaning.ipynb` and `03_exploratory_analysis.ipynb` and run all cells. To join the atmospheric data:

```bash
cd "Joined data (air quality + atmospheric)"
python 01_join_air_quality_atmospheric.py
```

and run `02_exploratory_analysis.ipynb` in that folder. Requires Python 3 with pandas, NumPy, Matplotlib and Jupyter.

---

## References

The methodological framework draws on the documents in [`docs/`](docs/), including:

- **WHO (2021).** *WHO global air quality guidelines.* Basis for the day classification.
- **Schwabish, J. & Ribecca, S. (2014).** *The Graphic Continuum.* PolicyViz. Basis for the chart selection.
- **Direction régionale de santé publique de Montréal (2023).** Air quality in Montréal report.
- **Rowland et al. (2024).** Atmospheric variables and their relationship with air pollutants: temperature, wind, rainfall, temporal patterns and thermal inversions.
- **Altamirano del Carmen, M. A., Estrada, F. & Gay-García, C. (2021).** A new method for assessing the performance of general circulation models based on their ability to simulate the response to observed forcing. *Journal of Climate*, 34(13), 5385–5402. https://doi.org/10.1175/JCLI-D-20-0510.1
- **Knutti, R., Masson, D. & Gettelman, A. (2013).** Climate model genealogy: Generation CMIP5 and how we got there. *Geophysical Research Letters*, 40(6), 1194–1199. https://doi.org/10.1002/grl.50256
- **Eyring, V., Bony, S., Meehl, G. A., Senior, C. A., Stevens, B., Stouffer, R. J. & Taylor, K. E. (2016).** Overview of the Coupled Model Intercomparison Project Phase 6 (CMIP6) experimental design and organization. *Geoscientific Model Development*, 9(5), 1937–1958. https://doi.org/10.5194/gmd-9-1937-2016
- **Fick, S. E. & Hijmans, R. J. (2017).** WorldClim 2: new 1-km spatial resolution climate surfaces for global land areas. *International Journal of Climatology*, 37(12), 4302–4315. https://doi.org/10.1002/joc.5086
- **Cordano, E. & Eccel, E. (2016).** Tools for stochastic weather series generation in R environment. *Italian Journal of Agrometeorology*, 21(3), 31–42. https://doi.org/10.19199/2016.3.2038-5625.031
- **Cordano, E. & Eccel, E. (2025).** *RMAWGEN: Multi-Site Auto-Regressive Weather GENerator* (R package version 1.3.9.3). https://doi.org/10.32614/CRAN.package.RMAWGEN
- **IPCC (2023).** *Climate Change 2023: Synthesis Report. Contribution of Working Groups I, II and III to the Sixth Assessment Report of the Intergovernmental Panel on Climate Change* (Core Writing Team, H. Lee & J. Romero, Eds.). IPCC, Geneva. https://doi.org/10.59327/IPCC/AR6-9789291691647
- Spanish-language studies and monitoring protocols on atmospheric variables and pollutant behaviour.

---

## Roadmap

- [x] Station selection and monitoring network maps
- [x] Daily air-quality dataset 2013–2025
- [x] Data review, cleaning and day classification
- [x] Atmospheric data 2013–2020
- [x] Exploratory visual analysis (*The Graphic Continuum*)
- [x] Join air quality and atmospheric data (2013–2020) and exploratory analysis
- [x] Prediction models and evaluation
- [x] Future projection 2041–2060 (three climate scenarios)
- [ ] Predictions in CityLayers
- [ ] Comparison with Cali, Colombia

---

## Acknowledgements

Developed in collaboration with **Concordia University** and the **Next-Generation Cities Institute (NGCI)**, Montréal.

**Data:** Ville de Montréal, RSQA (CC-BY 4.0) · Climate Hazards Center, UC Santa Barbara (CHIRPS/CHIRTS) · NASA Langley Research Center (POWER).

<div align="center">

Made by **[Maria Jose Ospina](https://github.com/naksu707)** and **[Edwin Alejandro Chávez](https://www.linkedin.com/in/edwin-alejandro-ch%C3%A1vez-esquivel-2b9718323/)**

</div>
