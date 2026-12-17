#!/usr/bin/env python3
"""
Draws the exceedance maps by zone of influence of each monitoring station.

Maps (PNG and PDF, in this folder):
    exceedance_zones_control_2013_2020   -> share predicted by the models for 2013-2020 (control, the baseline)
    exceedance_zones_ssp245_2041_2060    -> share predicted for 2041-2060, scenario SSP2-4.5
    exceedance_zones_ssp370_2041_2060    -> same, scenario SSP3-7.0
    exceedance_zones_ssp585_2041_2060    -> same, scenario SSP5-8.5

Inputs:
    zones/zonas_influencia_estaciones_medicion.shp (+ .dbf)        zone of influence of each open station
    ../RSQA - liste des stations/limites-administratives-agglomeration-nad83.geojson
    ../Joined data (air quality + atmospheric)/future_exceedance_by_sector.csv
        written by 05_future_projection_full_model.ipynb (one logistic regression per sector,
        battery of synthetic data, mean of 10 realizations)

All four maps show model predictions and share one colour scale (yellow -> orange -> red), so the change
between the control and each scenario is visible. The models predict more Acceptable and Bad days than really
happen (balanced class weights), so the levels are higher than the observed ones; the change against the
control 2013-2020, written in brackets in each scenario label, is the value to interpret.

Only numpy, pandas and matplotlib are needed: the shapefile is read with the small reader below.

Usage:
    python3 make_maps.py
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
ZONES_SHP = HERE / "zones" / "zonas_influencia_estaciones_medicion.shp"
ZONES_DBF = HERE / "zones" / "zonas_influencia_estaciones_medicion.dbf"
BOUNDARIES = REPO / "RSQA - liste des stations" / "limites-administratives-agglomeration-nad83.geojson"
FUTURE = REPO / "Joined data (air quality + atmospheric)" / "future_exceedance_by_sector.csv"

SCENARIOS = {"SSP2-4.5": "ssp245", "SSP3-7.0": "ssp370", "SSP5-8.5": "ssp585"}
CMAP = LinearSegmentedColormap.from_list("yellow_orange_red", ["#FFE94D", "#FF9A1F", "#FF1A1A"])
SCALE = (10.0, 50.0)          # common colour scale for all the zone maps (also figure 12 of notebook 03), % of days
TICKS = list(range(10, 51, 5))
TEXT = "#1F3B2A"

# Label position (offset in degrees) and alignment for each station number
OFFSETS = {3: (0.004, 0.006, "left"), 6: (0.006, -0.004, "left"), 17: (-0.006, 0.0, "right"),
           31: (0.008, -0.002, "left"), 33: (0.0, -0.022, "center"), 55: (-0.006, 0.006, "right"),
           80: (0.006, 0.0, "left"), 99: (0.006, 0.012, "left"), 103: (0.008, -0.006, "left")}


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def read_polygons(path: Path) -> list[list[list[tuple[float, float]]]]:
    """Polygons of an ESRI shapefile (one list of rings per record)."""
    data = path.read_bytes()
    pos, shapes = 100, []
    while pos < len(data):
        _, length = struct.unpack(">ii", data[pos:pos + 8])
        rec = data[pos + 8:pos + 8 + length * 2]
        pos += 8 + length * 2
        n_parts, n_points = struct.unpack("<ii", rec[36:44])
        parts = list(struct.unpack(f"<{n_parts}i", rec[44:44 + 4 * n_parts])) + [n_points]
        start = 44 + 4 * n_parts
        points = [struct.unpack("<dd", rec[start + 16 * i:start + 16 * i + 16]) for i in range(n_points)]
        shapes.append([points[parts[i]:parts[i + 1]] for i in range(n_parts)])
    return shapes


def read_dbf(path: Path) -> list[dict[str, str]]:
    """Attribute table of a dBASE file, as text."""
    data = path.read_bytes()
    n, header_len, record_len = struct.unpack("<IHH", data[4:12])
    fields, pos = [], 32
    while data[pos] != 0x0D:
        fields.append((data[pos:pos + 11].split(b"\0")[0].decode("latin1"), data[pos + 16]))
        pos += 32
    rows = []
    for i in range(n):
        rec, p, row = data[header_len + i * record_len + 1:header_len + (i + 1) * record_len], 0, {}
        for name, size in fields:
            raw = rec[p:p + size]
            p += size
            try:
                row[name] = raw.decode("utf-8").strip()
            except UnicodeDecodeError:
                row[name] = raw.decode("latin1").strip()
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

def draw(values: dict[int, float], labels: dict[int, str], title: str,
         legend: str, out_name: str, zones, rows, boundaries) -> None:
    cmap = CMAP
    norm = Normalize(*SCALE)
    fig, ax = plt.subplots(figsize=(8, 7.6))

    for feature in boundaries["features"]:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polygons:
            for ring in poly:
                a = np.array(ring)
                ax.fill(a[:, 0], a[:, 1], facecolor="#f1f0ec", edgecolor="#d4d2cc", lw=0.4, zorder=1)

    for shape, row in zip(zones, rows):
        sector = int(row["numero_sta"])
        for ring in shape:
            ax.add_patch(Polygon(ring, closed=True, facecolor=cmap(norm(values[sector])), edgecolor="white",
                                 lw=1.6, zorder=2))

    for row in rows:
        sector = int(row["numero_sta"])
        x, y = float(row["longitude"]), float(row["latitude"])
        ax.scatter(x, y, s=34, color="white", edgecolor=TEXT, lw=1.2, zorder=4)
        dx, dy, ha = OFFSETS[sector]
        ax.text(x + dx, y + dy, f"{row['nom']}\n{labels[sector]}", fontsize=8.5, ha=ha, va="center", zorder=5,
                color=TEXT, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#d4d2cc", lw=0.6, alpha=0.92))

    ax.set_aspect(1 / np.cos(np.deg2rad(45.55)))
    ax.axis("off")
    ax.set_xlim(-74.0, -73.46)
    ax.set_ylim(45.39, 45.71)
    ax.set_title(title, fontsize=12, fontweight="bold", color=TEXT)
    cax = fig.add_axes([0.25, 0.08, 0.5, 0.025])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal", ticks=TICKS)
    cb.outline.set_edgecolor("#8a8984")
    cb.set_label(legend, fontsize=9, color="#4A5F50")
    cb.ax.tick_params(labelsize=8.5, colors="#4A5F50")
    for ext in ("png", "pdf"):
        fig.savefig(HERE / f"{out_name}.{ext}", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {out_name}.png / .pdf")


def main() -> None:
    zones = read_polygons(ZONES_SHP)
    rows = read_dbf(ZONES_DBF)
    boundaries = json.loads(BOUNDARIES.read_text(encoding="utf-8"))

    fut = pd.read_csv(FUTURE)
    assert fut["PCT_ABOVE_GUIDELINE"].between(*SCALE).all(), "values outside the common colour scale"

    # Control 2013-2020 (baseline): observed temperatures with the weather of other years, same models
    t = fut[fut["PERIOD"].str.startswith("Control")].set_index("SECTOR_STATION")
    draw(t["PCT_ABOVE_GUIDELINE"].to_dict(),
         {s: f"{r.PCT_ABOVE_GUIDELINE:.0f}% above · {r.PCT_BAD:.1f}% Bad" for s, r in t.iterrows()},
         "Predicted share of days above a WHO guideline · Control 2013–2020",
         "% of days predicted above at least one WHO guideline (same scale, 10–50%, in all the zone maps)",
         "exceedance_zones_control_2013_2020", zones, rows, boundaries)

    # Scenarios 2041-2060
    for scenario, code in SCENARIOS.items():
        t = fut[fut["PERIOD"] == scenario].set_index("SECTOR_STATION")
        draw(t["PCT_ABOVE_GUIDELINE"].to_dict(),
             {s: f"{r.PCT_ABOVE_GUIDELINE:.0f}% above ({r.CHANGE_VS_CONTROL:+.1f}) · {r.PCT_BAD:.1f}% Bad"
              for s, r in t.iterrows()},
             f"Predicted share of days above a WHO guideline · {scenario} · 2041–2060",
             "% of days predicted above at least one WHO guideline (in brackets: change vs control 2013–2020)",
             f"exceedance_zones_{code}_2041_2060", zones, rows, boundaries)


if __name__ == "__main__":
    main()
