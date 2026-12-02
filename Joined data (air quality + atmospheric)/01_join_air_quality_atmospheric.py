#!/usr/bin/env python3
"""
Joins the daily air-quality data (RSQA) with the daily atmospheric variables (CHIRPS/CHIRTS and NASA POWER)
for 2013-2020, the period in which both sources exist.

Inputs:
    ../RSQA - Multi-Polluants (en continu)/rsqa_daily_clean.csv
        Clean daily air quality, one row per station and day (output of 02_data_review_cleaning.ipynb).
    ../Atmospheric data (CHIRPS-CHIRTS, NASA POWER)/dataset 2013 - 2020/at_data_<sector>.csv
        One file per sector, one row per day.

Outputs (in this folder):
    air_quality_atmospheric_daily.csv  -> joined dataset, one row per sector and day (2013-2020)
    join_report.csv                    -> rows per sector before and after the join

Main decisions (see README.md in this folder):
  * Join key: SECTOR_STATION + DATE. Each atmospheric file describes one of the nine sectors, so it is
    joined to every row of that sector: the open station, its predecessor (stations 7, 29 and 61) and
    the substitute of the Autoroute 13 sector (station 66).
  * Period: 2013-01-01 to 2020-12-31. CHIRPS/CHIRTS data for 2021-2025 will not be published until
    2027, so the air-quality rows from 2021 onwards are not part of the joined dataset.
  * Inner join with checks: the script stops if an air-quality row in 2013-2020 has no atmospheric day,
    so no row is lost silently.
  * The atmospheric values are not modified. They are read as published and checked (valid dates,
    no duplicated days, no missing values, TMAX >= TMIN).

Usage:
    python3 01_join_air_quality_atmospheric.py
    python3 01_join_air_quality_atmospheric.py --air-quality "path/rsqa_daily_clean.csv" --atmospheric-dir "path/dataset 2013 - 2020"
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

START, END = "2013-01-01", "2020-12-31"

# Atmospheric file -> sector (number of the open station that defines the sector)
SECTOR_FILES = {
    "at_data_saint_jean.csv": 3,         # Saint-Jean-Baptiste
    "at_data_anjou.csv": 6,              # Anjou (also predecessor station 7, Chénier)
    "at_data_caserne.csv": 17,           # Caserne 17 (also predecessor station 29, Parc Pilon)
    "at_data_saint_dominique.csv": 31,   # Saint-Dominique (also predecessor station 61, Maisonneuve)
    "at_data_autoroute13.csv": 33,       # Autoroute 13 (data from substitute station 66)
    "at_data_riviere.csv": 55,           # Rivière-des-Prairies
    "at_data_saint_joseph.csv": 80,      # Saint-Joseph
    "at_data_sainte_anne.csv": 99,       # Sainte-Anne-de-Bellevue
    "at_data_sainte_york.csv": 103,      # York/Roberval
}

ATMOSPHERIC_COLUMNS = [
    "TMAX", "TMIN", "PREC",                                                   # CHIRTS / CHIRPS
    "ALLSKY_SFC_SW_DWN", "ALLSKY_SFC_UVA", "ALLSKY_SFC_UVB", "ALLSKY_SFC_UV_INDEX",  # NASA POWER
    "RH2M", "PS", "WS2M_RANGE", "WD2M", "WS10M_RANGE", "WD10M",
]

AIR_QUALITY_FILE = Path("RSQA - Multi-Polluants (en continu)") / "rsqa_daily_clean.csv"
ATMOSPHERIC_DIR = Path("Atmospheric data (CHIRPS-CHIRTS, NASA POWER)") / "dataset 2013 - 2020"
OUTPUT_NAME = "air_quality_atmospheric_daily.csv"
REPORT_NAME = "join_report.csv"


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def find_path(given: Path | None, relative: Path, script_dir: Path) -> Path:
    """Returns the given path, or looks for the relative path next to the script and in the repository."""
    if given is not None:
        return given
    for base in (script_dir.parent, script_dir, Path.cwd(), Path.cwd().parent):
        if (base / relative).exists():
            return base / relative
    raise FileNotFoundError(f"Not found: {relative}. Give the path with the command-line options.")


def load_air_quality(path: Path) -> pd.DataFrame:
    """Reads the clean daily air-quality data and keeps 2013-2020."""
    aq = pd.read_csv(path, parse_dates=["DATE"])
    aq = aq[(aq["DATE"] >= START) & (aq["DATE"] <= END)].copy()
    assert not aq.duplicated(["SECTOR_STATION", "DATE"]).any(), "duplicated sector-day in the air-quality data"
    return aq


def load_atmospheric(folder: Path) -> pd.DataFrame:
    """Reads the nine atmospheric files, checks them and stacks them with their sector number."""
    frames = []
    expected_days = pd.date_range(START, END, freq="D")
    for name, sector in SECTOR_FILES.items():
        path = folder / name
        if not path.exists():
            raise FileNotFoundError(f"Missing atmospheric file: {path}")
        at = pd.read_csv(path, encoding="utf-8-sig")
        at.columns = [c.strip() for c in at.columns]
        at["DATE"] = pd.to_datetime(at["date"], format="%d/%m/%y", errors="raise")  # dd/mm/yy

        missing_cols = set(ATMOSPHERIC_COLUMNS) - set(at.columns)
        assert not missing_cols, f"{name}: missing columns {sorted(missing_cols)}"
        assert not at["DATE"].duplicated().any(), f"{name}: duplicated days"
        assert at[ATMOSPHERIC_COLUMNS].notna().all().all(), f"{name}: missing values"
        assert (at["TMAX"] >= at["TMIN"]).all(), f"{name}: TMAX below TMIN"
        missing_days = expected_days.difference(at["DATE"])
        assert missing_days.empty, f"{name}: {len(missing_days)} days missing"

        at = at[at["DATE"].between(START, END)]
        frames.append(at[["DATE", *ATMOSPHERIC_COLUMNS]].assign(SECTOR_STATION=sector, ATMOSPHERIC_FILE=name))
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Main program
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--air-quality", type=Path, default=None, help="rsqa_daily_clean.csv")
    parser.add_argument("--atmospheric-dir", type=Path, default=None, help="Folder with the at_data_*.csv files")
    parser.add_argument("--output-dir", type=Path, default=None, help="Output folder (default: this script's folder)")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    output_dir = args.output_dir or script_dir

    aq = load_air_quality(find_path(args.air_quality, AIR_QUALITY_FILE, script_dir))
    at = load_atmospheric(find_path(args.atmospheric_dir, ATMOSPHERIC_DIR, script_dir))
    print(f"Air quality 2013-2020: {len(aq):,} rows | Atmospheric: {len(at):,} rows "
          f"({at['SECTOR_STATION'].nunique()} sectors x {at['DATE'].nunique():,} days)")

    joined = aq.merge(at, on=["SECTOR_STATION", "DATE"], how="left", validate="one_to_one")
    unmatched = joined["ATMOSPHERIC_FILE"].isna()
    assert not unmatched.any(), f"{unmatched.sum()} air-quality rows without atmospheric data"

    # Report: rows per sector and data source
    report = (joined.groupby(["SECTOR_STATION", "SECTOR_NAME", "ATMOSPHERIC_FILE", "NUMERO_STATION", "DATA_SOURCE"])
                    .agg(rows=("DATE", "size"), first_date=("DATE", "min"), last_date=("DATE", "max"))
                    .reset_index())
    atm_days = at.groupby("SECTOR_STATION").size().rename("atmospheric_days")
    report = report.merge(atm_days, on="SECTOR_STATION")

    output_dir.mkdir(parents=True, exist_ok=True)
    joined = joined.drop(columns="ATMOSPHERIC_FILE").sort_values(["SECTOR_STATION", "DATE"]).reset_index(drop=True)
    joined.to_csv(output_dir / OUTPUT_NAME, index=False, float_format="%.4f", date_format="%Y-%m-%d")
    report.to_csv(output_dir / REPORT_NAME, index=False, date_format="%Y-%m-%d")

    print("\n--- SUMMARY ---")
    print(f"Rows (sector-day): {len(joined):,} | Columns: {joined.shape[1]} | "
          f"{joined['DATE'].min():%Y-%m-%d} to {joined['DATE'].max():%Y-%m-%d}")
    print(report[["SECTOR_STATION", "SECTOR_NAME", "NUMERO_STATION", "DATA_SOURCE", "rows"]].to_string(index=False))
    print("\nTIPO_DIA:\n" + joined["TIPO_DIA"].value_counts().to_string())
    print(f"\nSaved: {output_dir / OUTPUT_NAME}\nReport: {output_dir / REPORT_NAME}")


if __name__ == "__main__":
    main()
