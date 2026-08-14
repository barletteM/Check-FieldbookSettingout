"""Auditable, professionally formatted Excel export."""
from __future__ import annotations
from datetime import datetime
from io import BytesIO
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

FILLS = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "REVIEW": "FFEB9C", "UNMATCHED": "D9E1F2", "BORDERLINE": "FCE4D6", "INVALID DATA": "F4CCCC"}

def _sheet_from_frame(wb, name, frame):
    ws = wb.create_sheet(name)
    if frame is None: frame = pd.DataFrame()
    ws.append(list(frame.columns))
    for row in frame.itertuples(index=False, name=None): ws.append(list(row))
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]: cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="1F4E78"); cell.alignment = Alignment(wrap_text=True)
    for col in range(1, ws.max_column + 1):
        values = [str(ws.cell(r, col).value or "") for r in range(1, min(ws.max_row, 100) + 1)]
        ws.column_dimensions[get_column_letter(col)].width = min(max(max(map(len, values), default=10) + 2, 12), 32)
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.print_title_rows = "1:1"
    return ws

def create_excel_report(project, settings, results, surveyed_raw, design_raw, invalid, filename_info):
    wb = Workbook(); summary = wb.active; summary.title = "Summary"
    summary["A1"] = "Survey Residual Comparison Report"; summary["A1"].font = Font(bold=True, size=16, color="FFFFFF"); summary["A1"].fill = PatternFill("solid", fgColor="1F4E78"); summary.merge_cells("A1:D1")
    lines = [("Generated", datetime.now().strftime("%Y-%m-%d %H:%M")), ("Survey file", filename_info.get("survey", "")), ("Design file", filename_info.get("design", "")), ("Residual convention", "Surveyed − Design")]
    lines += [(key.replace("_", " ").title(), value) for key, value in project.items() if value]
    lines += [("Position tolerance (mm)", settings["position_tolerance_mm"]), ("Level tolerance (mm)", settings["level_tolerance_mm"]), ("Nearest match distance (m)", settings["nearest_distance_m"])]
    matched = results[results.design_index.notna()]
    stats = {"Total surveyed records": len(results), "Total design records": len(design_raw), "Matched points": len(matched), "Exact ID matches": int((results.match_method == "Exact ID").sum()), "Nearest-position matches": int((results.match_method == "Nearest-position match").sum()), "Unmatched surveyed": int(results.design_index.isna().sum()), "Unused design": len(design_raw) - len(matched), "Position passes": int((matched.position_status == "PASS").sum()), "Position failures": int((matched.position_status == "FAIL").sum()), "Level passes": int((matched.level_status == "PASS").sum()), "Level failures": int((matched.level_status == "FAIL").sum())}
    if len(matched): stats.update({"Maximum horizontal residual (mm)": matched.horizontal_mm.max(), "Mean horizontal residual (mm)": matched.horizontal_mm.mean(), "RMSE horizontal residual (mm)": (matched.horizontal_mm.pow(2).mean()) ** .5, "Maximum absolute level residual (mm)": matched.dZ_mm.abs().max(), "Mean signed level residual (mm)": matched.dZ_mm.mean(), "Mean absolute level residual (mm)": matched.dZ_mm.abs().mean(), "RMSE level residual (mm)": (matched.dZ_mm.pow(2).mean()) ** .5})
    lines += list(stats.items())
    for row in lines: summary.append(row)
    summary.column_dimensions["A"].width = 35; summary.column_dimensions["B"].width = 70
    summary["A5"] = "Project information and statistics"; summary["A5"].font = Font(bold=True)
    residuals = results.copy()
    # Use explicit fields and unit-labelled headers for readable audit output.
    display = residuals.rename(columns={"survey_source_row":"Survey source row", "survey_point_id":"Surveyed point ID", "design_point_id":"Matched design point ID", "match_method":"Match method", "survey_northing":"Surveyed Northing (m)", "design_northing":"Design Northing (m)", "dN_mm":"dN (mm)", "survey_easting":"Surveyed Easting (m)", "design_easting":"Design Easting (m)", "dE_mm":"dE (mm)", "horizontal_mm":"Horizontal residual (mm)", "survey_elevation":"Surveyed elevation (m)", "design_elevation":"Design elevation (m)", "dZ_mm":"dZ (mm)", "position_status":"Position status", "level_status":"Level status", "overall_status":"Overall status", "notes":"Notes"})
    wanted = [c for c in ["Survey source row","Surveyed point ID","Matched design point ID","Match method","Surveyed Northing (m)","Design Northing (m)","dN (mm)","Surveyed Easting (m)","Design Easting (m)","dE (mm)","Horizontal residual (mm)","Surveyed elevation (m)","Design elevation (m)","dZ (mm)","Position status","Level status","Overall status","Notes"] if c in display]
    residual_ws = _sheet_from_frame(wb, "Residuals", display[wanted])
    status_column = wanted.index("Overall status") + 1
    for row in range(2, residual_ws.max_row + 1):
        colour = FILLS.get(residual_ws.cell(row, status_column).value)
        if colour:
            for cell in residual_ws[row]: cell.fill = PatternFill("solid", fgColor=colour)
    _sheet_from_frame(wb, "Matching Review", results[["survey_index","survey_point_id","design_index","design_point_id","match_method","requires_review","notes"]])
    _sheet_from_frame(wb, "Surveyed Raw", surveyed_raw)
    _sheet_from_frame(wb, "Design Raw", design_raw)
    _sheet_from_frame(wb, "Unmatched Surveyed", display[display["Matched design point ID"] == ""][wanted])
    used = set(results.design_index.dropna().astype(int)); _sheet_from_frame(wb, "Unused Design", design_raw.loc[~design_raw.index.isin(used)])
    _sheet_from_frame(wb, "Invalid Records", invalid)
    output = BytesIO(); wb.save(output); return output.getvalue(), stats
