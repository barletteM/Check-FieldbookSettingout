"""Cleaning, validation and coordinate transformations."""
from __future__ import annotations

import pandas as pd
from .point_parser import normalise_point_id

REQUIRED = ["point_id", "northing", "easting", "elevation"]


def clean_dataset(raw: pd.DataFrame, mapping: dict, source_name: str, transform: dict | None = None):
    missing = [field for field in REQUIRED if mapping.get(field) is None]
    if missing:
        raise ValueError("Missing required mapping: " + ", ".join(missing))
    out = pd.DataFrame(index=raw.index)
    out["source_row"] = raw.index + 2
    out["original_point_id"] = raw[mapping["point_id"]].astype("string").fillna("").str.strip()
    out["point_key"] = out["original_point_id"].map(normalise_point_id)
    for field in ["northing", "easting", "elevation"]:
        out[field] = pd.to_numeric(raw[mapping[field]], errors="coerce")
    for field in ["chainage", "side", "code"]:
        col = mapping.get(field)
        out[field] = raw[col].astype("string").fillna("").str.strip() if col is not None else ""
    out["source"] = source_name
    transform = transform or {}
    if transform.get("swap"):
        out[["northing", "easting"]] = out[["easting", "northing"]]
    if transform.get("invert"):
        out["northing"] *= -1
        out["easting"] *= -1
    reasons = []
    for _, row in out.iterrows():
        issues = []
        if not row.point_key:
            issues.append("Blank point ID")
        for field in ["northing", "easting", "elevation"]:
            if pd.isna(row[field]):
                issues.append(f"Invalid or blank {field}")
        reasons.append("; ".join(issues))
    out["invalid_reason"] = reasons
    valid = out[out.invalid_reason == ""].copy()
    invalid = out[out.invalid_reason != ""].copy()
    duplicates = valid[valid.point_key.duplicated(keep=False)].copy()
    return valid, invalid, duplicates
