from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
from io import BytesIO
from src.data_cleaner import clean_dataset
from src.file_reader import likely_has_header
from src.matcher import build_matches
from src.residuals import calculate_residuals
from src.quality_checks import coordinate_warnings
from src.excel_report import create_excel_report

M = {"point_id":"Point","northing":"Northing","easting":"Easting","elevation":"Elevation","chainage":None,"side":None,"code":None}
def frame(rows): return pd.DataFrame(rows, columns=["Point","Northing","Easting","Elevation"])
def cleaned(rows, source="x"): return clean_dataset(frame(rows), M, source)[0]

def test_case_insensitive_and_formatting_exact_match():
    s=cleaned([["NSX 420 R", 1,2,3]]); d=cleaned([["nsx-420r",1,2,3]])
    assert build_matches(s,d).iloc[0].match_method == "Exact ID"

def test_duplicate_survey_observations_are_all_compared_to_the_same_design_point():
    s=cleaned([["nsx-280l",1000.01,2000.02,50.005],["nsx-280l",1000.01,2010.03,50.02]])
    d=cleaned([["nsx-280l",1000,2000,50],["nsx-280r",1000,2010,50]])
    out=build_matches(s,d,.5)
    assert out.design_point_id.tolist() == ["nsx-280l", "nsx-280l"]
    assert out.match_method.tolist() == ["Exact ID", "Exact ID"]
    assert "Repeated surveyed observation" in out.iloc[1].notes

def test_benchmark_remains_unmatched():
    s=cleaned([["BM105",1000,2000,50]]); d=cleaned([["road-1",1000.01,2000.01,50]])
    assert build_matches(s,d,.5).iloc[0].match_method == "Unmatched"

def test_residuals_and_absolute_level_tolerance():
    s=cleaned([["A",10.0,20.0,30.0]]); d=cleaned([["a",9.98,20.03,30.015]])
    r=calculate_residuals(build_matches(s,d), 100, 10).iloc[0]
    assert round(r.dN_mm,1) == 20.0 and round(r.dE_mm,1) == -30.0 and round(r.dZ_mm,1) == -15.0
    assert r.level_status == "BORDERLINE"

def test_negative_and_tolerances():
    s=cleaned([["A",0,0,0]]); d=cleaned([["A",.2,.2,.02]])
    r=calculate_residuals(build_matches(s,d), 100, 10, borderline=False).iloc[0]
    assert r.dN_mm == -200 and r.position_status == "FAIL" and r.level_status == "FAIL"

def test_invalid_numeric_records_are_retained_separately():
    valid, invalid, _ = clean_dataset(frame([["A","x",1,2]]), M, "s")
    assert valid.empty and "Invalid or blank northing" in invalid.iloc[0].invalid_reason

def test_header_detection_keeps_headerless_survey_first_observation():
    survey = BytesIO(b"BM105,-3999.954,57098.869,1628.408,,,,,\nBM105,-3999.958,57098.886,1628.403,,,,,\n")
    survey.name = "survey.csv"
    assert not likely_has_header(survey)

def test_header_detection_recognises_coordinate_labels():
    design = BytesIO(b"Point,Northing,Easting,Elevation\nBM105,-3999.96,57098.88,1628.415\n")
    design.name = "design.csv"
    assert likely_has_header(design)

def test_swapped_and_inverted_warnings():
    d=cleaned([["A",100,200,1],["B",110,210,1]])
    swapped=cleaned([["A",200,100,1],["B",210,110,1]])
    inverted=cleaned([["A",-100,-200,1],["B",-110,-210,1]])
    assert any("swapped" in x for x in coordinate_warnings(swapped,d))
    assert any("inverted" in x for x in coordinate_warnings(inverted,d))

def test_excel_export_has_required_sheets():
    s=cleaned([["A",1,2,3]]); d=cleaned([["A",1,2,3]])
    results=calculate_residuals(build_matches(s,d))
    blob, _=create_excel_report({}, {"position_tolerance_mm":100,"level_tolerance_mm":10,"nearest_distance_m":.5},results,s,d,pd.DataFrame(),{})
    from openpyxl import load_workbook
    import io
    wb=load_workbook(io.BytesIO(blob))
    assert {"Summary","Residuals","Matching Review","Surveyed Raw","Design Raw","Unmatched Surveyed","Unused Design","Invalid Records"} <= set(wb.sheetnames)
