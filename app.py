"""Survey Residual Comparison App entry point."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
import streamlit as st

st.set_page_config(page_title="Survey Residual Comparison", layout="wide")
st.title("Survey Residual Comparison App")
st.write("Use the **Comparison** page to upload surveyed and design files, approve matches, and export an auditable report.")
st.info("Residuals are always calculated as Surveyed − Design. Coordinates are never adjusted to make a point pass.")
