"""Input reading utilities, including headerless-file support."""
from __future__ import annotations

from pathlib import Path
import pandas as pd


# The short, normalised labels used in typical coordinate exports.  A first
# row containing one of these is highly likely to be a header; a point name
# followed by numeric values is not.
HEADER_LABELS = {
    "point", "pointid", "point_id", "name", "id", "p", "station",
    "northing", "north", "n", "y", "easting", "east", "e", "x",
    "elevation", "height", "level", "z", "rl", "chainage", "side",
    "code", "feature", "description", "desc",
}


def likely_has_header(uploaded_file, sheet_name: str | int = 0) -> bool:
    """Detect whether the first row looks like labels instead of point data.

    Survey exports are frequently headerless.  This deliberately uses a
    conservative test: it selects a header only when recognised field labels
    are present, so a row such as ``BM105,-3999.954,...`` remains data.
    """
    name = getattr(uploaded_file, "name", str(uploaded_file))
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        first_row = pd.read_csv(uploaded_file, header=None, nrows=1)
    elif suffix in {".xlsx", ".xls"}:
        first_row = pd.read_excel(uploaded_file, sheet_name=sheet_name, header=None, nrows=1)
    else:
        raise ValueError("Unsupported file type. Please use CSV, XLSX, or XLS.")
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    labels = {str(value).strip().lower().replace(" ", "").replace("-", "") for value in first_row.iloc[0].tolist()}
    return bool(labels & HEADER_LABELS)


def workbook_sheets(uploaded_file) -> list[str]:
    name = getattr(uploaded_file, "name", str(uploaded_file))
    if Path(name).suffix.lower() in {".xlsx", ".xls"}:
        return pd.ExcelFile(uploaded_file).sheet_names
    return ["Data"]


def read_input(uploaded_file, sheet_name: str | int = 0, has_header: bool = True) -> pd.DataFrame:
    name = getattr(uploaded_file, "name", str(uploaded_file))
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(uploaded_file, header=0 if has_header else None)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(uploaded_file, sheet_name=sheet_name, header=0 if has_header else None)
    raise ValueError("Unsupported file type. Please use CSV, XLSX, or XLS.")
