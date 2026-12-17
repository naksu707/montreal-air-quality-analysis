# Data Preparation — RSQA Daily Air-Quality Dataset (2013–2025)

This document explains **what was done** to turn thirteen yearly files of hourly measurements from
Montréal's air-quality monitoring network (RSQA) into one analysis-ready daily dataset, and **why** each
decision was made.

| Step | File | Output |
|---|---|---|
| 1. Consolidation (hourly → daily) | `01_build_daily_dataset.py` | `rsqa_daily_air_quality.csv`, `rsqa_build_report.csv`, `rsqa_station_report.csv` |
| 2. Review and cleaning | `02_data_review_cleaning.ipynb` | `rsqa_daily_clean.csv`, `rsqa_daily_quality_log.csv` |

```
RSQA - Multi-Polluants (en continu)/dataset 2013 - 2025/
    rsqa-multi-polluants2013.csv ... rsqa-multi-polluants2025.csv     hourly, 13 files, 1.25 M rows
lista-estaciones.csv                                                  official station list
                │
                ▼  01_build_daily_dataset.py
rsqa_daily_air_quality.csv  (+ build and station reports)             daily, 9 sectors, 40,635 station-days
                │
                ▼  02_data_review_cleaning.ipynb
rsqa_daily_clean.csv  (+ rsqa_daily_quality_log.csv)                  analysis-ready
```

---

## 1. Source data

**RSQA – Multi-Polluants (en continu)**, Ville de Montréal, published on Données Québec under CC-BY 4.0.
Each yearly file holds hourly average concentrations per station.

**RSQA – Liste des stations**, Ville de Montréal: number, name, status (`ouvert`, `fermé`,
`fermé-historical`, `temp`) and coordinates of every station.

Facts from the official data dictionary that drive the processing:

| Item | Value |
|---|---|
| Units | **NO2 and O3 in ppb**; PM2.5 in µg/m³ |
| Time zone | Eastern Standard Time (HNE) all year — no daylight-saving change |
| Timestamp (from 2013) | Marks the **end** of the hour (`02:00` = measurements from 01:01 to 02:00) |
| Day | 01:00 → 24:00 |
| Non-measurement codes | `alarm`, `down`, `InVld`, `<Samp`, `calib`, `span`, `zero`, `purge`, `RS232`, `FailPwr`, `No Data`, `N/M`, `N/A`, empty cells |

Because the clock never switches to daylight time, every day has exactly 24 hourly slots.

---

## 2. Why consolidate the 13 files into one

The yearly files are not consistent with each other. Their structure, verified file by file:

| Years | Station column | Date and time | PM2.5 column | Last hour of the day written as |
|---|---|---|---|---|
| 2013 | `NUMERO_STATION` | `DATE_HEURE`, `dd-mm-yyyy hh:mm` | `PM2.5` | `24:00` |
| 2014 | `NUMERO_STATION` | `Date` (`yyyy-mm-dd`) + `heure` (`h:mm`), two columns | `PM2.5` | `0:00`, same date |
| 2015–2019 | `NO_POSTE` | `DATE_ HEURE` (space inside the name), `yyyy-mm-dd hh:mm` | `PM2,5` | `00:00`, same date |
| 2020–2021 | `NO_POSTE` | `DATE_HEURE`, `yyyy-mm-dd hh:mm` (2021 adds a `site` column) | `PM2,5` | `00:00`, same date |
| 2022–2023 | `NO_POSTE` | `DATE_HEURE`, `dd-mm-yyyy hh:mm` | `PM2,5` | `24:00` |
| 2024–2025 | `NO_POSTE` | `DATE_HEURE`, `dd-mm-yyyy hh:mm` | `PM2.5` | `24:00` |

Analysing the files one by one would repeat the same fixes thirteen times. A single script gives one
reproducible path from the raw files to one dataset. It handles:

* **Column names.** Names are normalised (upper case, no spaces, no quotes, no BOM, `.` → `,`) and matched
  against a list of aliases, never by position.
* **Separators.** Files are read with explicit `sep=","` and `decimal="."`; a decimal comma is converted
  only inside values that look like `123,45`, never with a global replacement.
* **Non-measurement codes.** Every non-numeric code becomes `NaN`, so the number of valid hours can be
  counted. Over the 13 files there are about 189,000 such codes for NO2, 94,000 for PM2.5 and 212,000 for
  O3 (counted per year in `rsqa_build_report.csv`).
* **Two date formats.** ISO (`yyyy-mm-dd`) and day-first (`dd-mm-yyyy`) dates are parsed separately with
  explicit formats, so day and month can never be swapped.
* **Two ways of writing midnight.** Both notations mean "the hour that closes the day". The script detects
  which one each file uses (in the ISO files the `00:00` row comes right after the `23:00` row of the same
  date) and converts both to the real instant, the next day at 00:00. The day of each hour is then
  `timestamp − 1 hour`. Every file then runs exactly from 1 January 01:00 to 1 January 00:00 of the next
  year.
* **Filler rows.** 2013, 2014 and 2022 contain rows for **29 February**, which does not exist in those
  years (288, 264 and 264 rows). All of them are empty (`N/M`) and are dropped. 2014 and 2023 also end with
  empty rows.
* **Duplicates.** 2023 and 2024 contain one exact copy of an hour for station 3 (31 December, 01:00). The
  copy is removed.

---

## 3. Why a daily resolution

1. **The atmospheric variables are daily.** Precipitation, maximum and minimum temperature, humidity,
   solar radiation, wind and pressure come from CHIRPS/CHIRTS and NASA POWER at a daily time step. Both
   datasets must share the same resolution to be joined by station and date.
2. **The task classifies days.** The project classifies each day as good or bad, so the unit of analysis
   is the station-day.
3. **Health guidelines are daily.** The WHO short-term guidelines are defined over 24 hours (NO2, PM2.5)
   or as a daily maximum (O3).
4. **Less noise.** Hourly data contain short peaks and maintenance gaps; a daily value is more stable.

---

## 4. Which stations: the nine sectors of the current network

The hourly files contain **15 stations**, but the official list marks only **9 as open** (`ouvert`), which
are the 9 stations and sectors on the project map. The dataset covers those **nine sectors**, and their
boundaries are not changed. Some sectors also receive data from a closed station that measured inside
them, recorded in the `DATA_SOURCE` column:

| Station | Name | Status | Data 2013–2025 | In the dataset | `DATA_SOURCE` |
|---|---|---|---|---|---|
| 3 | Saint-Jean-Baptiste | ouvert | 2013–2025 | Yes, sector 3 | `open station` |
| 6 | Anjou | ouvert | 2020–2025 | Yes, sector 6 | `open station` |
| 17 | Caserne 17 | ouvert | 2014–2025 | Yes, sector 17 | `open station` |
| 31 | Saint-Dominique | ouvert | 2016–2025 | Yes, sector 31 | `open station` |
| 33 | Autoroute 13 | ouvert | **none** | — represented by station 66 | — |
| 55 | Rivière-des-Prairies | ouvert | 2013–2025 | Yes, sector 55 | `open station` |
| 80 | Saint-Joseph | ouvert | 2013–2025 | Yes, sector 80 | `open station` |
| 99 | Sainte-Anne-de-Bellevue | ouvert | 2013–2025 | Yes, sector 99 | `open station` |
| 103 | York/Roberval | ouvert | 2016–2025 | Yes, sector 103 | `open station` |
| 66 | Aéroport de Montréal | fermé (removed January 2026) | 2013–2025 | Yes, sector 33 | `substitute` |
| 7 | Chénier | fermé | 2013–2018 (no O3) | Yes, sector 6, 2013–2018 | `predecessor` |
| 29 | Parc Pilon | fermé | January–April 2013 | Yes, sector 17, 2013 | `predecessor` |
| 61 | Maisonneuve | fermé | 2013–2015 (no PM2.5) | Yes, sector 31, 2013–2015 | `predecessor` |
| 13 | Drummond | fermé | 2013–2015 (PM2.5 only) | No | — |
| 28 | Échangeur Décarie | fermé-historical | 2013–2025 | No | — |
| 50 | Hochelaga-Maisonneuve | fermé-historical | 2013–2025 (PM2.5 only) | No | — |

**Why the current network**

1. **The model supports decisions with the data that will keep being published.** Those data come from
   the open stations, so the model is built on the **current** sectors. Predictions and the heatmap are
   displayed in CityLayers on the same sectors. A model built on the sectors of closed stations would
   describe places where nothing will be measured. When the RSQA opens a new station, it is placed to
   recover the information of the sector, so the sector boundaries stay the same.
2. **Temporary stations are excluded** (`temp`: Station Nomade, Longue-Pointe). They are moved between
   sites, so their series do not describe a fixed location.

Inside these sectors, three rules decide which data train each sector:

* **Open station with data:** its own series (4.1 for the Autoroute 13 sector, which has no data).
* **Open station that started after 2013:** the closed station that measured in the same sector before it
  (4.2).
* **No station to fill the gap:** the sector is trained with the data it has, and its results have less
  resolving power (4.3).

**Trade-off.** The selection removes 10,149 of 50,784 station-days (20%): stations 28 and 50, which
measured until the end of 2025 in sectors that already have their own data (station 28 is 5.3 km from
station 33, whose sector is covered by station 66; station 50 is 2.5 km from station 80), and station 13
(4.2). The selection is controlled by two parameters in the script (`STATION_STATUS_KEEP` and
`SECTOR_SOURCES`), so the dataset can be regenerated with other choices, and `rsqa_station_report.csv`
lists each station with the reason it was included or excluded.

**How the sector is recorded.** Every row keeps the real number, name and coordinates of the station that
measured it, because that is where the air was measured. A predecessor's data are **not** relabelled as
the open station's data: they are used to train the sector, because decisions will be made with what the
open station reports. Three columns say which sector each row represents:

| Column | Open station | Predecessor (7, 29, 61) | Substitute (66) |
|---|---|---|---|
| `SECTOR_STATION` | its own number | 6, 17 or 31 | 33 |
| `SECTOR_NAME` | its own name | Anjou, Caserne 17 or Saint-Dominique | Autoroute 13 |
| `DATA_SOURCE` | `open station` | `predecessor` | `substitute` |

`(SECTOR_STATION, DATE)` is unique: a sector never has two stations on the same day.

### 4.1 Station 66 represents the Autoroute 13 sector

Station **33 (Autoroute 13)** is listed as open but has **no data** in the study period, while station
**66 (Aéroport de Montréal)** is listed as closed but has a **complete series** up to 31 December 2025:

* **Station 33 has no measurements.** The 13 hourly files (2013–2025) contain **0 rows** for station 33, and
  the 2021 file, the only one with a station-name column, has no row named "Autoroute 13". The RSQA's 2023
  air-quality report describes it as a future near-road station alongside Autoroute 13 in Saint-Laurent,
  with gradual commissioning planned from autumn 2024, so its data are not yet published.
* **Station 66 was closed after the study period, and not for a data-quality reason.** It measured the three
  pollutants on 4,694 days from 2013 to 2025. It was removed in **January 2026** because of construction at
  Montréal-Trudeau airport; the City of Dorval and Aéroports de Montréal (ADM) describe it as a station to
  be **relocated**, not permanently closed. The station list (revised in May 2026) records it as `fermé`.
* **Station 66 lies in the Autoroute 13 sector.** It is **2.1 km** from station 33, while the next nearest
  open stations are York/Roberval (12.4 km) and Saint-Dominique (14.4 km). The RSQA assigns each station to
  one geographic sector, and on the sector map both stations fall in the Autoroute 13 sector.

The status in the list therefore reflects 2026, after the study period. For 2013–2025, station 66 is the
only station with data that describes the Autoroute 13 sector, so it is used to represent it instead of
leaving the sector empty.

**Limitation.** Station 66 is influenced by **air traffic** (the RSQA reports the highest ultrafine-particle
levels of the network there), while station 33 is a **road-traffic** station. Both are traffic-influenced
sites in the west-centre of the island, but their exact pollution mix can differ. Analyses can exclude it
with `DATA_SOURCE != "substitute"`; when station 33 publishes data, it can replace station 66 by removing
`66` from `SECTOR_SOURCES` in the script and running it again.

### 4.2 Predecessors: closed stations that measured in the sector before the open station

Three open stations started after 2013. In each of their sectors, a closed station measured before them,
and the two series **do not overlap**: the predecessor stopped before the open station started.

| Sector (open station starts) | Predecessor | Distance | Days used | Pollutants |
|---|---|---|---|---|
| 6 Anjou (January 2020) | **7 Chénier** | 1.3 km | 2,184 (2013–2018) | NO2, PM2.5 (no O3) |
| 17 Caserne 17 (January 2014) | **29 Parc Pilon** | 0.4 km | 95 (January–April 2013) | NO2, PM2.5, O3 |
| 31 Saint-Dominique (January 2016) | **61 Maisonneuve** | 1.3 km | 1,095 (2013–2015) | NO2, O3 (no PM2.5) |

The predecessor's data are used **only for the days before the open station's first measurement**, so a
predecessor never adds a second series to a sector. With them, **eight of the nine sectors have data from
2013**; sector 17 has a gap from April to December 2013 and sector 6 has no data in 2019.

**Why station 13 is not used.** The Saint-Dominique sector had a second closed station in 2013–2015,
**13 Drummond** (1.7 km), which measured only PM2.5. Combining it with station 61 would give the sector the
three pollutants, but each row would mix values measured at two different places, and the day type would
be computed from pollutants that were not measured at the same point. Each row therefore comes from a
single station, and the Saint-Dominique sector has no PM2.5 in 2013–2015.

**Pollutants not measured.** Station 7 has no O3 analyser and station 61 has no PM2.5 analyser, so sector 6
has no O3 before 2020 and sector 31 has no PM2.5 before 2016. Those days are classified with the
pollutants available (`N_POLLUTANTS` = 2) and are less certain: an exceedance of the missing pollutant
would not be seen.

**Limitation: the predecessor is not always comparable with the open station.** Station 7 behaves like
station 6 (NO2 medians of 14.6 and 15.1 µg/m³). **Station 61 does not: its NO2 median is 28.0 µg/m³,
against 16.7 at station 31**, and it exceeds the NO2 guideline on 62% of its days against 22%. The network
barely changed between their periods (13.4 µg/m³ in 2013–2015 and 12.8 in 2016–2018 at the five
full-period stations), so the difference comes from the site, not from the years: station 61 was more
exposed to traffic. The Saint-Dominique sector therefore looks more polluted in 2013–2015 than what
station 31 measures. Results for that sector should be checked with and without the predecessor rows
(`DATA_SOURCE != "predecessor"`).

### 4.3 Sectors without a predecessor: fewer years, less resolving power

**Sector 103 (York/Roberval)** starts in January 2016 and no closed station with data measured in it before.
It is still used to train the model for its zone, with **six fewer years** of data than most sectors. Its
results are expected to have **less resolving power**, and this should be stated when they are reported.
The same applies, to a lesser degree, to the gaps of sectors 6 (2019) and 17 (April–December 2013) and to
the pollutants missing in 4.2.

---

## 5. Why only three pollutants (NO2, PM2.5, O3)

| Criterion | NO2 | PM2.5 | O3 |
|---|---|---|---|
| Measured continuously 2013–2025 | Yes | Yes | Yes |
| Measured at every open station | Yes | Yes | Yes |
| WHO 2021 short-term guideline | Yes | Yes | Yes |
| Part of the Québec air-quality index (IQA) | Yes | Yes | Yes |

They are the urban pollutants most closely linked to health effects (traffic, combustion, photochemical
smog) and the only ones with near-complete coverage over the whole period.

**Excluded**

* **PM10.** Even after recovering the values written with a decimal comma in 2014 and the lower-case
  column `pm10` in 2021, about **90% of the hourly series is missing**. The column does not exist in
  2015–2017 and 2022–2023, and it is 100% `N/M` in 2024–2025. Data only exist for 2013–2014 and 2018–2021,
  at one to four stations at a time, most of which are now closed.

  | Year | Valid hours | Stations | Days with ≥ 18 h |
  |---|---|---|---|
  | 2013 | 10,256 | 29, 50 | 426 |
  | 2014 | 17,276 | 17, 50 | 718 |
  | 2015–2017 | 0 (no column) | — | 0 |
  | 2018 | 34,116 | 17, 28, 50, 103 | 1,421 |
  | 2019 | 33,706 | 17, 28, 50, 103 | 1,392 |
  | 2020 | 25,510 | 28, 50, 103 | 1,053 |
  | 2021 | 8,202 | 50 | 336 |
  | 2022–2023 | 0 (no column) | — | 0 |
  | 2024–2025 | 0 (100% `N/M`) | — | 0 |

* **CO, SO2, H2S, BTEX, PST.** Fewer stations and shorter series.
* **Black carbon (BC) and ultrafine particles (PUF).** Only available from 2017 and 2021.
* **The RSQA air-quality index dataset (IQA).** It is computed from these same measurements, so using it
  as an input or as the target would cause **data leakage**. It may be used later only as an external
  reference.

---

## 6. From hourly to daily values (`01_build_daily_dataset.py`)

### 6.1 Units

NO2 and O3 are converted from ppb to µg/m³ so that all three pollutants share the unit of the WHO
guidelines. Conversion at 25 °C and 1 atm (molar volume 24.45 L/mol):

| Pollutant | Molar mass | µg/m³ per ppb |
|---|---|---|
| NO2 | 46.01 g/mol | 1.882 |
| O3 | 48.00 g/mol | 1.963 |

> **Why this matters.** The first version of the pipeline compared NO2 and O3 in ppb with thresholds in
> µg/m³. Their ratios were about half their real value, which classified 92% of the days as "Good" and made
> PM2.5 look like the dominant pollutant. With correct units, O3 and NO2 decide most days.

### 6.2 Hourly validity

* Negative concentrations are invalid (none were found in NO2, PM2.5 or O3).
* **O3 above 150 ppb in one hour is invalid.** Across 2013–2025 the highest hourly O3 is 88 ppb, except
  for 30 hours at station 99 in 2014 (9–10 February and 29–30 July) with values between 220 and 263 ppb,
  some of them at night, when O3 cannot be produced. They match unflagged calibration or instrument
  faults and are removed.

### 6.3 Completeness: 18 valid hours per pollutant

A pollutant's daily value is kept only if that pollutant has **at least 18 valid hours (75% of the day)**.
The rule is applied to each pollutant separately, so a day can have a valid NO2 value and no O3 value. It
is the same 75% criterion the RSQA uses to validate one hour from minute data. In practice about 95–97%
of the kept values use all 24 hours.

A station-day is kept when at least one of the three pollutants is valid.

### 6.4 Daily statistic: the one each guideline is defined on

| Pollutant | Daily metric used to classify | Why |
|---|---|---|
| NO2 | `NO2_MEAN` — 24-hour mean | WHO guideline is a 24-hour mean |
| PM2.5 | `PM25_MEAN` — 24-hour mean | WHO guideline is a 24-hour mean |
| O3 | `O3_MDA8` — daily maximum of the 8-hour running mean | WHO guideline is a maximum 8-hour mean |

`O3_MDA8` follows the usual convention (EU Air Quality Directive 2008/50/EC): each 8-hour window is
assigned to the day it ends, a window needs at least 6 valid hours, and the day needs at least 18 valid
windows plus the 18-hour rule above.

**Why not the median.** The first version used the daily median because it resists short peaks. The
guidelines are defined on the mean, though, and the median of right-skewed pollution data is lower than
the mean. The review notebook (section 2.7) shows that classifying with medians would label **2,456 of the
8,612 days that exceed a guideline (about 29%) as "Good"**. The medians are kept as extra, robust features
(`NO2_MEDIAN`, `PM25_MEDIAN`, `O3_MEDIAN`, plus `O3_MEAN`).

---

## 7. Day-type classification

### 7.1 Reference values: WHO 2021

| Pollutant | WHO 2021 guideline | Averaging time |
|---|---|---|
| NO2 | 25 µg/m³ | 24 hours |
| PM2.5 | 15 µg/m³ | 24 hours |
| O3 | 100 µg/m³ | Daily maximum 8-hour mean |

**Why WHO 2021 and not the Québec IQA reference values.** The Québec IQA references (O3 160 µg/m³ in one
hour, NO2 400 µg/m³ in one hour, PM2.5 35 µg/m³ over 3 moving hours) are designed for **real-time hourly
alerts**. They do not match a daily value, and almost no day would exceed them. The WHO guidelines are
defined on daily time steps and are based on health evidence, which fits a model that classifies days.

### 7.2 Index and classes

* `WHO_INDEX` = 100 × the highest of the three ratios *daily value / guideline* (100 = exactly at the
  guideline). It is not the official Québec IQA, which uses a different scale.
* `DOMINANT` = pollutant with the highest ratio.
* `TIPO_DIA`:

| Class | Rule | Meaning |
|---|---|---|
| Good | `WHO_INDEX` ≤ 100 | Every available pollutant at or below its guideline |
| Acceptable | 100 < `WHO_INDEX` ≤ 200 | At least one pollutant above, up to twice its guideline |
| Bad | `WHO_INDEX` > 200 | At least one pollutant more than twice its guideline |

The three classes follow the categories of Québec's IQA (*Bon*, *Acceptable*, *Mauvais*), written in English as
Good, Acceptable and Bad.

* `EXCEEDS_WHO` = `TIPO_DIA != "Good"`, a binary target for the model.
* `N_POLLUTANTS` = how many pollutants were available to classify the day (1–3).

The three classes are a project definition, not an official scale.

---

## 8. Review and cleaning (`02_data_review_cleaning.ipynb`)

The guiding rule is **flag first, delete only with a physical justification**. Every action is written to
`rsqa_daily_quality_log.csv`.

### 8.1 Verification of the build (all passed)

* 25 expected columns, 40,635 rows, 12 stations in 9 sectors, 2013-01-01 to 2025-12-31.
* No invalid dates, no duplicated station-day or sector-day, and every row has the station name and
  coordinates.
* The 18-hour rule (and the 18-window rule for O3) holds in every row; no day has more than 24 hours.
* `WHO_INDEX`, `DOMINANT`, `TIPO_DIA`, `EXCEEDS_WHO` and `N_POLLUTANTS` recomputed from the pollutant
  columns match the file in every row.
* No negative values.
* Monthly profiles follow known behaviour (O3 highest in April–July, NO2 highest in December–February),
  which confirms that dates and units are consistent.

### 8.2 Cleaning actions

| Issue | Station-days | Action | Reason |
|---|---|---|---|
| NO2 exactly 0 for all 24 hours (stations 55 and 99) | 6 | NO2 set to `NaN`; day type recomputed (no change) | Urban NO2 never stays at exactly zero for a whole day; the sensor was stuck at its lower limit. PM2.5 and O3 at the same station were normal. |
| Isolated PM2.5 spike (stations 31, 80, 103) | 7 | Kept, `FLAG_PM25_LOCAL_SPIKE = True` | PM2.5 has local sources (traffic, wood burning, fires, fireworks), so a peak at one station is possible, but it cannot be confirmed from daily data. |

**Isolated spikes** were detected with a spatial-consistency rule: a daily value above the pollutant's
99th percentile **and** more than 3 times the network median for the same day (at least 3 reporting
stations). No NO2 or O3 value meets it. The IQR rule was **not** used to delete data: pollution data are
right-skewed, so IQR would mark thousands of real high-pollution days as outliers, and those are the days
the model must learn.

**Network-wide extremes are real events and are kept**, for example 25 June 2023 (network median PM2.5
≈ 124 µg/m³), when wildfire smoke covered Montréal.

### 8.3 Final distribution

| Class | Station-days | Share |
|---|---|---|
| Good | 32,023 | 78.8% |
| Acceptable | 8,012 | 19.7% |
| Bad | 600 | 1.5% |

| Dominant pollutant | Station-days | of which Bad |
|---|---|---|
| O3 | 21,160 | 0 |
| NO2 | 15,054 | 372 |
| PM2.5 | 4,421 | 228 |

| `DATA_SOURCE` | Station-days | Good | Acceptable | Bad |
|---|---|---|---|---|
| `open station` | 32,567 | 80.5% | 18.2% | 1.3% |
| `substitute` | 4,694 | 77.1% | 21.0% | 1.9% |
| `predecessor` | 3,374 | 64.8% | 32.3% | 3.0% |

* The share of "Good" days moves from about 66–81% in 2013–2018 to about 80–83% from 2019 onwards. Part of
  the low share in 2013–2015 comes from the predecessors, mainly station 61 (4.2).
* "Bad" days are most frequent in 2025 (network-wide PM2.5 episodes) and in 2013–2015.
* O3 decides the most days but never reaches "Bad"; NO2 decides most "Bad" days, followed by PM2.5.

### 8.4 Coverage notes (no rows removed)

* Five stations cover 2013–2025 (3, 55, 66, 80, 99). With the predecessors, eight sectors start in 2013;
  sector 103 starts in 2016 (4.3). Comparisons across years should use the same stations in every year.
* Missing pollutant values come from sensor downtime, or from a pollutant that a predecessor did not
  measure (4.2). They are **not imputed**.

---

## 9. Data dictionary — `rsqa_daily_clean.csv`

All concentrations in µg/m³.

| # | Column | Description |
|---|---|---|
| 1 | `NUMERO_STATION` | RSQA station number |
| 2 | `STATION_NAME` | Station name (official list) |
| 3 | `LATITUDE` | Station latitude (WGS84) |
| 4 | `LONGITUDE` | Station longitude (WGS84) |
| 5 | `ELEVATION_M` | Station elevation (m) |
| 6 | `SECTOR_STATION` | Number of the open station whose sector the row represents (section 4) |
| 7 | `SECTOR_NAME` | Name of that sector |
| 8 | `DATA_SOURCE` | `open station`, `predecessor` (stations 7, 29, 61) or `substitute` (station 66) |
| 9 | `DATE` | Day (`YYYY-MM-DD`), 01:00 → 24:00 Eastern Standard Time |
| 10 | `YEAR` | Calendar year |
| 11 | `MONTH` | Calendar month |
| 12 | `NO2_MEAN` | NO2 24-hour mean — **classification metric** |
| 13 | `PM25_MEAN` | PM2.5 24-hour mean — **classification metric** |
| 14 | `O3_MDA8` | O3 daily maximum 8-hour mean — **classification metric** |
| 15 | `NO2_MEDIAN` | NO2 daily median |
| 16 | `PM25_MEDIAN` | PM2.5 daily median |
| 17 | `O3_MEAN` | O3 24-hour mean |
| 18 | `O3_MEDIAN` | O3 daily median |
| 19 | `NO2_N_HOURS` | Valid NO2 hours that day (0–24) |
| 20 | `PM25_N_HOURS` | Valid PM2.5 hours that day (0–24) |
| 21 | `O3_N_HOURS` | Valid O3 hours that day (0–24) |
| 22 | `O3_N_8H_WINDOWS` | Valid 8-hour O3 windows ending that day (0–24) |
| 23 | `N_POLLUTANTS` | Pollutants available to classify the day (1–3) |
| 24 | `WHO_INDEX` | 100 × highest *value / WHO guideline* ratio (100 = at the guideline) |
| 25 | `DOMINANT` | Pollutant that sets the index (`NO2`, `PM2.5`, `O3`) |
| 26 | `TIPO_DIA` | `Good`, `Acceptable` or `Bad` |
| 27 | `EXCEEDS_WHO` | `True` if at least one pollutant exceeds its guideline |
| 28 | `FLAG_PM25_LOCAL_SPIKE` | `True` for an isolated PM2.5 peak kept for review |

An empty value in columns 12–18 is not an error: the sensor had fewer than 18 valid hours that day, or
the station does not measure that pollutant (no O3 at station 7, no PM2.5 at station 61).

---

## 10. Notes for the modelling stage

* **Target:** `TIPO_DIA` (3 classes) or `EXCEEDS_WHO` (binary).
* **Leakage:** `WHO_INDEX`, `DOMINANT`, `TIPO_DIA` and `EXCEEDS_WHO` are computed from the pollutant
  columns. If the model predicts the day type from atmospheric variables, the pollutant columns of the
  **same day** must not be inputs.
* **Subset:** all rows for models that accept missing values; `N_POLLUTANTS == 3` when the full vector is
  needed. Excluding `FLAG_PM25_LOCAL_SPIKE` rows is a useful sensitivity test.
* **Imbalance:** "Bad" is 1.5% of the data. Use F1-macro or PR-AUC rather than accuracy, and class
  weights or threshold tuning.
* **Validation:** split by time (earlier years to train, later years to test), not at random, because
  consecutive days are strongly correlated.
* **Sectors:** group by `SECTOR_STATION`. Repeat key results without the predecessor and substitute rows
  (`DATA_SOURCE == "open station"`) as a sensitivity test, in particular for the Saint-Dominique sector
  (station 61) and the Autoroute 13 sector (airport-influenced station 66).
* **Lower resolving power:** sector 103 has data only from 2016, and some sector-years lack a pollutant
  (4.2, 4.3). Report this when presenting their results.
* **Joining weather data:** by `DATE` and `SECTOR_STATION` (one atmospheric file per sector; the Autoroute 13
  file goes with station 66, 2.1 km away, and each predecessor uses its sector's file). The RSQA day is in Eastern
  Standard Time all year; check the day definition of each weather source before joining.

---

## References

* Ville de Montréal. *RSQA – Multi-Polluants (en continu)* [dataset]. Données Québec, CC-BY 4.0.
  https://www.donneesquebec.ca/recherche/dataset/vmtl-rsqa-polluants-gazeux
* Ville de Montréal. *RSQA – Liste des stations* [dataset]. Données Québec.
  https://www.donneesquebec.ca/recherche/dataset/vmtl-rsqa-liste-des-stations
* Ville de Montréal, Service de l'environnement (2024). *Environmental Assessment Report 2023: Air Quality in
  Montréal.* (Future near-road station alongside Autoroute 13; station 66 influenced by air traffic.)
  https://portail-m4s.s3.montreal.ca/pdf/bilan_qualite_air_2023_en_final.pdf
* The Suburban (2026, September 2). *Dorval residents press for answers over shutdown of airport air-quality
  station.* (Removal of station 66 in January 2026 because of airport construction.)
  https://www.thesuburban.com/news/dorval-residents-press-for-answers-over-shutdown-of-airport-air-quality-station/article_5ba243a0-c105-4720-912c-77b442d73a3e.html
* Ville de Montréal. *RSQA – Indice de la qualité de l'air* [dataset]. Données Québec.
  https://www.donneesquebec.ca/recherche/dataset/vmtl-rsqa-indice-qualite-air
* World Health Organization (2021). *WHO global air quality guidelines: particulate matter (PM2.5 and
  PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide.* Geneva: WHO.
  https://www.ncbi.nlm.nih.gov/books/NBK574591/
* Directive 2008/50/EC of the European Parliament and of the Council on ambient air quality and cleaner
  air for Europe (8-hour running-mean convention for O3).
