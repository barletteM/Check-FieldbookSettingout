# Survey Residual Comparison App

A local Streamlit tool for comparing surveyed coordinates with design data. It calculates Surveyed − Design residuals, preserves questionable data for audit, requires review for nearest-position matches, and creates an Excel report.

## Windows setup

1. Install Python 3.11 or newer and tick **Add Python to PATH**.
2. Open PowerShell in this folder and run `python -m pip install -r requirements.txt`.
3. Run `streamlit run app.py`, or double-click `run_app.bat`.
4. Open the shown local URL. Upload one surveyed file and one design file, select sheets/header options, confirm mapping, then run the comparison.

The files may be CSV, XLSX, or XLS. Headerless files are supported: uncheck the header option and map the displayed columns. The sample Nile Street files demonstrate duplicate `nsx-280l` data, a probable `nsx-280r` code typo, invalid numeric data, and an unmatched `BM105`.

## Matching and safety

Matching tries normalised exact IDs, then station/side, then a nearest unused non-benchmark point within the configured distance. Repeated surveyed observations with the same exact point ID are each retained and independently compared to that same design point. Nearest matches are marked **Requires review**; approve, edit, or clear them in the matching table. Coordinates are not changed automatically. Optional swap/invert controls require an explicit user action.

Pass checks use horizontal displacement and absolute level residual. Invalid rows and duplicates are retained, not discarded. Local history stores metadata only; uploaded source data is not saved.

## Tests

Run `python -m pytest -q`. The tests cover exact/case-insensitive matches, duplicate left/right typo handling, benchmark safety, signed residuals, absolute level tolerance, invalid data, coordinate warnings, and Excel export.

## Build a Windows executable

From this folder:

```powershell
python -m pip install pyinstaller
pyinstaller --noconfirm --onedir --name SurveyResidualComparison app.py
```

For the Streamlit interface, the most reliable distribution is the generated `dist\SurveyResidualComparison` directory plus this project’s `pages`, `src`, and `sample_data` folders. Launch it with `python -m streamlit run app.py`; alternatively package a small launcher that calls Streamlit. Test the resulting folder on a clean Windows machine before deployment.
