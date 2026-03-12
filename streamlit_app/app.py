"""Phase 1 Streamlit viewer for legacy literature review reports with paper filters."""

from __future__ import annotations

import base64
import datetime
import html as html_lib
import re
import shutil
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
    from services.research_service import DEFAULT_SEARCH_PATTERNS, ResearchAgentService
except ImportError:
    DEFAULT_SEARCH_PATTERNS = {}
    ResearchAgentService = None

st.set_page_config(page_title="Research Review Viewer", layout="wide")
APP_VERSION = "0.8.0"

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_HTML = REPO_ROOT / "papers_literature_review _100 papers reviewed_51 usable.html"
LATEST_HTML = REPO_ROOT / "papers_literature_review.html"
LATEST_CSV = REPO_ROOT / "papers_literature_review.csv"
REVIEWED_CSV = REPO_ROOT / "papers_reviewed.csv"
CUSTOM_PORTALS_FILE = REPO_ROOT / "custom_search_portals.txt"
SELECTED_PORTALS_FILE = REPO_ROOT / "selected_search_portals.txt"

ACCLAIMED_PORTALS = {
    "journals.aom.org": "Academy of Management journals",
    "onlinelibrary.wiley.com": "Wiley Online Library",
    "tandfonline.com": "Taylor & Francis Online",
    "sciencedirect.com": "ScienceDirect (Elsevier)",
    "springer.com": "SpringerLink",
    "ieeexplore.ieee.org": "IEEE Xplore",
    "acm.org": "ACM Digital Library",
    "jstor.org": "JSTOR",
    "nature.com": "Nature Portfolio",
    "sagepub.com": "SAGE Journals",
    "mdpi.com": "MDPI",
    "arxiv.org": "arXiv",
    "scholar.google.com": "Google Scholar",
    "semanticscholar.org": "Semantic Scholar",
    "crossref.org": "Crossref",
    "pubmed.ncbi.nlm.nih.gov": "PubMed",
    "ssrn.com": "SSRN",
    "proquest.com": "ProQuest",
    "emerald.com": "Emerald Insight",
}


def _apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --primary-color: #3f66cc;
        }
        .stApp {
            background: #f2f3f5;
        }
        a { color: #3f66cc !important; }

        /* Input surfaces: clear white */
        .stTextInput input,
        .stTextArea textarea,
        .stNumberInput input,
        .stDateInput input,
        .stSelectbox div[data-baseweb="select"] > div,
        .stMultiSelect div[data-baseweb="select"] > div {
            background: #ffffff !important;
            border: 1px solid #d7dbe2 !important;
            border-radius: 10px !important;
        }
        /* Force multiselect tags/chips away from Streamlit red. */
        [data-baseweb="tag"],
        .stMultiSelect [data-baseweb="tag"],
        div[data-baseweb="select"] [data-baseweb="tag"] {
            background: #eaf0ff !important;
            background-color: #eaf0ff !important;
            border: 1px solid #c7d5ff !important;
            color: #3f66cc !important;
        }
        [data-baseweb="tag"] *,
        .stMultiSelect [data-baseweb="tag"] *,
        div[data-baseweb="select"] [data-baseweb="tag"] * {
            color: #3f66cc !important;
            fill: #3f66cc !important;
        }
        [data-baseweb="tag"] button,
        .stMultiSelect [data-baseweb="tag"] button {
            background: transparent !important;
            border: none !important;
        }
        [data-baseweb="tag"] button:hover,
        [data-baseweb="tag"] button:focus {
            background: #dce6ff !important;
            color: #3f66cc !important;
        }
        [data-baseweb="tag"] button:hover *,
        [data-baseweb="tag"] button:focus * {
            color: #3f66cc !important;
            fill: #3f66cc !important;
        }
        /* Keep checkbox/radio and selected options on blue accents, never red. */
        .stCheckbox input,
        .stRadio input,
        [data-baseweb="checkbox"] input,
        [data-baseweb="radio"] input {
            accent-color: #3f66cc !important;
        }
        [data-baseweb="checkbox"] [role="checkbox"],
        [data-baseweb="radio"] [role="radio"] {
            border-color: #3f66cc !important;
        }
        [data-baseweb="checkbox"] [role="checkbox"][aria-checked="true"],
        [data-baseweb="radio"] [role="radio"][aria-checked="true"] {
            background: #3f66cc !important;
            border-color: #3f66cc !important;
        }
        div[role="option"][aria-selected="true"] {
            background: #eaf0ff !important;
            color: #2c4c9f !important;
        }
        div[role="option"]:hover {
            background: #f0f4ff !important;
        }
        .stSlider [role="slider"] {
            background-color: #3f66cc !important;
            border: 2px solid #3f66cc !important;
        }
        .stSlider [data-baseweb="slider"] div {
            accent-color: #3f66cc !important;
        }
        .stCheckbox input:checked {
            accent-color: #3f66cc !important;
        }
        .stMetric label, .stCaption {
            color: #3f66cc !important;
        }
        .toolbar-shell {
            background: #ffffff;
            border: 1px solid #d7dbe2;
            border-radius: 18px;
            padding: 0.8rem 0.9rem;
            margin-bottom: 0.8rem;
            box-shadow: 0 6px 18px rgba(22, 28, 45, 0.08);
        }
        .toolbar-sep {
            width: 1px;
            background: #e1e5ee;
            height: 76px;
            margin: 0 auto;
        }
        .toolbar-hint {
            color: #3d4660;
            font-size: 0.85rem;
            margin-bottom: 0.25rem;
            font-weight: 600;
        }

        /* Button style: charcoal grey with 3D depth */
        .stButton > button,
        .stDownloadButton > button {
            background: linear-gradient(180deg, #4b4f56 0%, #2f3339 100%) !important;
            color: #ffffff !important;
            border: 1px solid #24272d !important;
            border-radius: 12px !important;
            box-shadow: 0 3px 0 #1f2227, 0 8px 14px rgba(0, 0, 0, 0.18) !important;
            font-weight: 600 !important;
            font-size: 0.93rem !important;
            padding: 0.48rem 1rem !important;
            min-height: 2.45rem !important;
            transition: transform 0.08s ease, box-shadow 0.08s ease !important;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 4px 0 #1f2227, 0 10px 16px rgba(0, 0, 0, 0.22) !important;
        }

        .stButton > button:active,
        .stDownloadButton > button:active {
            transform: translateY(2px) !important;
            box-shadow: 0 2px 0 #1f2227, 0 6px 10px rgba(0, 0, 0, 0.2) !important;
        }

        /* Dedicated run button sizing: smaller and cleaner. */
        .run-btn button {
            width: 235px !important;
            max-width: 100% !important;
            margin-top: 1.6rem !important;
            justify-content: center !important;
        }
        .preview-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.92rem;
            background: #ffffff;
            border: 1px solid #d7dbe2;
            border-radius: 10px;
            overflow: hidden;
        }
        .preview-table th, .preview-table td {
            border-bottom: 1px solid #e7ebf2;
            padding: 0.55rem 0.65rem;
            text-align: left;
            vertical-align: top;
        }
        .preview-table thead th {
            background: #f6f8fc;
            color: #2c3f73;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


def _sanitize_output_stem(raw: str) -> str:
    cleaned = re.sub(r"[^\w\-. ]+", "", (raw or "").strip())
    cleaned = cleaned.replace(" ", "_")
    return cleaned or "papers_literature_review"


def _resolve_versioned_output_paths(stem: str) -> tuple[Path, Path]:
    csv_path = REPO_ROOT / f"{stem}.csv"
    html_path = REPO_ROOT / f"{stem}.html"
    if not csv_path.exists() and not html_path.exists():
        return csv_path, html_path

    index = 1
    while True:
        csv_candidate = REPO_ROOT / f"{stem}_{index}.csv"
        html_candidate = REPO_ROOT / f"{stem}_{index}.html"
        if not csv_candidate.exists() and not html_candidate.exists():
            return csv_candidate, html_candidate
        index += 1


def _summaries_to_rows(summaries: list) -> list[dict[str, object]]:
    return [
        {
            "Domain": summary.domain,
            "Links found": len(summary.found_links),
            "PDFs downloaded": len(summary.downloaded_files),
            "Notes": summary.notes,
        }
        for summary in summaries
    ]


def _render_html_report(path: Path) -> None:
    html_text = _read_text(path)
    # Keep embedded legacy report aligned with the blue accent requirement.
    html_text = html_text.replace("#e74c3c", "#3f66cc").replace("#c0392b", "#3f66cc")
    html_text = html_text.replace("#e67e22", "#3f66cc").replace("#f39c12", "#3f66cc")
    components.html(html_text, height=980, scrolling=True)


def _download_row(
    html_path: Path,
    csv_path: Optional[Path] = None,
    key_prefix: str = "download",
) -> None:
    html_bytes = _read_bytes(html_path)
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "Download HTML report",
            data=html_bytes,
            file_name=html_path.name,
            mime="text/html",
            use_container_width=True,
            key=f"{key_prefix}_html_{html_path.name}",
        )
    with col2:
        target_csv = csv_path if csv_path is not None else LATEST_CSV
        if target_csv.exists():
            st.download_button(
                "Download latest CSV",
                data=_read_bytes(target_csv),
                file_name=target_csv.name,
                mime="text/csv",
                use_container_width=True,
                key=f"{key_prefix}_csv_{target_csv.name}",
            )
        else:
            st.info("CSV not found yet.")

    html_b64 = base64.b64encode(html_bytes).decode("ascii")
    st.markdown(
        f'<a href="data:text/html;base64,{html_b64}" target="_blank" rel="noopener noreferrer">Open report in a new browser tab</a>',
        unsafe_allow_html=True,
    )


def _load_reviewed_df() -> pd.DataFrame:
    if not REVIEWED_CSV.exists():
        return pd.DataFrame()
    df = pd.read_csv(REVIEWED_CSV, dtype=str, keep_default_na=False)
    df["publication_year_num"] = pd.to_numeric(df.get("publication_year", ""), errors="coerce")
    df["relevance_score_num"] = pd.to_numeric(df.get("relevance_score", ""), errors="coerce")
    # Keep a clear 1-5 hierarchy for filtering.
    df["relevance_level"] = df["relevance_score_num"].fillna(0).apply(
        lambda x: int(max(1, min(5, round(float(x))))) if x > 0 else 0
    )
    return df


def _filter_review_entries_for_output(entries: list, levels: list[int], years: tuple[int, int]) -> list:
    if not entries:
        return entries
    y0, y1 = years
    keep_levels = set(levels)
    filtered = []
    for entry in entries:
        try:
            score_val = float(getattr(entry, "relevance_score", "") or 0)
            level = int(max(1, min(5, round(score_val)))) if score_val > 0 else 0
        except (TypeError, ValueError):
            level = 0
        try:
            year_val = int(float(getattr(entry, "publication_year", "") or 0))
        except (TypeError, ValueError):
            year_val = 0
        level_ok = (not keep_levels) or (level in keep_levels)
        year_ok = y0 <= year_val <= y1
        if level_ok and year_ok:
            filtered.append(entry)
    return filtered


def _split_points(raw_value: str) -> list[str]:
    points: list[str] = []
    for line in (raw_value or "").replace("\r", "").split("\n"):
        cleaned = line.strip().lstrip("-* ").strip()
        cleaned = cleaned.replace("â€¢", "").strip()
        if cleaned:
            points.append(cleaned)
    return points


def _render_paper_card(row: pd.Series) -> None:
    with st.container(border=True):
        st.subheader(row.get("title", "Untitled"))
        authors = row.get("all_authors", "") or row.get("first_author", "")
        year = row.get("publication_year", "N/A")
        rel = row.get("relevance_level", 0)
        st.caption(f"Authors: {authors} | Year: {year} | Relevance: {rel}/5")

        summary = row.get("summary", "").strip()
        if summary:
            st.markdown(f"**Summary**\n\n{summary}")

        findings = _split_points(row.get("key_findings", ""))
        gaps = _split_points(row.get("research_gaps", ""))

        st.markdown("**Key findings**")
        if findings:
            for point in findings:
                st.write(f"- {point}")
        else:
            st.write("- Not provided")

        st.markdown("**Research gaps**")
        if gaps:
            for point in gaps:
                st.write(f"- {point}")
        else:
            st.write("- Not provided")

        pdf_url = (row.get("pdf_url", "") or "").strip()
        if pdf_url:
            st.markdown(f"[View PDF]({pdf_url})")


def _render_preview_table(filtered: pd.DataFrame) -> None:
    columns = ["title", "publication_year", "relevance_score", "all_authors", "pdf_url"]
    preview = filtered[[col for col in columns if col in filtered.columns]].copy()
    rows_html: list[str] = []
    for _, row in preview.iterrows():
        title = html_lib.escape(str(row.get("title", "") or "Untitled"))
        pdf_url = str(row.get("pdf_url", "") or "").strip()
        if pdf_url:
            title_cell = (
                f'<a href="{html_lib.escape(pdf_url, quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">{title}</a>'
            )
        else:
            title_cell = title
        year = html_lib.escape(str(row.get("publication_year", "")))
        rel = html_lib.escape(str(row.get("relevance_score", "")))
        authors = html_lib.escape(str(row.get("all_authors", "")))
        rows_html.append(
            "<tr>"
            f"<td>{title_cell}</td>"
            f"<td>{year}</td>"
            f"<td>{rel}</td>"
            f"<td>{authors}</td>"
            "</tr>"
        )

    table_html = (
        '<table class="preview-table">'
        "<thead><tr><th>Title</th><th>Year</th><th>Relevance</th><th>Authors</th></tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def _load_custom_portals() -> list[str]:
    if not CUSTOM_PORTALS_FILE.exists():
        return []
    lines = [line.strip() for line in _read_text(CUSTOM_PORTALS_FILE).splitlines()]
    return [line for line in lines if line]


def _save_custom_portals(portals: Iterable[str]) -> None:
    unique: list[str] = []
    seen = set()
    for portal in portals:
        cleaned = portal.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        unique.append(cleaned)
    CUSTOM_PORTALS_FILE.write_text("\n".join(unique), encoding="utf-8")


def _load_selected_portals(default_portals: list[str]) -> list[str]:
    if not SELECTED_PORTALS_FILE.exists():
        return default_portals
    lines = [line.strip() for line in _read_text(SELECTED_PORTALS_FILE).splitlines()]
    selected = [line for line in lines if line]
    return selected or default_portals


def _save_selected_portals(portals: Iterable[str]) -> None:
    cleaned = [portal.strip() for portal in portals if portal.strip()]
    SELECTED_PORTALS_FILE.write_text("\n".join(cleaned), encoding="utf-8")


def _render_report_tab() -> None:
    if not REFERENCE_HTML.exists() and not LATEST_HTML.exists():
        st.error("No HTML report found. Expected one of the known report files in the project root.")
        return

    options = []
    if REFERENCE_HTML.exists():
        options.append("Reference report (March 8 output)")
    if LATEST_HTML.exists():
        options.append("Latest generated report")

    selected = st.radio("Choose which report to display", options=options, horizontal=True)
    active_path = REFERENCE_HTML if selected.startswith("Reference") else LATEST_HTML

    st.success(f"Showing: {active_path.name}")
    csv_path = LATEST_CSV if active_path == LATEST_HTML else None
    _download_row(active_path, csv_path=csv_path, key_prefix=f"legacy_{active_path.stem}")
    _render_html_report(active_path)


def _render_generated_output_panel() -> None:
    latest_html = st.session_state.get("latest_output_html")
    if latest_html and Path(latest_html).exists():
        html_path = Path(latest_html)
    else:
        html_candidates = sorted(
            [p for p in REPO_ROOT.glob("*.html") if p.name != REFERENCE_HTML.name],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not html_candidates:
            return
        html_path = html_candidates[0]

    csv_guess = html_path.with_suffix(".csv")
    csv_value = st.session_state.get("latest_output_csv")
    csv_path = Path(csv_value) if csv_value and Path(csv_value).exists() and Path(csv_value).stem == html_path.stem else csv_guess
    st.markdown("### Generated report")
    run_years = st.session_state.get("latest_run_years")
    if run_years:
        st.caption(f"Generated with publication years {run_years[0]}-{run_years[1]}")
    _download_row(html_path, csv_path=csv_path, key_prefix=f"generated_{html_path.stem}")
    _render_html_report(html_path)


def _filter_papers(
    df: pd.DataFrame,
    selected_levels: list[int],
    selected_years: tuple[int, int],
) -> pd.DataFrame:
    filtered = df.copy()
    if selected_levels:
        filtered = filtered[filtered["relevance_level"].isin(selected_levels)]
    else:
        return filtered.iloc[0:0]

    y0, y1 = selected_years
    filtered = filtered[filtered["publication_year_num"].between(y0, y1)]
    return filtered

def _render_main_controls(df: pd.DataFrame) -> pd.DataFrame:
    st.markdown("### Filters and search portals")
    default_portals = sorted(DEFAULT_SEARCH_PATTERNS.keys()) if DEFAULT_SEARCH_PATTERNS else []
    custom_portals = _load_custom_portals()
    selected_portals = _load_selected_portals(default_portals)
    acclaimed_options = sorted(set(default_portals + list(ACCLAIMED_PORTALS.keys())))
    acclaimed_labels = {
        portal: f"{portal} - {ACCLAIMED_PORTALS.get(portal, 'Configured portal')}"
        for portal in acclaimed_options
    }

    current_year = datetime.date.today().year
    default_start = current_year - 5

    st.session_state.setdefault("ui_selected_levels", [5, 4])
    st.session_state.setdefault("ui_start_year", default_start)
    st.session_state.setdefault("ui_end_year", current_year)
    st.session_state.setdefault(
        "ui_active_portal_labels",
        [acclaimed_labels[p] for p in selected_portals if p in acclaimed_labels],
    )

    st.markdown('<div class="toolbar-shell">', unsafe_allow_html=True)
    t1, s1, t2, s2, t3, s3, t4 = st.columns([1.2, 0.05, 1.4, 0.05, 1.8, 0.05, 1.8])
    with t1:
        st.markdown('<div class="toolbar-hint">Relevance</div>', unsafe_allow_html=True)
        selected_levels = st.multiselect(
            "Relevance",
            options=[5, 4, 3, 2, 1],
            key="ui_selected_levels",
            label_visibility="collapsed",
            help="Default excludes 1, 2 and 3.",
        )
    with s1:
        st.markdown('<div class="toolbar-sep"></div>', unsafe_allow_html=True)
    with t2:
        st.markdown('<div class="toolbar-hint">Publication years</div>', unsafe_allow_html=True)
        st.caption("Start / End (default last 5 years)")
        year_left, year_right = st.columns(2)
        with year_left:
            start_year = st.number_input(
                "Start year",
                min_value=1900,
                max_value=current_year,
                key="ui_start_year",
                step=1,
                label_visibility="collapsed",
            )
        with year_right:
            end_year = st.number_input(
                "End year",
                min_value=1900,
                max_value=current_year,
                key="ui_end_year",
                step=1,
                label_visibility="collapsed",
            )
        selected_years = (int(min(start_year, end_year)), int(max(start_year, end_year)))
    with s2:
        st.markdown('<div class="toolbar-sep"></div>', unsafe_allow_html=True)
    with t3:
        st.markdown('<div class="toolbar-hint">Active portals</div>', unsafe_allow_html=True)
        chosen_labels = st.multiselect(
            "Active portals",
            options=[acclaimed_labels[p] for p in acclaimed_options],
            key="ui_active_portal_labels",
            label_visibility="collapsed",
        )
        chosen_portals = [
            portal for portal in acclaimed_options if acclaimed_labels[portal] in chosen_labels
        ]
        st.session_state["ui_active_portals"] = chosen_portals
    with s3:
        st.markdown('<div class="toolbar-sep"></div>', unsafe_allow_html=True)
    with t4:
        st.markdown('<div class="toolbar-hint">Add portal</div>', unsafe_allow_html=True)
        portal_input = st.text_input(
            "Add portal",
            value="",
            placeholder="https://example-journal.org/search?q={}",
            label_visibility="collapsed",
        )
    st.markdown("</div>", unsafe_allow_html=True)

    btn1, btn2, btn3 = st.columns(3)
    with btn1:
        if st.button("Save active portals", use_container_width=True):
            _save_selected_portals(chosen_portals)
            st.success(f"Saved {len(chosen_portals)} active portals.")
    with btn2:
        if st.button("Add portal", use_container_width=True):
            entries = list(custom_portals)
            if portal_input.strip():
                entries.append(portal_input.strip())
            _save_custom_portals(entries)
            st.success("Added portal.")
    with btn3:
        if st.button("Clear added portals", use_container_width=True):
            _save_custom_portals([])
            st.success("Cleared custom portal entries.")

    with st.expander("Current added portals", expanded=False):
        if custom_portals:
            st.write("\n".join(f"- {line}" for line in custom_portals))
        else:
            st.info("No custom portals added yet.")

    return _filter_papers(df, selected_levels, selected_years)


def main() -> None:
    _apply_theme()
    st.title("Research Agent Dashboard")
    st.caption(f"Phase 1 viewer with filters on the main page. Version {APP_VERSION}.")

    if "research_title" not in st.session_state:
        st.session_state["research_title"] = (
            "Alignment Between AI Deployment Maturity and Leadership Readiness in Industry 5.0 Contexts: "
            "Implications for Trust, Resilience, and Value Realisation in UAE Retail Organisations"
        )
    if "research_keywords" not in st.session_state:
        st.session_state["research_keywords"] = (
            "ai maturity, ai deployment, leadership readiness, industry 5.0, organisational readiness"
        )
    if "output_filename_stem" not in st.session_state:
        st.session_state["output_filename_stem"] = "papers_literature_review"
    if "max_papers" not in st.session_state:
        st.session_state["max_papers"] = 50

    st.markdown("### Research title")
    st.session_state["research_title"] = st.text_area(
        "",
        value=st.session_state["research_title"],
        help="Primary research focus used for search/scanning.",
        label_visibility="collapsed",
        height=110,
    )
    st.markdown("### Keywords")
    st.session_state["research_keywords"] = st.text_input(
        "",
        value=st.session_state["research_keywords"],
        help="Comma-separated keywords for search/scanning.",
        label_visibility="collapsed",
    )

    run_col1, run_col2, run_col3, run_col4, run_col5 = st.columns([1.15, 0.9, 0.9, 1.45, 0.9])
    with run_col1:
        use_scholar_fallback = st.checkbox("Use Google Scholar fallback", value=True)
    with run_col2:
        domain_limit = st.number_input(
            "Domain limit",
            min_value=1,
            max_value=200,
            value=10,
            step=1,
        )
    with run_col3:
        st.session_state["max_papers"] = st.number_input(
            "Max papers",
            min_value=1,
            max_value=500,
            value=int(st.session_state["max_papers"]),
            step=1,
            help="Cap the number of papers included in output and UI cards.",
        )
    with run_col4:
        st.session_state["output_filename_stem"] = st.text_input(
            "Output filename",
            value=st.session_state["output_filename_stem"],
            help="Creates <name>.csv and <name>.html in project root.",
        )
    with run_col5:
        st.markdown('<div class="run-btn">', unsafe_allow_html=True)
        run_scan = st.button("Run domain scan")
        st.markdown("</div>", unsafe_allow_html=True)

    if run_scan:
        if ResearchAgentService is None:
            st.warning("Research service import failed. Cannot run scan.")
        else:
            with st.spinner("Running domain scan..."):
                default_portals = sorted(DEFAULT_SEARCH_PATTERNS.keys()) if DEFAULT_SEARCH_PATTERNS else []
                active_portals = st.session_state.get(
                    "ui_active_portals",
                    _load_selected_portals(default_portals),
                )
                _save_selected_portals(active_portals)
                selected_levels = st.session_state.get("ui_selected_levels", [5, 4])
                start_year = int(st.session_state.get("ui_start_year", datetime.date.today().year - 5))
                end_year = int(st.session_state.get("ui_end_year", datetime.date.today().year))
                selected_years = (min(start_year, end_year), max(start_year, end_year))
                st.session_state["latest_run_years"] = selected_years
                service = ResearchAgentService(
                    title=st.session_state["research_title"],
                    keywords=st.session_state["research_keywords"],
                    year_start=selected_years[0],
                    year_end=selected_years[1],
                )
                summaries = service.scan_all_domains(
                    use_google_fallback=False,
                    use_scholar_fallback=use_scholar_fallback,
                    domain_limit=int(domain_limit),
                )
                pipeline_env = {
                    "RESEARCH_TITLE": st.session_state["research_title"],
                    "RESEARCH_KEYWORDS": st.session_state["research_keywords"],
                    "YEAR_START": str(selected_years[0]),
                    "YEAR_END": str(selected_years[1]),
                    "MAX_PAPERS": str(int(st.session_state.get("max_papers", 50))),
                }
                arxiv_ok, arxiv_log = service.run_agent_script(
                    "arxiv_agent.py",
                    timeout=1800,
                    env_overrides=pipeline_env,
                )
                reviewer_ok = False
                reviewer_log = ""
                if arxiv_ok:
                    reviewer_ok, reviewer_log = service.run_agent_script(
                        "reviewer_agent.py",
                        timeout=900,
                        env_overrides=pipeline_env,
                    )
                if not arxiv_ok:
                    st.error("Live paper discovery failed (arxiv_agent.py).")
                    with st.expander("arXiv agent log", expanded=False):
                        st.code(arxiv_log or "No output")
                if arxiv_ok and not reviewer_ok:
                    st.error("Paper review step failed (reviewer_agent.py).")
                    with st.expander("Reviewer agent log", expanded=False):
                        st.code(reviewer_log or "No output")

                st.session_state["last_live_pipeline_ok"] = bool(arxiv_ok and reviewer_ok)
                all_entries = service.load_reviewed_papers() if (arxiv_ok and reviewer_ok) else []
                filtered_entries = _filter_review_entries_for_output(
                    all_entries,
                    selected_levels,
                    selected_years,
                )
                max_papers = int(st.session_state.get("max_papers", 50))
                filtered_entries = filtered_entries[:max_papers]
                csv_path, html_path = service.generate_literature_outputs(
                    summaries,
                    review_entries=filtered_entries,
                )
                stem = _sanitize_output_stem(st.session_state["output_filename_stem"])
                custom_csv, custom_html = _resolve_versioned_output_paths(stem)
                shutil.copy2(csv_path, custom_csv)
                shutil.copy2(html_path, custom_html)
                st.session_state["latest_summaries"] = summaries
                st.session_state["latest_output_csv"] = str(custom_csv)
                st.session_state["latest_output_html"] = str(custom_html)
            st.success(f"Scan complete. Domains scanned: {len(summaries)}.")
            st.info(
                "Saved outputs: "
                f"{custom_csv.name} and {custom_html.name} "
                f"(filtered to relevance {selected_levels}, years {selected_years[0]}-{selected_years[1]}, max papers {max_papers})."
            )

    _render_generated_output_panel()

    if st.session_state.get("last_live_pipeline_ok") is False:
        st.warning(
            "Latest run did not produce a fresh reviewed dataset. "
            "Current paper preview is hidden to avoid showing stale results."
        )
        return

    df = _load_reviewed_df()
    if df.empty:
        st.warning("papers_reviewed.csv not found or empty.")
        with st.expander("Legacy report", expanded=True):
            _render_report_tab()
        return

    left_panel, right_panel = st.columns([1, 1.9], gap="large")

    with left_panel:
        filtered = _render_main_controls(df)
        max_papers = int(st.session_state.get("max_papers", 50))
        filtered = filtered.head(max_papers)

    with right_panel:
        total = len(filtered)
        avg_rel = filtered["relevance_score_num"].dropna().mean() if total else 0.0
        selected_levels = st.session_state.get("ui_selected_levels", [5, 4])
        start_year = int(st.session_state.get("ui_start_year", datetime.date.today().year - 5))
        end_year = int(st.session_state.get("ui_end_year", datetime.date.today().year))
        year_low, year_high = min(start_year, end_year), max(start_year, end_year)
        st.caption(
            f"Active filters -> Relevance: {selected_levels or 'none'} | Years: {year_low}-{year_high}"
        )
        col1, col2 = st.columns(2)
        col1.metric("Filtered papers", total)
        col2.metric("Average relevance score", f"{avg_rel:.2f}" if total else "0.00")

        if total == 0:
            st.info("No papers match the current filters.")
        else:
            year_counts = (
                filtered["publication_year"]
                .value_counts(dropna=False)
                .sort_index()
                .to_dict()
            )
            year_breakdown = ", ".join(f"{k}: {v}" for k, v in year_counts.items())
            st.caption(f"Year distribution in results: {year_breakdown}")
            with st.expander("Preview filtered table", expanded=False):
                _render_preview_table(filtered)
            for _, row in filtered.iterrows():
                _render_paper_card(row)

    summaries = st.session_state.get("latest_summaries", [])
    if summaries:
        st.markdown("### Latest scan overview")
        st.dataframe(_summaries_to_rows(summaries), use_container_width=True)

    with st.expander("Legacy report", expanded=False):
        _render_report_tab()


if __name__ == "__main__":
    main()
