"""Semantic Scholar API agent for research paper discovery.

Usage:
    python semantic_scholar_agent.py

Dependencies:
    pip install requests

Description:
    Uses the free Semantic Scholar API to search for papers matching
    your research topic. Returns structured metadata: title, authors,
    year, abstract, citation count, and open access PDF links.
    
    Results are saved to a clean CSV: papers.csv
    
Reference:
    https://www.semanticscholar.org/product/api
"""

import os
import csv
import logging
import time
import json
import datetime
from typing import List, Dict

import requests

# topic to search for
TOPIC = "AI leadership Industry 5.0"

# output directory and files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PAPERS_CSV = os.path.join(BASE_DIR, "papers.csv")
LOG_FILE = os.path.join(BASE_DIR, "semantic_scholar.log")

# Semantic Scholar API base URL (no API key required for basic search)
API_BASE = "https://api.semanticscholar.org/graph/v1/paper/search"

# logger setup
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
console_logger = logging.getLogger()


def fetch_papers(query: str, limit: int = 100) -> List[Dict]:
    """Fetch papers from Semantic Scholar API."""
    papers = []
    offset = 0
    
    # Limit to past 5 years
    year_low = datetime.date.today().year - 5
    year_high = datetime.date.today().year
    
    while len(papers) < limit:
        params = {
            "query": query,
            "offset": offset,
            "limit": min(10, limit - len(papers)),  # Smaller batch
            "fields": "paperId,title,authors,year,abstract,isOpenAccess,openAccessPdf",
            "year": f"{year_low}-{year_high}",
        }
        
        try:
            print(f"[agent] fetching papers {offset} to {offset + params['limit']}...")
            resp = requests.get(API_BASE, params=params, timeout=30)
            resp.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                print(f"[agent] rate limited (429); waiting 5 seconds...")
                time.sleep(5)
                continue
            logging.error(f"HTTP error from Semantic Scholar: {e}")
            print(f"[agent] HTTP error: {e}")
            break
        except Exception as e:
            logging.error(f"Failed to fetch from Semantic Scholar: {e}")
            print(f"[agent] error: {e}")
            break
        
        try:
            data = resp.json()
        except json.JSONDecodeError as e:
            logging.error(f"Failed to decode JSON: {e}")
            print(f"[agent] JSON decode error: {e}")
            break
        
        # Check if we got results
        if not data.get("data"):
            print(f"[agent] no more results (fetched {len(papers)} papers total)")
            break
        
        papers.extend(data["data"])
        offset += params["limit"]
        
        # Be polite to the API
        time.sleep(5)
    
    return papers[:limit]


def save_papers_to_csv(papers: List[Dict]):
    """Save papers to a clean CSV."""
    if not papers:
        print("[agent] no papers to save")
        return
    
    fieldnames = [
        "title",
        "authors",
        "year",
        "abstract",
        "is_open_access",
        "pdf_url",
        "paper_id",
    ]
    
    with open(PAPERS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for paper in papers:
            # Extract authors as comma-separated names
            authors = [a.get("name", "Unknown") for a in paper.get("authors", [])]
            authors_str = "; ".join(authors) if authors else ""
            
            # Extract PDF URL if available
            pdf_url = ""
            if paper.get("openAccessPdf"):
                pdf_url = paper["openAccessPdf"].get("url", "")
            
            row = {
                "title": paper.get("title", ""),
                "authors": authors_str,
                "year": paper.get("year", ""),
                "abstract": paper.get("abstract", ""),
                "is_open_access": paper.get("isOpenAccess", False),
                "pdf_url": pdf_url,
                "paper_id": paper.get("paperId", ""),
            }
            writer.writerow(row)
    
    print(f"[agent] saved {len(papers)} papers to {PAPERS_CSV}")
    logging.info(f"Saved {len(papers)} papers to {PAPERS_CSV}")


def main():
    print("[agent] starting Semantic Scholar search...")
    print(f"[agent] topic: {TOPIC}")
    
    papers = fetch_papers(TOPIC, limit=100)
    
    if papers:
        print(f"[agent] fetched {len(papers)} papers")
        save_papers_to_csv(papers)
        
        # Print summary
        open_access_count = sum(1 for p in papers if p.get("isOpenAccess"))
        print(f"[agent] {open_access_count} papers are open access")
        print(f"[agent] CSV saved to {PAPERS_CSV}")
    else:
        print("[agent] no papers found")
    
    logging.info("Search complete")


if __name__ == "__main__":
    main()
