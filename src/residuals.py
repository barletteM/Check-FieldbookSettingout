"""Residual and status calculation."""
from __future__ import annotations

import numpy as np
import pandas as pd


def calculate_residuals(matches: pd.DataFrame, position_tolerance_mm=100.0, level_tolerance_mm=10.0,
                        check_mode="Position and level", borderline=True) -> pd.DataFrame:
    result = matches.copy()
    matched = result["design_index"].notna()
    for axis, name in [("northing", "N"), ("easting", "E"), ("elevation", "Z")]:
        result[f"d{name}_m"] = np.where(matched, result[f"survey_{axis}"] - result[f"design_{axis}"], np.nan)
        result[f"d{name}_mm"] = result[f"d{name}_m"] * 1000
    result["horizontal_m"] = np.sqrt(result.dN_m ** 2 + result.dE_m ** 2)
    result["horizontal_mm"] = result.horizontal_m * 1000
    result["position_status"] = np.where(~matched, "UNMATCHED", np.where(result.horizontal_mm <= position_tolerance_mm, "PASS", "FAIL"))
    result["level_status"] = np.where(~matched, "UNMATCHED", np.where(result.dZ_mm.abs() <= level_tolerance_mm, "PASS", "FAIL"))
    if borderline:
        result.loc[matched & (result.horizontal_mm > position_tolerance_mm) & (result.horizontal_mm <= position_tolerance_mm * 1.2), "position_status"] = "BORDERLINE"
        result.loc[matched & (result.dZ_mm.abs() > level_tolerance_mm) & (result.dZ_mm.abs() <= level_tolerance_mm * 2), "level_status"] = "BORDERLINE"
    if check_mode == "Position only":
        ok = result.position_status == "PASS"
    elif check_mode == "Level only":
        ok = result.level_status == "PASS"
    else:
        ok = (result.position_status == "PASS") & (result.level_status == "PASS")
    result["overall_status"] = np.where(~matched, "UNMATCHED", np.where(result.requires_review, "REVIEW", np.where(ok, "PASS", "FAIL")))
    result.loc[matched & ((result.position_status == "BORDERLINE") | (result.level_status == "BORDERLINE")), "overall_status"] = "BORDERLINE"
    return result
