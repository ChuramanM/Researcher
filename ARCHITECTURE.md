# Architecture Notes

## Service layer

- `streamlit_app/services/research_service.py` now encapsulates the HTTP searches, Google fallbacks, PDF downloads, and artifact generation. It keeps the legacy search patterns, caching, and review-loading helpers in a single importable class so both the Streamlit UI and potential CLI or API surfaces can reuse it without duplicating logic.
- `ResearchAgentService` also exposes `scan_all_domains`, `load_reviewed_papers`, and `generate_literature_outputs`, which the UI uses to refresh `papers_reviewed.csv` data plus the HTML/CSV exports that feed the Phase 1 output.

## Streamlit front end

- `streamlit_app/app.py` is now the single front-end entry point. It carries the hero banner, control card, Apple-inspired CSS, status timeline, and review cards that mirror the March 8 HTML output.
- The dashboard drives the `ResearchAgentService`, shows curated review cards (via `papers_reviewed.csv`), renders metrics for domains/links/PDFs, and offers CSV/HTML downloads plus a "View HTML output" link that loads `papers_literature_review.html` in the browser.
- Running a scan queues the domain scan and then kicks off `reviewer_agent.py` and `editor_agent.py` via `run_agent_script`, updating the timeline card and surfacing log output when a step fails.

## Data & artifacts

- `papers_reviewed.csv` (root) is the source of truth for the Phase 1 curated reviews and backs the UI cards.
- Each scan still writes `papers_literature_review.html`, `papers_literature_review.csv`, and `article_summary.csv` so downstream automation (or manual inspection) keeps access to the full report set.
- Downloaded PDFs remain under `Agent Downloaded articles/`, with the service layer responsible for creating the directory and saving accessible files.

## Pipeline integration

- The service layer keeps the legacy CLI scripts (`reviewer_agent.py`, `editor_agent.py`, `research_agent.py`) intact and simply runs them once file download completes.
- The Streamlit timeline mirrors the CLI pipeline, updates icons as each step moves through `pending → in-progress → complete/failed`, and surfaces log text areas for troubleshooting when either reviewer or editor fail.
- `scripts/check_syntax.py` is the lightweight pre-commit hook that compiles the Streamlit and service modules before a commit, keeping syntax errors out of the pipeline.
