"""Conservative staged matching. Nearest matches are always review items."""
from __future__ import annotations

import numpy as np
import pandas as pd
from .point_parser import parse_point_id, is_benchmark


def build_matches(survey: pd.DataFrame, design: pd.DataFrame, nearest_distance_m: float = 0.5) -> pd.DataFrame:
    """Match every surveyed observation while retaining repeated point observations.

    An exact point ID is allowed to reuse the same design point: two shots on
    point A are two independent residuals against design point A.  The
    ``available`` pool is deliberately only consumed by non-exact matching,
    where a one-to-one provisional allocation is important.
    """
    available = set(design.index)
    rows = []
    design_by_key: dict[str, list[int]] = {}
    for idx, row in design.iterrows(): design_by_key.setdefault(row.point_key, []).append(idx)
    for si, s in survey.iterrows():
        choice, method, note = None, "Unmatched", ""
        # Exact IDs deliberately do not filter by ``available``. Repeated
        # field observations of the same point must all be compared, rather
        # than leaving every observation after the first unmatched.
        exact = design_by_key.get(s.point_key, [])
        if exact:
            choice, method = exact[0], "Exact ID"
            if sum(survey.point_key == s.point_key) > 1:
                note = "Repeated surveyed observation; compared to the same design point"
        else:
            parsed = parse_point_id(s.original_point_id)
            station = [i for i in available if parse_point_id(design.at[i, "original_point_id"]).station == parsed.station and parse_point_id(design.at[i, "original_point_id"]).side == parsed.side and parsed.station is not None]
            if len(station) == 1:
                choice, method, note = station[0], "Station and side", "Formatting-normalised station/side match"
            # Never nearest-match benchmarks; use non-benchmark points only.
            elif not is_benchmark(s.original_point_id) and available:
                candidates = [i for i in available if not is_benchmark(design.at[i, "original_point_id"])]
                if candidates:
                    distances = {i: float(np.hypot(s.northing - design.at[i, "northing"], s.easting - design.at[i, "easting"])) for i in candidates}
                    nearest = min(distances, key=distances.get)
                    if distances[nearest] <= nearest_distance_m:
                        choice, method = nearest, "Nearest-position match"
                        note = f"Probable point-code typo; requires review ({distances[nearest]:.3f} m)"
        # Retain an exact design point for repeated observations; all other
        # automatic matches remain one-to-one unless manually overridden.
        if choice is not None and method != "Exact ID":
            available.remove(choice)
        d = design.loc[choice] if choice is not None else None
        rows.append({"survey_index": si, "design_index": choice, "survey_source_row": s.source_row,
            "survey_point_id": s.original_point_id, "design_point_id": d.original_point_id if d is not None else "",
            "match_method": method, "notes": note, "requires_review": method == "Nearest-position match",
            **{f"survey_{f}": s[f] for f in ["northing", "easting", "elevation"]},
            **{f"design_{f}": d[f] if d is not None else np.nan for f in ["northing", "easting", "elevation"]}})
    return pd.DataFrame(rows)


def apply_overrides(matches: pd.DataFrame, design: pd.DataFrame, overrides: pd.DataFrame) -> pd.DataFrame:
    """Apply UI choices: selected design index (blank means unmatched) and approved flag."""
    result = matches.copy()
    for _, change in overrides.iterrows():
        mask = result.survey_index == change["survey_index"]
        selected = change.get("design_index")
        if pd.isna(selected) or selected == "":
            result.loc[mask, "design_index"] = np.nan
            result.loc[mask, "design_point_id"] = ""
            result.loc[mask, "match_method"] = "Unmatched"
        elif selected in design.index:
            d = design.loc[selected]
            result.loc[mask, "design_index"] = selected
            result.loc[mask, "design_point_id"] = d.original_point_id
            for field in ["northing", "easting", "elevation"]: result.loc[mask, f"design_{field}"] = d[field]
            result.loc[mask, "match_method"] = "Manual override"
        result.loc[mask, "requires_review"] = not bool(change.get("approved", False))
    return result
