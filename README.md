# PhD Research Agent

This repository combines the legacy domain-scanning research agent with a Streamlit dashboard that surfaces the summary artifacts produced on March 8 (phase 1 of the project). The UI reuses the curated rows in `papers_reviewed.csv`, recreates the licensed HTML export, and lets you download both CSV and HTML reports from the browser.

## Phase 1 dashboard

- The front end lives in `streamlit_app/app.py` and styling has been refreshed to mirror the Apple-inspired mockup you supplied.
- Review cards pull from `papers_reviewed.csv`, so the same data that went into `papers_literature_review.html` is what you see in the dashboard.
- Each scan still writes `papers_literature_review.html`, `papers_literature_review.csv`, and `article_summary.csv` to the repo root so downstream tooling or manual inspection can continue to work.

## Local environment (Python 3.13)

### Interpreter helper

Use the helper script at `python313.cmd` whenever you need to run Python from the correct interpreter. It simply forwards its arguments to `C:\Users\DELL\AppData\Local\Programs\Python\Python313\python.exe` so you never fall back to the Store-supplied 3.11 runtime.

### Virtual environment

1. Create the dedicated environment so other projects stay untouched:
   ```powershell
   python313 -m venv .venv
   ```
2. Activate it before running anything else:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
3. With the venv active you can run the dashboard or CLI commands; the helper script is still useful for running tooling outside the shell.

### Dependencies

Install the requirements listed in `requirements.txt` after activating the virtual environment:

```powershell
.\.venv\Scripts\pip install -r requirements.txt
```

Note: the current sandbox blocks outbound sockets (WinError 10013), so the command will fail while trying to reach PyPI (the failure shows in the log as repeated "Failed to establish a new connection" messages for `anthropic`, `streamlit`, etc.). Once you have network access, rerun the same command and pip will populate the packages inside `.venv`.

## Running the Streamlit dashboard

Once dependencies are installed, launch the UI with:

```powershell
.\.venv\Scripts\python -m streamlit run streamlit_app/app.py
```

Inside the dashboard you can:

- Submit a title/keyword pair to run a fresh domain scan.
- Watch the timeline that launches `reviewer_agent.py` and `editor_agent.py` after the scan completes.
- Download the new CSV/HTML exports or preview the HTML report in the browser. The chart shows the same review records that were generated on March 8.

## Running the legacy research agent

If you still need the CLI-based flow:

```powershell
python313 research_agent.py
```

It writes logs to `research_agent.log`, populates `Agent Downloaded articles`, and feeds `papers_reviewed.csv` with new entries that the Streamlit dashboard can immediately display.

## Testing & hooks

Run the syntax checker that powers the pre-commit hook with:

```powershell
python313 scripts/check_syntax.py
```

The pre-commit config simply invokes that script (`python scripts/check_syntax.py`) to keep the Streamlit and service code compilable.

## Data artifacts

- `papers_reviewed.csv`: the curated review entries used as the phase 1 dataset.
- `papers_literature_review.csv` / `papers_literature_review.html`: the per-scan CSV/HTML summary files that the dashboard downloads and previews.
- `article_summary.csv`: domain-level metadata that records which links and files were discovered or downloaded during each run.
