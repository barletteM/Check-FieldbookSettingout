from pathlib import Path
import sys, json
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
import streamlit as st
from src.database import history
st.title("Comparison history")
records = history()
if not records: st.info("No saved comparisons yet.")
else:
    st.dataframe(pd.DataFrame(records, columns=["ID","Comparison date","Project information","Survey file","Design file","Report filename"]), use_container_width=True, hide_index=True)
    st.caption("History records metadata only. Exported reports are downloaded when created and are not retained by the app.")
