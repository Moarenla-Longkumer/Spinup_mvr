import base64
import html
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

APP_DIR = Path(__file__).resolve().parent
SUMMARY_XLSX = APP_DIR / "multi_site_qa_qc_summary_20260723_030930.xlsx"
THUMB_WIDTH = 360  # default compact plot width
GALLERY_COLS = 2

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


def _mime_for(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if suffix == ".gif":
        return "image/gif"
    if suffix == ".webp":
        return "image/webp"
    return "image/png"


def _data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{_mime_for(path)};base64,{b64}"


def show_image_gallery(items: list[tuple[Path, str]], thumb_width: int = THUMB_WIDTH) -> None:
    """Compact thumbnails; double-click any image to enlarge (lightbox)."""
    cards = []
    for path, label in items:
        if not path.is_file():
            st.info(f"{label}: not found")
            continue
        src = _data_uri(path)
        safe_label = html.escape(label)
        cards.append(
            f"""
            <figure class="thumb-card">
              <img src="{src}" alt="{safe_label}" data-label="{safe_label}"
                   title="Double-click to enlarge" class="thumb" />
              <figcaption>{safe_label}<br><span class="hint">double-click to enlarge</span></figcaption>
            </figure>
            """
        )
    if not cards:
        return

    n_rows = (len(cards) + GALLERY_COLS - 1) // GALLERY_COLS
    # Keep room for an in-iframe lightbox enlarge view.
    height = max(640, n_rows * 260)

    components.html(
        f"""
        <style>
          html, body {{
            margin: 0;
            padding: 0;
            min-height: 100%;
            font-family: system-ui, -apple-system, sans-serif;
          }}
          .gallery {{
            display: grid;
            grid-template-columns: repeat({GALLERY_COLS}, minmax(0, 1fr));
            gap: 12px 16px;
            padding: 4px 2px 16px;
          }}
          .thumb-card {{
            margin: 0;
            text-align: center;
          }}
          .thumb-card img.thumb {{
            width: min(100%, {thumb_width}px);
            height: auto;
            border-radius: 4px;
            cursor: zoom-in;
            box-shadow: 0 1px 3px rgba(0,0,0,.12);
            user-select: none;
            -webkit-user-drag: none;
          }}
          .thumb-card figcaption {{
            margin-top: 6px;
            font-size: 12px;
            color: #444;
            word-break: break-all;
          }}
          .hint {{ color: #888; font-size: 11px; }}
          #lightbox {{
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,.88);
            z-index: 9999;
            align-items: center;
            justify-content: center;
            flex-direction: column;
            padding: 20px;
            box-sizing: border-box;
          }}
          #lightbox.open {{ display: flex; }}
          #lightbox img {{
            max-width: 100%;
            max-height: calc(100% - 48px);
            object-fit: contain;
            border-radius: 4px;
          }}
          #lightbox .lb-caption {{
            color: #fff;
            margin-top: 10px;
            font-size: 13px;
            text-align: center;
            max-width: 95%;
            word-break: break-all;
          }}
          #lightbox .lb-close {{
            position: absolute;
            top: 8px;
            right: 14px;
            color: #fff;
            font-size: 28px;
            cursor: pointer;
            line-height: 1;
          }}
        </style>
        <div class="gallery" id="gallery">
          {''.join(cards)}
        </div>
        <div id="lightbox">
          <span class="lb-close" id="lb-close">&times;</span>
          <img id="lightbox-img" src="" alt="" />
          <div class="lb-caption" id="lightbox-caption"></div>
        </div>
        <script>
          const box = document.getElementById('lightbox');
          const lbImg = document.getElementById('lightbox-img');
          const lbCap = document.getElementById('lightbox-caption');

          function openLightbox(src, label) {{
            lbImg.src = src;
            lbCap.textContent = label || '';
            box.classList.add('open');
          }}
          function closeLightbox() {{
            box.classList.remove('open');
            lbImg.src = '';
          }}

          document.querySelectorAll('img.thumb').forEach((img) => {{
            img.addEventListener('dblclick', (e) => {{
              e.preventDefault();
              openLightbox(img.src, img.dataset.label || img.alt || '');
            }});
          }});
          document.getElementById('lb-close').addEventListener('click', closeLightbox);
          box.addEventListener('click', (e) => {{
            if (e.target === box) closeLightbox();
          }});
          document.addEventListener('keydown', (e) => {{
            if (e.key === 'Escape') closeLightbox();
          }});
        </script>
        """,
        height=height,
        scrolling=True,
    )


def show_img(path_str, label):
    p = resolve_path(path_str)
    if p.exists():
        show_image_gallery([(p, label)], thumb_width=THUMB_WIDTH)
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
    ["QA/QC Summary", "SOMSC", "Biomass", "N2O", ".lis plots"]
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
    st.caption("Double-click a plot to enlarge; press Esc or click outside to close.")
    somsc_items = []
    for key, label in [
        ("somsc_spinup_png", "somsc_timeseries_spinup.png"),
        ("somsc_exp_png", "somsc_timeseries_exp.png"),
        ("somsc_scatter_png", "observed_vs_modeled_somsc.png"),
    ]:
        p = resolve_path(row[key])
        if p.is_file():
            somsc_items.append((p, label))
        else:
            st.info(f"{label}: not found")
    if somsc_items:
        show_image_gallery(somsc_items)
    somsc_summary = resolve_path(row["somsc_summary"])
    if somsc_summary.exists():
        st.text(somsc_summary.read_text(encoding="utf-8", errors="replace"))

with tab2:
    st.caption("Double-click a plot to enlarge; press Esc or click outside to close.")
    bio_scatter = resolve_path(row["biomass_scatter_png"])
    if bio_scatter.is_file():
        show_image_gallery([(bio_scatter, "observed_vs_modeled_biomass.png")])
    else:
        st.info("observed_vs_modeled_biomass.png: not found")
    livec_paths = [resolve_path(p) for p in parse_path_list(row.get("biomass_livec_pngs", ""))]
    livec_paths = [p for p in livec_paths if p.is_file()]
    if livec_paths:
        st.markdown("**Live carbon pool time series (`livec_out`)**")
        # Chunk large livec sets so the page stays responsive.
        chunk = 8
        for start in range(0, len(livec_paths), chunk):
            show_image_gallery([(p, p.name) for p in livec_paths[start : start + chunk]])
    elif int(row.get("biomass_livec_plot_count") or 0) > 0:
        st.info("Livec plot paths missing from inventory; re-run the dashboard notebook.")
    biomass_summary = resolve_path(row["biomass_summary"])
    if biomass_summary.exists():
        st.text(biomass_summary.read_text(encoding="utf-8", errors="replace"))

with tab3:
    st.caption("Double-click a plot to enlarge; press Esc or click outside to close.")
    n2o_scatter = resolve_path(row["n2o_scatter_png"])
    if n2o_scatter.is_file():
        show_image_gallery([(n2o_scatter, "observed_vs_modeled_n2o.png")])
    else:
        st.info("observed_vs_modeled_n2o.png: not found")
    n2o_summary = resolve_path(row["n2o_summary"])
    if n2o_summary.exists():
        st.text(n2o_summary.read_text(encoding="utf-8", errors="replace"))

with tab_lis:
    lis_paths = lis_plot_paths_for_site(site, row)
    if lis_paths:
        st.markdown(f"**DayCent `.lis` time series (`lis_plots`) — {len(lis_paths)} figure(s)**")
        st.caption("Double-click a plot to enlarge; press Esc or click outside to close.")
        show_image_gallery([(p, p.name) for p in lis_paths])
    else:
        st.info("No LIS plots found for this site. Run update_dashboard.py after generating `lis_plots/`.")
