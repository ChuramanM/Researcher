"""arXiv API agent for research paper discovery.

Usage:
    python arxiv_agent.py

Dependencies:
    pip install arxiv

Description:
    Uses the free arXiv API to search for papers matching your research topic.
    arXiv hosts preprints in physics, math, CS, etc. and has generous rate limits.
    
    Returns: title, authors, abstract, PDF link, publication date, arxiv ID
    
Reference:
    https://arxiv.org/help/api/user-manual
"""

import os
import csv
import logging
import time
import datetime
import sys
import math
from typing import List, Dict

try:
    import arxiv
except ImportError:
    arxiv = None

# topic keywords
SEARCH_TERMS = [
    "AI maturity deployment",
    "AI leadership readiness",
    "Industry 5.0",
    "organizational readiness",
    "digital transformation",
    "change management",
    "trust human-centric AI",
    "Digital adoption transformation",
    "resilience sustainability",
    "AI adoption",
    "AI implementation",
    "AI Decision Making",
    "AI ethics",
    "AI governance",
    "Human-AI collaboration",
    "Human in the loop",
    "AI workforce impact",
    "AI Governance",
    "AI Challenges",
    "AI leadership",
    "AI deployment maturity", "leadership readiness", "leadership–technology alignment", "artificial intelligence adoption", "machine learning transformation", "AI-enabled organisations", "AI-mediated leadership", "digital transformation", "Industry 5.0", "human-centric AI", "organisational trust", "organisational resilience", "value realisation", "leadership adaptation", "technology–human alignment", "AI governance", "responsible AI", "decision augmentation", "digital leadership", "organisational performance", "retail digital transformation", "UAE retail sector", "emerging leadership models", "strategic alignment", "socio-technical systems", "AI capability maturity", "transformation leadership", "innovation management", "technology adoption", "organisational change management"        
]

# output
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PAPERS_CSV = os.path.join(BASE_DIR, "papers.csv")
LOG_FILE = os.path.join(BASE_DIR, "arxiv_search.log")

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def _read_int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def get_runtime_config() -> tuple[List[str], int, int, int]:
    today_year = datetime.date.today().year
    year_start = _read_int_env("YEAR_START", today_year - 5)
    year_end = _read_int_env("YEAR_END", today_year)
    if year_start > year_end:
        year_start, year_end = year_end, year_start

    max_results = _read_int_env("MAX_PAPERS", 210)
    max_results = max(1, min(max_results, 1000))

    keywords_raw = os.getenv("RESEARCH_KEYWORDS", "").strip()
    title_raw = os.getenv("RESEARCH_TITLE", "").strip()
    if keywords_raw:
        terms = [term.strip() for term in keywords_raw.split(",") if term.strip()]
    elif title_raw:
        terms = [title_raw]
    else:
        terms = ["artificial intelligence"]
    # Keep runtime bounded for interactive Streamlit runs.
    terms = terms[:4]
    return terms, max_results, year_start, year_end


def _year_scoped_query(term: str, year: int) -> str:
    safe_term = (term or "").replace('"', " ").strip()
    return f'all:"{safe_term}" AND submittedDate:[{year}01010000 TO {year}12312359]'


def search_arxiv(
    terms: List[str],
    max_results: int = 210,
    year_start: int = 2000,
    year_end: int = 2100,
) -> List[Dict]:
    """Search arXiv for papers matching keywords."""
    if not arxiv:
        print("[agent] arxiv module not installed; run: pip install arxiv")
        return []
    
    client = arxiv.Client()
    papers = []
    
    # Pull enough rows per term so older years inside the selected window can be reached.
    per_term_limit = min(max(max_results * 3, 60), 240)
    
    years_count = max(1, year_end - year_start + 1)
    target_per_year = max(1, math.ceil(max_results / years_count))

    for term in terms:
        print(f"[agent] searching for: {term}")
        query = arxiv.Search(
            query=term,
            max_results=per_term_limit,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
        )
        
        try:
            for result in client.results(query):
                published_year = result.published.year
                if published_year < year_start:
                    # Sorted descending; remaining entries will be older.
                    break
                if published_year > year_end:
                    continue
                if year_start <= published_year <= year_end:
                    papers.append({
                        "title": result.title,
                        "authors": ", ".join([author.name for author in result.authors]),
                        "abstract": result.summary,
                        "arxiv_id": result.entry_id.split("/abs/")[-1],
                        "pdf_url": result.pdf_url,
                        "published": str(result.published),
                        "primary_category": result.primary_category,
                    })
                    if len(papers) >= max_results:
                        break
        except Exception as e:
            logging.error(f"Error searching '{term}': {e}")
            print(f"[agent] error searching '{term}': {e}")
            continue
        
        if len(papers) >= max_results:
            break
        
        time.sleep(1.0)  # be polite, but keep UI responsive

    # If all hits collapse into one year, probe missing years explicitly.
    observed_years = {int(str(p.get("published", ""))[:4]) for p in papers if str(p.get("published", ""))[:4].isdigit()}
    missing_years = [y for y in range(year_end, year_start - 1, -1) if y not in observed_years]
    if missing_years and terms and years_count > 1:
        print(f"[agent] probing missing years: {missing_years}")
        probe_limit = max(10, target_per_year * 2)
        for year in missing_years:
            if len(papers) >= max_results * 2:
                break
            for term in terms[:1]:
                query = arxiv.Search(
                    query=_year_scoped_query(term, year),
                    max_results=probe_limit,
                    sort_by=arxiv.SortCriterion.SubmittedDate,
                    sort_order=arxiv.SortOrder.Descending,
                )
                try:
                    for result in client.results(query):
                        published_year = result.published.year
                        if published_year != year:
                            continue
                        papers.append({
                            "title": result.title,
                            "authors": ", ".join([author.name for author in result.authors]),
                            "abstract": result.summary,
                            "arxiv_id": result.entry_id.split("/abs/")[-1],
                            "pdf_url": result.pdf_url,
                            "published": str(result.published),
                            "primary_category": result.primary_category,
                        })
                except Exception as e:
                    logging.error(f"Error probing year {year} term '{term}': {e}")
                time.sleep(0.8)
    
    # Deduplicate by arxiv_id
    seen_ids = set()
    unique_papers = []
    for paper in papers:
        paper_id = paper["arxiv_id"]
        if paper_id not in seen_ids:
            seen_ids.add(paper_id)
            unique_papers.append(paper)

    # Distribute picks across years so user-selected windows are reflected in output.
    buckets: Dict[int, List[Dict]] = {}
    for paper in unique_papers:
        year_str = str(paper.get("published", ""))[:4]
        try:
            year_val = int(year_str)
        except ValueError:
            continue
        buckets.setdefault(year_val, []).append(paper)

    selected: List[Dict] = []
    year_order = list(range(year_end, year_start - 1, -1))
    while len(selected) < max_results:
        added = False
        for year in year_order:
            year_bucket = buckets.get(year, [])
            if year_bucket:
                selected.append(year_bucket.pop(0))
                added = True
                if len(selected) >= max_results:
                    break
        if not added:
            break

    return selected[:max_results]


def save_papers_to_csv(papers: List[Dict]):
    """Save papers to CSV."""
    if not papers:
        print("[agent] no papers to save")
        return
    
    fieldnames = [
        "title",
        "authors",
        "published",
        "primary_category",
        "abstract",
        "arxiv_id",
        "pdf_url",
    ]
    
    with open(PAPERS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for paper in papers:
            writer.writerow(paper)
    
    print(f"[agent] saved {len(papers)} papers to papers.csv")
    logging.info(f"Saved {len(papers)} papers")


def main() -> int:
    if not arxiv:
        print("[agent] ERROR: arxiv module not found")
        print("[agent] install it: pip install arxiv")
        return 1

    terms, max_results, year_start, year_end = get_runtime_config()
    print("[agent] starting arXiv search...")
    print(f"[agent] keywords: {', '.join(terms)}")
    print(f"[agent] filters: years {year_start}-{year_end}, max papers {max_results}")

    papers = search_arxiv(
        terms,
        max_results=max_results,
        year_start=year_start,
        year_end=year_end,
    )
    
    if papers:
        print(f"[agent] found {len(papers)} papers")
        save_papers_to_csv(papers)
        print(f"[agent] results in: papers.csv")
        logging.info("Search complete")
        return 0
    else:
        print("[agent] no papers found")
        logging.error("No papers found for selected criteria")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
