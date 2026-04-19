import os
import matplotlib
matplotlib.use("Agg", force=True)
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.interpolate import Rbf
from scipy.ndimage import zoom

from data_processor import TemperatureDataProcessor

V_MIN = -5
V_MAX = 25
GRID_SIZE = 1000
DIFF_GRID_SIZE = 600

IMAGE_DIR = 'data/heatmaps'
os.makedirs(IMAGE_DIR, exist_ok=True)

# Bounds
LON_MIN, LON_MAX = -25, 45
LAT_MIN, LAT_MAX = 34, 72

processor = TemperatureDataProcessor()
data = processor.get_heatmap_data()
processor.close()

LAND_MASK = np.load('data/europe_land_mask.npy')


def generate_and_save_heatmaps():
    for YEAR in range(1950, 2021):
        output_path = os.path.join(IMAGE_DIR, f"heatmap_{YEAR}.png")

        if os.path.exists(output_path):
            continue

        df = pd.DataFrame(data[YEAR])

        df = df[
            (df['latitude'] >= LAT_MIN) & (df['latitude'] <= LAT_MAX) &
            (df['longitude'] >= LON_MIN) & (df['longitude'] <= LON_MAX)
        ]

        df = df[df['temperature_avg'].notnull()]

        df['latitude'] = df['latitude'].round(1)
        df['longitude'] = df['longitude'].round(1)
        df = df.drop_duplicates(subset=['latitude', 'longitude'])

        lats = df['latitude'].values
        lons = df['longitude'].values
        temps = df['temperature_avg'].values

        grid_lon, grid_lat = np.meshgrid(
            np.linspace(LON_MIN, LON_MAX, GRID_SIZE),
            np.linspace(LAT_MIN, LAT_MAX, GRID_SIZE)
        )

        rbf = Rbf(lons, lats, temps, function='linear')
        grid_temp = rbf(grid_lon, grid_lat)

        grid_temp = np.where(LAND_MASK, grid_temp, np.nan)

        fig, ax = plt.subplots(figsize=(10, 10), dpi=100)
        ax.axis('off')

        ax.imshow(
            grid_temp,
            cmap='RdYlBu_r',
            origin='lower',
            extent=(LON_MIN, LON_MAX, LAT_MIN, LAT_MAX),
            interpolation='bilinear',
            vmin=V_MIN,
            vmax=V_MAX
        )

        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

        fig.savefig(
            output_path,
            dpi=100,
            bbox_inches='tight',
            pad_inches=0,
            transparent=True
        )

        plt.close(fig)



def generate_temperature_difference_heatmap(year1: int, year2: int, output_path: str, legend_output_path: str = None):
    """
    ΔT = temperature_avg(year2) - temperature_avg(year1)
    """

    g1 = data.get(year1)
    g2 = data.get(year2)

    if g1 is None:
        raise ValueError(f"We don't have any data for {year1}.")
    if g2 is None:
        raise ValueError(f"We don't have any data for {year2}.")

    map1 = {row["id"]: row for row in g1}
    map2 = {row["id"]: row for row in g2}

    common_ids = set(map1.keys()) & set(map2.keys())

    if not common_ids:
        raise ValueError("No common stations for given years")

    rows = []

    for sid in common_ids:
        r1 = map1[sid]
        r2 = map2[sid]

        t1 = r1.get("temperature_avg")
        t2 = r2.get("temperature_avg")

        if t1 is None or t2 is None:
            continue

        rows.append({
            "latitude": float(r1["latitude"]),
            "longitude": float(r1["longitude"]),
            "delta": float(t2) - float(t1)
        })

    if not rows:
        raise ValueError("No valid stations to compute difference")

    df = pd.DataFrame(rows)

    df = df[
        (df['latitude'] >= LAT_MIN) & (df['latitude'] <= LAT_MAX) &
        (df['longitude'] >= LON_MIN) & (df['longitude'] <= LON_MAX)
    ]

    df['latitude'] = df['latitude'].round(1)
    df['longitude'] = df['longitude'].round(1)
    df = df.drop_duplicates(subset=['latitude', 'longitude'])

    lats = df['latitude'].values
    lons = df['longitude'].values
    deltas = df['delta'].values

    absmax = float(np.max(np.abs(deltas)))
    if absmax == 0:
        absmax = 1e-6

    vmin, vmax = -absmax, absmax

    norm = TwoSlopeNorm(vmin=-absmax, vcenter=0.0, vmax=absmax)
    cmap = plt.get_cmap("RdBu_r")

    if legend_output_path:
        fig2 = plt.figure(figsize=(16, 2.8), dpi=220, facecolor="none")
        ax2 = fig2.add_axes([0.02, 0.35, 0.96, 0.45])
        sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])

        cbar = fig2.colorbar(sm, cax=ax2, orientation="horizontal")
        cbar.set_label("Δ Temperature (°C)", fontsize=30, labelpad=6)
        cbar.set_ticks([-absmax, 0.0, absmax])
        cbar.ax.tick_params(axis='x', labelsize=30, pad=2)

        fig2.savefig(
            legend_output_path,
            dpi=220,
            bbox_inches="tight",
            pad_inches=0.25,
            transparent=True
        )
        plt.close(fig2)

    grid_lon, grid_lat = np.meshgrid(
        np.linspace(LON_MIN, LON_MAX, DIFF_GRID_SIZE),
        np.linspace(LAT_MIN, LAT_MAX, DIFF_GRID_SIZE)
    )

    rbf = Rbf(lons, lats, deltas, function='linear')
    grid_delta = rbf(grid_lon, grid_lat)

    land_mask = np.load('data/europe_land_mask.npy')

    # если размеры не совпали — ресайзим маску до размера grid_delta
    if land_mask.shape != grid_delta.shape:
        land_mask = zoom(
            land_mask.astype(float),
            (grid_delta.shape[0] / land_mask.shape[0],
             grid_delta.shape[1] / land_mask.shape[1]),
            order=0  # nearest neighbor (важно для boolean mask)
        ) >= 0.5

    grid_delta = np.where(land_mask, grid_delta, np.nan)
    # grid_delta = np.where(LAND_MASK, grid_delta, np.nan)

    fig, ax = plt.subplots(figsize=(10, 10), dpi=100)
    ax.axis('off')

    ax.imshow(
        grid_delta,
        cmap='RdBu_r',
        origin='lower',
        extent=(LON_MIN, LON_MAX, LAT_MIN, LAT_MAX),
        interpolation='bilinear',
        vmin=vmin,
        vmax=vmax
    )

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

    fig.savefig(
        output_path,
        dpi=100,
        bbox_inches='tight',
        pad_inches=0,
        transparent=True
    )

    plt.close(fig)