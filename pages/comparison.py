from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
import streamlit as st
from src.file_reader import read_input, workbook_sheets, likely_has_header
from src.column_mapper import detect_mapping, mapping_options
from src.data_cleaner import clean_dataset
from src.matcher import build_matches, apply_overrides
from src.residuals import calculate_residuals
from src.quality_checks import coordinate_warnings
from src.excel_report import create_excel_report
from src.charts import residual_charts
from src.database import save_history

st.set_page_config(page_title="Comparison", layout="wide")
st.title("New comparison")
project = {}
with st.expander("Project information", expanded=True):
    cols = st.columns(3)
    for i, label in enumerate(["Project name", "Road or street name", "Client", "Survey date", "Surveyed by", "Checked by", "Report reference"]): project[label.lower().replace(" ", "_")] = cols[i % 3].text_input(label)
    project["notes"] = st.text_area("Notes")
left, right = st.columns(2)
with left: survey_file = st.file_uploader("Upload Surveyed Data", type=["csv", "xlsx", "xls"])
with right: design_file = st.file_uploader("Upload Design Data", type=["csv", "xlsx", "xls"])
if not (survey_file and design_file): st.stop()

def select_file(file, label):
    sheets = workbook_sheets(file); sheet = st.selectbox(f"{label} sheet", sheets, key=label)
    headers = st.checkbox(
        f"{label} file has a header row",
        value=likely_has_header(file, sheet),
        key=f"header_{label}",
        help="Detected automatically. Change this only if the preview shows the first record missing or labels treated as data.",
    )
    return read_input(file, sheet, headers)
try:
    raw_s = select_file(survey_file, "Surveyed")
    raw_d = select_file(design_file, "Design")
    if raw_s.empty or raw_d.empty: st.error("One of the uploaded files is empty."); st.stop()
except Exception as error: st.error(f"Unable to read file: {error}"); st.stop()

def choose_mapping(raw, label):
    initial = detect_mapping(raw); opts = mapping_options(raw)
    with st.expander(f"Confirm {label} column mapping", expanded=True):
        mapping = {}
        for field in ["point_id", "northing", "easting", "elevation", "chainage", "side", "code"]:
            default = opts.index(initial[field]) if initial[field] in opts else 0
            mapping[field] = st.selectbox(field.replace("_", " ").title(), opts, index=default, key=f"{label}_{field}")
        st.dataframe(raw.head(10), use_container_width=True)
    return mapping
map_s, map_d = choose_mapping(raw_s, "Surveyed"), choose_mapping(raw_d, "Design")
col1, col2, col3 = st.columns(3)
with col1: pos_tol = st.number_input("Horizontal position tolerance (mm)", 0.0, value=100.0)
with col2: level_tol = st.number_input("Level tolerance (mm)", 0.0, value=10.0)
with col3: near_mm = st.number_input("Nearest matching distance (mm)", 0.0, value=500.0)
c1, c2, c3 = st.columns(3)
with c1: invert_s = st.checkbox("Multiply surveyed Easting and Northing by −1")
with c2: invert_d = st.checkbox("Multiply design Easting and Northing by −1")
with c3: swap_s = st.checkbox("Swap surveyed Easting and Northing"); swap_d = st.checkbox("Swap design Easting and Northing")
mode = st.radio("Tolerance check", ["Position and level", "Position only", "Level only"], horizontal=True)
if not st.button("Run comparison", type="primary"): st.stop()
try:
    survey, inv_s, dup_s = clean_dataset(raw_s, map_s, "Surveyed", {"invert":invert_s,"swap":swap_s})
    design, inv_d, dup_d = clean_dataset(raw_d, map_d, "Design", {"invert":invert_d,"swap":swap_d})
except ValueError as error: st.error(str(error)); st.stop()
invalid = pd.concat([inv_s, inv_d], ignore_index=True)
for warning in coordinate_warnings(survey, design): st.warning(warning)
if len(dup_s) or len(dup_d): st.warning(f"Duplicate IDs retained: {len(dup_s)} surveyed, {len(dup_d)} design. Nearest matching can resolve them.")
matches = build_matches(survey, design, near_mm / 1000)
st.subheader("Matching review")
st.caption("Nearest matches require approval. Change the design index or clear it to override; final calculations use this table.")
review = matches[["survey_index","survey_point_id","design_index","design_point_id","match_method","requires_review","notes"]].copy()
review["approved"] = ~review.requires_review
edited = st.data_editor(review, disabled=["survey_index", "survey_point_id", "design_point_id", "match_method", "requires_review", "notes"], use_container_width=True)
matches = apply_overrides(matches, design, edited)
results = calculate_residuals(matches, pos_tol, level_tol, mode)
st.subheader("Results")
filters = st.multiselect("Filter results", ["All","Pass","Position failures","Level failures","Both failures","Unmatched","Possible code errors"], default=["All"])
view = results
if "All" not in filters:
    masks=[]
    if "Pass" in filters: masks.append(view.overall_status == "PASS")
    if "Position failures" in filters: masks.append(view.position_status == "FAIL")
    if "Level failures" in filters: masks.append(view.level_status == "FAIL")
    if "Both failures" in filters: masks.append((view.position_status == "FAIL") & (view.level_status == "FAIL"))
    if "Unmatched" in filters: masks.append(view.overall_status == "UNMATCHED")
    if "Possible code errors" in filters: masks.append(view.notes.str.contains("typo", case=False, na=False))
    if masks:
        combined=masks[0]
        for mask in masks[1:]: combined |= mask
        view=view[combined]
st.dataframe(view, use_container_width=True, hide_index=True)
matched = results[results.design_index.notna()]
metrics = {"Matched":len(matched), "Exact":int((results.match_method=="Exact ID").sum()), "Nearest":int((results.match_method=="Nearest-position match").sum()), "Unmatched":int(results.design_index.isna().sum()), "Invalid":len(invalid), "Position pass %": round(100*(matched.position_status=="PASS").mean(),1) if len(matched) else 0, "Level pass %":round(100*(matched.level_status=="PASS").mean(),1) if len(matched) else 0, "Overall pass %":round(100*(matched.overall_status=="PASS").mean(),1) if len(matched) else 0}
st.subheader("Summary dashboard"); st.dataframe(pd.DataFrame([metrics]), use_container_width=True, hide_index=True)
for chart in residual_charts(results, pos_tol, level_tol): st.plotly_chart(chart, use_container_width=True)
settings={"position_tolerance_mm":pos_tol,"level_tolerance_mm":level_tol,"nearest_distance_m":near_mm/1000}
excel, stats = create_excel_report(project, settings, results, survey, design, invalid, {"survey":survey_file.name,"design":design_file.name})
st.download_button("Download complete Excel report", excel, "survey_residual_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
st.download_button("Download residuals CSV", results.to_csv(index=False).encode(), "residuals.csv", "text/csv")
st.download_button("Download unmatched-points CSV", results[results.design_index.isna()].to_csv(index=False).encode(), "unmatched_surveyed.csv", "text/csv")
if st.button("Save comparison to local history"):
    save_history(project, survey_file.name, design_file.name, settings, stats, "survey_residual_report.xlsx")
    st.success("Comparison metadata saved. Uploaded source contents were not saved.")
