"""Plotly chart constructors."""
import plotly.express as px
import plotly.graph_objects as go

def residual_charts(results, position_tolerance, level_tolerance):
    matched = results[results.design_index.notna()].copy()
    x = matched.survey_point_id
    h = px.bar(matched, x=x, y="horizontal_mm", color="overall_status", title="Horizontal residual by point", hover_data=["design_point_id", "notes"])
    h.add_hline(y=position_tolerance, line_dash="dash", line_color="red")
    z = px.bar(matched, x=x, y="dZ_mm", color="overall_status", title="Level residual by point", hover_data=["design_point_id", "notes"])
    z.add_hline(y=level_tolerance, line_dash="dash", line_color="red"); z.add_hline(y=-level_tolerance, line_dash="dash", line_color="red")
    scatter = px.scatter(matched, x="dE_mm", y="dN_mm", color="overall_status", hover_data=["survey_point_id", "design_point_id", "notes"], title="dN versus dE (mm)")
    vectors = go.Figure()
    for _, r in matched.iterrows(): vectors.add_annotation(x=r.design_easting, y=r.design_northing, ax=r.survey_easting, ay=r.survey_northing, xref="x", yref="y", axref="x", ayref="y", arrowhead=2, text=r.survey_point_id)
    vectors.update_layout(title="Residual vectors (design to surveyed)", xaxis_title="Easting (m)", yaxis_title="Northing (m)")
    counts = px.histogram(results, x="overall_status", color="overall_status", title="Pass/fail count")
    return h, z, scatter, vectors, counts
