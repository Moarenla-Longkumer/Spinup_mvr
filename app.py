import streamlit as st
import pandas as pd
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
SUMMARY_XLSX = APP_DIR / "multi_site_qa_qc_summary_20260723_030930.xlsx"

st.set_page_config(layout="wide")
st.title("DayCent Spinup QA/QC Dashboard")


@st.cache_data
def load_summary_xlsx(path_str: str):
    return pd.read_excel(path_str)


def resolve_path(path_str) -> Path:
    """Resolve inventory paths relative to this app folder when needed."""
    p = Path(str(path_str or "").strip())
    if not str(p):
        return p
    if p.is_absolute():
        return p
    return (APP_DIR / p).resolve()


inv_path = APP_DIR / "qaqc_spinup_inventory.csv"
if not inv_path.exists():
    st.error("Missing qaqc_spinup_inventory.csv. Run inventory step first.")
    st.stop()

df = pd.read_csv(inv_path).fillna("")
sites = sorted(df["site"].tolist())

site = st.selectbox("Select site", sites)

view = df[df["site"] == site].copy()
row = view.iloc[0]

st.subheader(f"Site: {site}")
st.write({
    "SOMSC": row["somsc_result"],
    "Biomass": row["biomass_result"],
    "N2O": row["n2o_result"],
    "Biomass livec plots": int(row["biomass_livec_plot_count"]) if str(row["biomass_livec_plot_count"]).isdigit() else row["biomass_livec_plot_count"],
    "LIS plots": int(row["lis_plot_count"]) if str(row.get("lis_plot_count", "")).isdigit() else row.get("lis_plot_count", 0),
    "N2O summary plots": int(row["n2o_summary_plot_count"]) if str(row["n2o_summary_plot_count"]).isdigit() else row["n2o_summary_plot_count"],
})


def show_img(path_str, label):
    p = resolve_path(path_str)
    if p.exists():
        st.image(str(p), caption=label, use_container_width=True)
    else:
        st.info(f"{label}: not found")


def parse_path_list(value) -> list[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    return [p.strip() for p in str(value).split(";") if p.strip()]


def lis_plot_paths_for_site(site_name: str, row_data) -> list[Path]:
    """Prefer inventory lis_pngs; fall back to assets/<site>/lis_plots/*.png."""
    paths = []
    for raw in parse_path_list(row_data.get("lis_pngs", "")):
        p = resolve_path(raw)
        if p.is_file():
            paths.append(p)
    if paths:
        return paths

    folder = APP_DIR / "assets" / site_name / "lis_plots"
    if folder.is_dir():
        return sorted(folder.glob("*.png"))
    return []


tab_summary, tab1, tab2, tab3, tab_lis = st.tabs(
    ["QA/QC Summary", "SOMSC", "Biomass", "N2O", "LIS plots"]
)

with tab_summary:
    if not SUMMARY_XLSX.exists():
        st.warning(f"Summary file not found: {SUMMARY_XLSX.name}")
    else:
        summary_df = load_summary_xlsx(str(SUMMARY_XLSX))
        site_row = summary_df[summary_df["Site name"].astype(str) == site]
        if site_row.empty:
            st.info(f"No row in {SUMMARY_XLSX.name} for site '{site}'.")
        else:
            sr = site_row.iloc[0]
            step_cols = [
                "Copy common",
                "Extract obs",
                "Spinup sch",
                "Treatment sch",
                "Weather",
                "GEE",
                "DayCent run",
            ]
            st.markdown("**Pipeline steps**")
            st.dataframe(
                sr[step_cols].to_frame("Status").T,
                use_container_width=True,
                hide_index=False,
            )
            st.markdown("**Model checks**")
            st.write(
                {
                    "Biomass": sr["Biomass"],
                    "SOMSC": sr["SOMSC"],
                    "N2O": sr["N2O"],
                    "Overall": sr["Overall"],
                }
            )
            if pd.notna(sr.get("Comments")) and str(sr["Comments"]).strip():
                st.markdown("**Comments**")
                st.text(str(sr["Comments"]))
            if pd.notna(sr.get("Full log path")) and str(sr["Full log path"]).strip():
                st.caption(f"Log: `{sr['Full log path']}`")

        with st.expander("All sites (full table)", expanded=False):
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Excel",
                data=SUMMARY_XLSX.read_bytes(),
                file_name=SUMMARY_XLSX.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

with tab1:
    show_img(row["somsc_spinup_png"], "somsc_timeseries_spinup.png")
    show_img(row["somsc_exp_png"], "somsc_timeseries_exp.png")
    show_img(row["somsc_scatter_png"], "observed_vs_modeled_somsc.png")
    somsc_summary = resolve_path(row["somsc_summary"])
    if somsc_summary.exists():
        st.text(somsc_summary.read_text(encoding="utf-8", errors="replace"))

with tab2:
    show_img(row["biomass_scatter_png"], "observed_vs_modeled_biomass.png")
    livec_paths = parse_path_list(row.get("biomass_livec_pngs", ""))
    if livec_paths:
        st.markdown("**Live carbon pool time series (`livec_out`)**")
        for livec_path in livec_paths:
            show_img(livec_path, Path(livec_path).name)
    elif int(row.get("biomass_livec_plot_count") or 0) > 0:
        st.info("Livec plot paths missing from inventory; re-run the dashboard notebook.")
    biomass_summary = resolve_path(row["biomass_summary"])
    if biomass_summary.exists():
        st.text(biomass_summary.read_text(encoding="utf-8", errors="replace"))

with tab3:
    show_img(row["n2o_scatter_png"], "observed_vs_modeled_n2o.png")
    n2o_summary = resolve_path(row["n2o_summary"])
    if n2o_summary.exists():
        st.text(n2o_summary.read_text(encoding="utf-8", errors="replace"))

with tab_lis:
    lis_paths = lis_plot_paths_for_site(site, row)
    if lis_paths:
        st.markdown(f"**DayCent `.lis` time series (`lis_plots`) — {len(lis_paths)} figure(s)**")
        for lis_path in lis_paths:
            show_img(lis_path, lis_path.name)
    else:
        st.info("No LIS plots found for this site. Run update_dashboard.py after generating `lis_plots/`.")
