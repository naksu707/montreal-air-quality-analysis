#!/usr/bin/env python3
"""
Builds a battery of synthetic daily atmospheric data for 2041-2060, so that the 21-input model of
03_classification_models.ipynb can be applied to the climate-change temperature projections.

Assumption: constant conditions for the other atmospheric variables. Only maximum and minimum
temperature change (they come from the RMAWGEN synthetic series of each scenario). Rain, sunlight,
humidity, pressure and wind keep the behaviour they had in 2013-2020.

How it works (resampling of whole years):
  * Each future year (2041-2060) receives the rain, sunlight, humidity, pressure and wind of one
    observed year (2013-2020), chosen at random, day by day on the same calendar date and for all
    nine sectors at once. Whole years are copied, so the seasonal cycle, the day-to-day sequence of
    the weather and the differences between sectors are kept. 29 February takes 28 February of the
    source year when the source year is not a leap year.
  * TMAX and TMIN are replaced by the synthetic series of the scenario.
  * The derived variables (wind direction as sine and cosine, rain over 3 and 7 days, pressure change
    and previous-day values) are recomputed on the new series with the same function as
    01_join_air_quality_atmospheric.py.
  * The random choice of years is repeated N_REALIZATIONS times (one realization = one possible
    2041-2060), so the projection can show a range and not a single value.

A control battery is built the same way for 2013-2020: the observed TMAX and TMIN, with the other
variables taken from a different observed year. Comparing the future with this control isolates the
effect of the temperature change, because both batteries mix the variables in the same way.

Inputs:
    ../Atmospheric data (CHIRPS-CHIRTS, NASA POWER)/dataset 2013 - 2020/at_data_<sector>.csv
    ../Climate scenarios/synthetic_series/tmax_gen_<scenario>_2041_2060.csv  (and tmin_gen_...)
    01_join_air_quality_atmospheric.py  (reading, checks and derived variables are reused)

Outputs (in this folder):
    future_battery_2041_2060.csv.gz   -> SCENARIO, REALIZATION, DATE, SECTOR_STATION + model inputs
    control_battery_2013_2020.csv.gz  -> same columns, SCENARIO = "Control 2013-2020"
    battery_year_map.csv              -> which observed year was used for each year and realization

Usage:
    python3 05_build_future_battery.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

SCENARIOS = {"245": "SSP2-4.5", "370": "SSP3-7.0", "585": "SSP5-8.5"}
FUTURE_START, FUTURE_END = 2041, 2060
OBSERVED_YEARS = list(range(2013, 2021))
N_REALIZATIONS = 10
SEED = 2041

# Variables copied from the observed years (everything except temperature)
OTHER_COLUMNS = ["PREC", "ALLSKY_SFC_SW_DWN", "ALLSKY_SFC_UVA", "ALLSKY_SFC_UVB", "ALLSKY_SFC_UV_INDEX",
                 "RH2M", "PS", "WS2M_RANGE", "WD2M", "WS10M_RANGE", "WD10M"]

# Column names of the synthetic series -> sector number
SECTOR_NUMBER = {"Saint-Jean-Baptiste": 3, "Anjou": 6, "Caserne 17": 17, "Saint-Dominique": 31,
                 "Autoroute 13": 33, "Rivière-des-Prairies": 55, "Saint-Joseph": 80,
                 "Sainte-Anne-de-Bellevue": 99, "York/Roberval": 103}

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parent
ATMOSPHERIC_DIR = REPO / "Atmospheric data (CHIRPS-CHIRTS, NASA POWER)" / "dataset 2013 - 2020"
SERIES_DIR = REPO / "Climate scenarios" / "synthetic_series"

# Columns kept in the output (the inputs of the 21-variable model, plus identifiers)
OUTPUT_COLUMNS = ["SCENARIO", "REALIZATION", "DATE", "SECTOR_STATION", "TMAX", "TMIN", "TMAX_LAG1",
                  "PREC", "PREC_3D", "PREC_7D", "ALLSKY_SFC_SW_DWN", "ALLSKY_SFC_UV_INDEX", "RH2M",
                  "RH2M_LAG1", "PS", "PS_CHANGE_24H", "WS2M_RANGE", "WS10M_RANGE", "WS10M_RANGE_LAG1",
                  "WD10M_SIN", "WD10M_COS", "SEASON", "DAY_OF_WEEK", "IS_WEEKEND"]


def load_join_module():
    """Imports 01_join_air_quality_atmospheric.py, so the battery uses the same checks and formulas."""
    spec = importlib.util.spec_from_file_location("join01", SCRIPT_DIR / "01_join_air_quality_atmospheric.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_synthetic(code: str) -> pd.DataFrame:
    """Reads the tmax and tmin synthetic series of one scenario: one row per sector and day."""
    parts = []
    for var in ("tmax", "tmin"):
        wide = pd.read_csv(SERIES_DIR / f"{var}_gen_{code}_{FUTURE_START}_{FUTURE_END}.csv")
        long = wide.melt("fecha", var_name="SECTOR_NAME", value_name=var.upper())
        parts.append(long)
    syn = parts[0].merge(parts[1], on=["fecha", "SECTOR_NAME"], validate="one_to_one")
    syn["DATE"] = pd.to_datetime(syn["fecha"])
    syn["SECTOR_STATION"] = syn["SECTOR_NAME"].map(SECTOR_NUMBER)
    assert syn["SECTOR_STATION"].notna().all(), "a sector of the synthetic series is not in SECTOR_NUMBER"
    assert (syn["TMAX"] >= syn["TMIN"]).all(), f"scenario {code}: TMAX below TMIN"
    days = pd.date_range(f"{FUTURE_START}-01-01", f"{FUTURE_END}-12-31", freq="D")
    assert syn["DATE"].nunique() == len(days), f"scenario {code}: missing days"
    return syn[["DATE", "SECTOR_STATION", "TMAX", "TMIN"]]


def source_dates(target: pd.Series, source_year: pd.Series) -> pd.Series:
    """Same month and day in the source year; 29 February -> 28 February if the source is not a leap year."""
    day = target.dt.day.where(~((target.dt.month == 2) & (target.dt.day == 29) &
                                ~pd.Series([pd.Timestamp(y, 1, 1).is_leap_year for y in source_year],
                                           index=target.index)), 28)
    return pd.to_datetime(dict(year=source_year, month=target.dt.month, day=day))


def assemble(temps: pd.DataFrame, year_map: dict[int, int], observed: pd.DataFrame, join01) -> pd.DataFrame:
    """Temperature of `temps` + other variables of the observed year given by year_map, then derived variables."""
    out = temps.copy()
    out["SOURCE_DATE"] = source_dates(out["DATE"], out["DATE"].dt.year.map(year_map))
    other = observed[["DATE", "SECTOR_STATION", *OTHER_COLUMNS]].rename(columns={"DATE": "SOURCE_DATE"})
    out = out.merge(other, on=["SOURCE_DATE", "SECTOR_STATION"], how="left", validate="many_to_one")
    assert out[OTHER_COLUMNS].notna().all().all(), "a source date was not found in the observed data"
    out = join01.add_derived_variables(out.drop(columns="SOURCE_DATE"))
    out = join01.add_calendar_variables(out)
    return out


def main() -> None:
    join01 = load_join_module()
    observed = join01.load_atmospheric(ATMOSPHERIC_DIR)          # checked, 9 sectors x 2,922 days
    print(f"Observed atmospheric data: {len(observed):,} rows, "
          f"{observed['DATE'].min():%Y-%m-%d} to {observed['DATE'].max():%Y-%m-%d}")

    rng = np.random.default_rng(SEED)
    future_years = list(range(FUTURE_START, FUTURE_END + 1))
    synthetic = {code: load_synthetic(code) for code in SCENARIOS}
    obs_temps = observed[["DATE", "SECTOR_STATION", "TMAX", "TMIN"]]

    future_parts, control_parts, map_rows = [], [], []
    for r in range(1, N_REALIZATIONS + 1):
        # Future: any observed year; control: any observed year except the same one
        fut_map = {y: int(rng.choice(OBSERVED_YEARS)) for y in future_years}
        ctl_map = {y: int(rng.choice([o for o in OBSERVED_YEARS if o != y])) for y in OBSERVED_YEARS}
        map_rows += [{"REALIZATION": r, "BATTERY": "future", "YEAR": y, "SOURCE_YEAR": s} for y, s in fut_map.items()]
        map_rows += [{"REALIZATION": r, "BATTERY": "control", "YEAR": y, "SOURCE_YEAR": s} for y, s in ctl_map.items()]

        # The same choice of years is used for the three scenarios, so they differ only in temperature
        for code, name in SCENARIOS.items():
            part = assemble(synthetic[code], fut_map, observed, join01)
            future_parts.append(part.assign(SCENARIO=name, REALIZATION=r))
        part = assemble(obs_temps, ctl_map, observed, join01)
        control_parts.append(part.assign(SCENARIO="Control 2013-2020", REALIZATION=r))
        print(f"Realization {r}/{N_REALIZATIONS} done")

    future = pd.concat(future_parts, ignore_index=True)[OUTPUT_COLUMNS]
    control = pd.concat(control_parts, ignore_index=True)[OUTPUT_COLUMNS]

    # The first days of each series have no 3- or 7-day rain or previous day: they are dropped
    for name, frame in (("future", future), ("control", control)):
        before = len(frame)
        frame.dropna(inplace=True)
        print(f"{name}: dropped {before - len(frame):,} first-day rows without lag or rolling values")

    future.to_csv(SCRIPT_DIR / "future_battery_2041_2060.csv.gz", index=False, float_format="%.3f",
                  date_format="%Y-%m-%d")
    control.to_csv(SCRIPT_DIR / "control_battery_2013_2020.csv.gz", index=False, float_format="%.3f",
                   date_format="%Y-%m-%d")
    pd.DataFrame(map_rows).to_csv(SCRIPT_DIR / "battery_year_map.csv", index=False)

    print("\n--- SUMMARY ---")
    print(f"Future battery: {len(future):,} rows ({len(SCENARIOS)} scenarios x {N_REALIZATIONS} realizations "
          f"x 9 sectors x {FUTURE_END - FUTURE_START + 1} years)")
    print(f"Control battery: {len(control):,} rows ({N_REALIZATIONS} realizations x 9 sectors x 8 years)")
    print(future.groupby("SCENARIO")[["TMAX", "TMIN", "RH2M", "WS10M_RANGE"]].mean().round(2).to_string())
    print("Saved: future_battery_2041_2060.csv.gz, control_battery_2013_2020.csv.gz, battery_year_map.csv")


if __name__ == "__main__":
    main()
