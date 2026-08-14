"""Column detection and mapping helpers."""
from __future__ import annotations

import re
import pandas as pd

ALIASES = {
    "point_id": ["point", "pointid", "point_id", "name", "id", "p", "station"],
    "northing": ["northing", "north", "n", "y"],
    "easting": ["easting", "east", "e", "x"],
    "elevation": ["elevation", "height", "level", "z", "rl"],
    "chainage": ["chainage", "station", "ch"],
    "side": ["side", "offsetside"],
    "code": ["code", "feature", "description", "desc"],
}


def _key(name: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def detect_mapping(frame: pd.DataFrame) -> dict[str, object | None]:
    mapping: dict[str, object | None] = {key: None for key in ALIASES}
    for field, aliases in ALIASES.items():
        for col in frame.columns:
            if _key(col) in aliases:
                mapping[field] = col
                break
    # Reasonable fallback for headerless data: ID,N,E,Z,[...] convention.
    if len(frame.columns) >= 4:
        for field, index in [("point_id", 0), ("northing", 1), ("easting", 2), ("elevation", 3)]:
            if mapping[field] is None:
                mapping[field] = frame.columns[index]
    return mapping


def mapping_options(frame: pd.DataFrame) -> list[object]:
    return [None, *frame.columns.tolist()]
