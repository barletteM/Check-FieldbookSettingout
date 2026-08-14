"""Input reading utilities, including headerless-file support."""
from __future__ import annotations

from pathlib import Path
import pandas as pd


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
