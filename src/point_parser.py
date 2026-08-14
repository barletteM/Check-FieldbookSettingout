"""Point identifier normalisation and station/side parsing."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedPoint:
    station: float | None
    side: str | None


def normalise_point_id(value: object) -> str:
    """Return a forgiving identifier key while retaining meaningful letters/digits."""
    if value is None:
        return ""
    text = re.sub(r"\s+", "", str(value).strip().lower())
    return re.sub(r"[^a-z0-9]", "", text)


def parse_point_id(value: object) -> ParsedPoint:
    text = str(value or "").strip().upper()
    side_match = re.search(r"(?:^|[-_\s])?(LHS|RHS|CL|LEFT|RIGHT|L|R|C)$", text)
    side = None
    if side_match:
        side = {"LHS": "L", "LEFT": "L", "RHS": "R", "RIGHT": "R", "CL": "C"}.get(
            side_match.group(1), side_match.group(1)
        )
    station_match = re.search(r"(?<![A-Z])(\d+(?:\+\d+|\.\d+)?)", text)
    station = None
    if station_match:
        token = station_match.group(1)
        station = float(token.replace("+", ""))
    return ParsedPoint(station=station, side=side)


def is_benchmark(value: object) -> bool:
    return bool(re.match(r"^\s*(BM|TBM|BENCH)", str(value or ""), re.I))
