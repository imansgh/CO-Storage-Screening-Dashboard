"""Streamlit dashboard for CO₂ Storage Screening.

Two modes:
  1. Single Formation — interactive input form, dynamic recalculation,
     gauge/radar/waterfall/spider/tornado charts, calculation trace,
     PDF/Excel/JSON download.
  2. Portfolio Comparison — upload or manual entry of multiple formations,
     ranking chart, suitability matrix, batch download.

Run with:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

# Make the src package importable when running from the project root.
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from cssd.models.enums import (  # noqa: E402
    CaprockQuality,
    ReservoirType,
    StructuralSetting,
)
from cssd.models.formation import FormationData  # noqa: E402
from cssd.reports.excel_report import build_excel  # noqa: E402
from cssd.reports.json_report import build_json  # noqa: E402
from cssd.reports.pdf_report import build_pdf  # noqa: E402
from cssd.services.batch import run_batch_assessment  # noqa: E402
from cssd.services.pipeline import run_assessment  # noqa: E402
from cssd.visualizations import (  # noqa: E402
    gauge_chart,
    radar_chart,
    ranking_bar_chart,
    spider_chart,
    suitability_matrix_chart,
    tornado_chart,
    waterfall_chart,
)

st.set_page_config(
    page_title="CO₂ Storage Screening Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
st.sidebar.title("CO₂ Storage Screening")
st.sidebar.caption("Preliminary screening tool for geological CO₂ storage opportunities.")
mode = st.sidebar.radio("Mode", ["Single Formation", "Portfolio Comparison"])
st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Methodology**: Based on ISO 27914, IPCC SRCCS, NETL Best Practices.  \n"
    "**Disclaimer**: Screening tool only — not a reservoir simulation."
)


# ── Helper ────────────────────────────────────────────────────────────────────
def _opt_float(
    val: float | None,
    label: str,
    min_v: float,
    max_v: float,
    step: float,
    fmt: str = "%.2f",
) -> float | None:
    enable = st.checkbox(f"Provide {label}", value=val is not None, key=f"chk_{label}")
    if enable:
        return st.number_input(
            label,
            min_value=min_v,
            max_value=max_v,
            value=float(val or (min_v + max_v) / 2),
            step=step,
            format=fmt,
            key=f"inp_{label}",
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# MODE 1: SINGLE FORMATION
# ─────────────────────────────────────────────────────────────────────────────
if mode == "Single Formation":
    st.title("Single Formation Screening")

    with st.form("formation_form"):
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Formation Identity")
            fid = st.text_input("Formation ID", value="FORM-001", max_chars=64)
            fname = st.text_input(
                "Formation Name", value="Deep Saline Aquifer Alpha", max_chars=128
            )

            st.subheader("Depth & Thermodynamics")
            depth = st.number_input(
                "Depth (m)", min_value=100.0, max_value=8000.0, value=1800.0, step=50.0
            )
            pressure = st.number_input(
                "Pressure (MPa)", min_value=0.5, max_value=150.0, value=18.5, step=0.5
            )
            temperature = st.number_input(
                "Temperature (°C)", min_value=10.0, max_value=250.0, value=65.0, step=1.0
            )

            st.subheader("Reservoir Quality")
            porosity = st.slider(
                "Porosity (fraction)", min_value=0.01, max_value=0.50, value=0.18, step=0.01
            )
            permeability = st.number_input(
                "Permeability (mD)", min_value=0.1, max_value=5000.0, value=50.0, step=1.0
            )
            net_thickness = st.number_input(
                "Net Thickness (m)", min_value=1.0, max_value=1000.0, value=80.0, step=5.0
            )
            salinity = st.number_input(
                "Salinity (g/L)", min_value=0.0, max_value=350.0, value=150.0, step=5.0
            )

        with col2:
            st.subheader("Containment")
            caprock_quality = st.selectbox(
                "Caprock Quality",
                options=[q.value for q in CaprockQuality],
                index=1,
            )
            caprock_thickness = st.number_input(
                "Caprock Thickness (m)", min_value=1.0, max_value=1000.0, value=60.0, step=5.0
            )

            st.subheader("Geological Classification")
            reservoir_type = st.selectbox(
                "Reservoir Type",
                options=[r.value for r in ReservoirType],
                index=0,
            )
            structural_setting = st.selectbox(
                "Structural Setting",
                options=[s.value for s in StructuralSetting],
                index=0,
            )

            st.subheader("Risk Indicators")
            fault_distance = st.number_input(
                "Distance to Faults (km)", min_value=0.1, max_value=100.0, value=5.0, step=0.5
            )
            well_density = st.number_input(
                "Legacy Well Density (wells/km²)",
                min_value=0.0,
                max_value=10.0,
                value=0.05,
                step=0.01,
                format="%.3f",
            )

            st.subheader("Data Notes")
            notes = st.text_area("Data Quality Notes", value="", max_chars=500)

        submitted = st.form_submit_button(
            "Run Assessment", type="primary", use_container_width=True
        )

    if submitted:
        try:
            formation = FormationData(
                formation_id=fid,
                name=fname,
                depth_m=depth,
                pressure_mpa=pressure,
                temperature_c=temperature,
                porosity=porosity,
                permeability_md=permeability,
                net_thickness_m=net_thickness,
                salinity_g_per_l=salinity,
                caprock_quality=CaprockQuality(caprock_quality),
                caprock_thickness_m=caprock_thickness,
                reservoir_type=ReservoirType(reservoir_type),
                structural_setting=StructuralSetting(structural_setting),
                distance_to_faults_km=fault_distance,
                legacy_well_density_per_km2=well_density,
                data_quality_notes=notes,
            )
            result = run_assessment(formation)
            st.session_state["last_result"] = result
            st.session_state["last_formation"] = formation
        except Exception as e:
            st.error(f"Assessment failed: {e}")

    if "last_result" in st.session_state:
        r = st.session_state["last_result"]
        formation_obj = st.session_state["last_formation"]

        # ── Score summary banner ──────────────────────────────────────────────
        cat_colours = {
            "Excellent": "green",
            "Good": "green",
            "Moderate": "orange",
            "Marginal": "orange",
            "Unsuitable": "red",
        }
        colour = cat_colours.get(r.category.value, "gray")
        st.markdown(
            f"### :{colour}[{r.category.value}] — {r.recommendation.value}  "
            f"&nbsp; Score: **{r.adjusted_score:.1f} / 100**"
        )
        st.caption(r.explanation)

        if r.hard_stops_triggered:
            st.error(f"Hard stops triggered: {', '.join(r.hard_stops_triggered)}")

        # ── Charts ────────────────────────────────────────────────────────────
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["Gauge", "Radar", "Waterfall", "Spider", "Tornado"])
        with tab1:
            st.plotly_chart(gauge_chart(r), use_container_width=True)
        with tab2:
            st.plotly_chart(radar_chart(r), use_container_width=True)
        with tab3:
            st.plotly_chart(waterfall_chart(r), use_container_width=True)
        with tab4:
            st.plotly_chart(spider_chart(r), use_container_width=True)
        with tab5:
            st.plotly_chart(tornado_chart(formation_obj, r), use_container_width=True)

        # ── Component scores table ────────────────────────────────────────────
        st.subheader("Component Scores")
        col_c, col_i, col_cont = st.columns(3)
        with col_c:
            st.metric("Storage Capacity", f"{r.capacity.composite:.1f}")
        with col_i:
            st.metric("Injectivity", f"{r.injectivity.composite:.1f}")
        with col_cont:
            st.metric("Containment Security", f"{r.containment.composite:.1f}")

        if r.dominant_limiting_factors:
            st.warning(f"Dominant limiting factors: {', '.join(r.dominant_limiting_factors)}")

        # ── Required actions ─────────────────────────────────────────────────
        with st.expander("Required Actions", expanded=True):
            for action in r.required_actions:
                st.write(f"→ {action}")
            if r.caution_notes:
                st.markdown("**Caution:**")
                for note in r.caution_notes:
                    st.caption(f"⚑ {note}")

        # ── Calculation trace ─────────────────────────────────────────────────
        with st.expander("Calculation Trace (full audit log)", expanded=False):
            for line in r.calculation_trace:
                if line.startswith("==="):
                    st.markdown(f"**{line}**")
                else:
                    st.caption(line)

        # ── Downloads ─────────────────────────────────────────────────────────
        st.subheader("Downloads")
        dl_col1, dl_col2, dl_col3 = st.columns(3)
        with dl_col1:
            st.download_button(
                "⬇ Download JSON",
                data=build_json(r),
                file_name=f"{r.formation_id}_report.json",
                mime="application/json",
            )
        with dl_col2:
            st.download_button(
                "⬇ Download Excel",
                data=build_excel([r]),
                file_name=f"{r.formation_id}_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        with dl_col3:
            st.download_button(
                "⬇ Download PDF",
                data=build_pdf(r),
                file_name=f"{r.formation_id}_report.pdf",
                mime="application/pdf",
            )


# ─────────────────────────────────────────────────────────────────────────────
# MODE 2: PORTFOLIO COMPARISON
# ─────────────────────────────────────────────────────────────────────────────
else:
    st.title("Portfolio Comparison")
    st.info("Upload a JSON array of formation definitions, or use the example portfolio below.")

    example = [
        {
            "formation_id": "SALINE-001",
            "name": "Deep Saline Aquifer Alpha",
            "depth_m": 1800,
            "pressure_mpa": 18.5,
            "temperature_c": 65,
            "porosity": 0.18,
            "permeability_md": 50,
            "net_thickness_m": 80,
            "salinity_g_per_l": 150,
            "caprock_quality": "good",
            "caprock_thickness_m": 60,
            "reservoir_type": "saline_aquifer",
            "structural_setting": "anticline",
            "distance_to_faults_km": 5.0,
            "legacy_well_density_per_km2": 0.05,
        },
        {
            "formation_id": "DEPL-GAS-001",
            "name": "Depleted Gas Field Beta",
            "depth_m": 2400,
            "pressure_mpa": 22.0,
            "temperature_c": 80,
            "porosity": 0.15,
            "permeability_md": 120,
            "net_thickness_m": 50,
            "salinity_g_per_l": 80,
            "caprock_quality": "excellent",
            "caprock_thickness_m": 120,
            "reservoir_type": "depleted_gas_field",
            "structural_setting": "structural_trap",
            "distance_to_faults_km": 2.5,
            "legacy_well_density_per_km2": 0.15,
        },
        {
            "formation_id": "SHALLOW-001",
            "name": "Shallow Marginal Formation",
            "depth_m": 600,
            "pressure_mpa": 6.5,
            "temperature_c": 28,
            "porosity": 0.06,
            "permeability_md": 3.0,
            "net_thickness_m": 15,
            "salinity_g_per_l": 30,
            "caprock_quality": "poor",
            "caprock_thickness_m": 8,
            "reservoir_type": "saline_aquifer",
            "structural_setting": "open_aquifer",
            "distance_to_faults_km": 0.3,
            "legacy_well_density_per_km2": 0.8,
        },
    ]

    uploaded = st.file_uploader("Upload portfolio JSON", type="json")

    if uploaded is not None:
        try:
            raw_data = json.load(uploaded)
        except Exception as e:
            st.error(f"Failed to parse JSON: {e}")
            raw_data = []
    else:
        if st.button("Load example portfolio"):
            st.session_state["portfolio_data"] = example
        raw_data = st.session_state.get("portfolio_data", example)

    if raw_data:
        try:
            formations = [FormationData(**d) for d in raw_data]
            results = run_batch_assessment(formations)
            st.session_state["portfolio_results"] = results
        except Exception as e:
            st.error(f"Portfolio assessment failed: {e}")

    if "portfolio_results" in st.session_state:
        results = st.session_state["portfolio_results"]

        st.subheader(f"Portfolio results — {len(results)} formations")

        # Summary table
        import pandas as pd

        df = pd.DataFrame(
            [
                {
                    "Rank": i + 1,
                    "Formation": r.formation_name,
                    "Score": round(r.adjusted_score, 1),
                    "Category": r.category.value,
                    "Recommendation": r.recommendation.value,
                    "Confidence": str(r.confidence_level),
                }
                for i, r in enumerate(results)
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Charts
        tab1, tab2 = st.tabs(["Ranking Chart", "Suitability Matrix"])
        with tab1:
            st.plotly_chart(ranking_bar_chart(results), use_container_width=True)
        with tab2:
            st.plotly_chart(suitability_matrix_chart(results), use_container_width=True)

        # Downloads
        st.subheader("Downloads")
        dl1, dl2 = st.columns(2)
        with dl1:
            excel_bytes = build_excel(results)
            st.download_button(
                "⬇ Download Portfolio Excel",
                data=excel_bytes,
                file_name="co2_portfolio_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        with dl2:
            json_bytes = json.dumps(
                [json.loads(build_json(r)) for r in results],
                indent=2,
            ).encode("utf-8")
            st.download_button(
                "⬇ Download Portfolio JSON",
                data=json_bytes,
                file_name="co2_portfolio_report.json",
                mime="application/json",
            )
