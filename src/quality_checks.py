"""Non-destructive warnings about likely coordinate-system mistakes."""
from __future__ import annotations

import numpy as np
import pandas as pd


def coordinate_warnings(survey: pd.DataFrame, design: pd.DataFrame) -> list[str]:
    common = survey.merge(design, on="point_key", suffixes=("_s", "_d"))
    if len(common) < 2: return []
    def median_distance(n_s, e_s): return np.median(np.hypot(common[n_s] - common.northing_d, common[e_s] - common.easting_d))
    normal = median_distance("northing_s", "easting_s")
    swapped = median_distance("easting_s", "northing_s")
    inverted = np.median(np.hypot(-common.northing_s - common.northing_d, -common.easting_s - common.easting_d))
    messages = []
    if normal > 100 and swapped < normal * 0.1: messages.append("Coordinates may be swapped: swapping would greatly reduce matched differences. No change was applied.")
    if normal > 100 and inverted < normal * 0.1: messages.append("Coordinate signs may be inverted: inverting would greatly reduce matched differences. No change was applied.")
    if normal > 1000: messages.append("Matched coordinates differ greatly; verify coordinate systems, mapping and units.")
    return messages
