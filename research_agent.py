"""Research agent script for searching academic domains and downloading PDFs.

Usage:
    python research_agent.py

Dependencies:
    pip install requests beautifulsoup4 scholarly

Description:
    This script accepts a hardcoded topic and list of domains; it performs
    site-specific searches using simple HTTP requests, scrapes results for
    article links and PDF resources, downloads PDFs when available, and
    records actions to a log file and a CSV summary.  For more robust use,
    configure API keys or adapt the search patterns per publisher.

Note: scraping some sites may violate terms of service. Use responsibly and
consider using official APIs where available.  Some domains require
institutional access to download full PDFs; this script will only succeed
when such access is available or when open access articles are found.
"""

import os
import csv
import logging
import time
import datetime
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

# fallback import for google scholar searches
try:
    from scholarly import scholarly
except ImportError:
    scholarly = None

# topic to search for
TOPIC = (
    "Alignment Between AI Deployment Maturity and Leadership Readiness in Industry 5.0 Contexts: Implications for Trust, Resilience, and Value Realisation in UAE Retail Organisations"
)

# output directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "Agent Downloaded articles")
LOG_FILE = os.path.join(BASE_DIR, "research_agent.log")
CSV_SUMMARY = os.path.join(BASE_DIR, "article_summary.csv")
BLOCKLIST_FILE = os.path.join(BASE_DIR, "blocked_domains.txt")

# maintain in-memory set of domains that returned a 403 previously
BLOCKED = set()


def load_blocklist():
    if os.path.exists(BLOCKLIST_FILE):
        with open(BLOCKLIST_FILE, "r", encoding="utf-8") as f:
            for line in f:
                dom = line.strip()
                if dom:
                    BLOCKED.add(dom)


def save_blocklist():
    with open(BLOCKLIST_FILE, "w", encoding="utf-8") as f:
        for dom in sorted(BLOCKED):
            f.write(dom + "\n")


# search patterns per domain
# note: some of these sites block programmatic access. we attempt to use
# browser-like headers above, but paywalled platforms may still return 403.
# linkinghub.elsevier.com is not a search endpoint; it requires a PII code,
# so we omit it from automatic scanning (users may search manually).
SEARCH_PATTERNS = {
    "https://www.emerald.com": "https://www.emerald.com/insight/search?q={}",
    "journals.aom.org": "https://journals.aom.org/action/doSearch?AllField={}",
    "sloanreview.mit.edu": "https://sloanreview.mit.edu/search/?q={}",
    "tandfonline.com": "https://www.tandfonline.com/action/doSearch?AllField={}",
    "hbsp.harvard.edu": "https://hbsp.harvard.edu/search?search_type=search-all&search={}",
    "proquest.com": "https://www.proquest.com/search?query={}",
    "scholar.google.com": "",  # handled separately via scholarly or manual
    "onlinelibrary.wiley.com": "https://onlinelibrary.wiley.com/action/doSearch?AllField={}",
    "econjournals.com": "https://econjournals.com/index.php?action=results&search={}#search_results",
    # removed linkinghub; iteration below will skip if pattern is empty
    "mdpi.com": "https://www.mdpi.com/search?sort=datedesc&view=default&query={}",
}

# logger setup
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

# prepare a requests session with browser-like headers
SESSION = requests.Session()
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    # some sites require a referer header to avoid blocking
    "Referer": "https://www.google.com/",
}
SESSION.headers.update(DEFAULT_HEADERS)


def ensure_dirs():
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def write_summary(row):
    header = [
        "domain",
        "search_url",
        "found_links",
        "downloaded_files",
        "notes",
    ]
    new_file = not os.path.exists(CSV_SUMMARY)
    with open(CSV_SUMMARY, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(header)
        writer.writerow(row)


def search_domain(domain, pattern):
    """Perform a search on a specific domain and return all candidate URLs."""
    # if we've seen a 403 for this domain before, skip further attempts
    if domain in BLOCKED:
        print(f"[agent] skipping blocked domain {domain}")
        return []
    print(f"[agent] querying {domain}")
    encoded = quote_plus(TOPIC)
    if not pattern:
        # placeholder for Google Scholar
        return []
    url = pattern.format(encoded)
    logging.info(f"Searching {domain}: {url}")
    try:
        # use prepared session with browser-like headers
        resp = SESSION.get(url, timeout=20)
        resp.raise_for_status()
    except requests.HTTPError as e:
        status = getattr(e.response, 'status_code', '')
        logging.error(f"Failed to fetch search page for {domain}: {e} (status {status})")
        print(f"[agent] {domain} search failed: {e}")
        if status == 403:
            BLOCKED.add(domain)
            save_blocklist()
        return []
    except Exception as e:
        logging.error(f"Failed to fetch search page for {domain}: {e}")
        print(f"[agent] {domain} exception: {e}")
        return []
    soup = BeautifulSoup(resp.text, "html.parser")
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        # make absolute if relative
        if href.startswith("/"):
            href = urljoin(domain if domain.startswith("http") else "https://" + domain, href)
        links.add(href)
    print(f"[agent] {domain} returned {len(links)} links")
    return sorted(links)


def google_domain_search(domain):
    """Use a simple Google site: query to gather links when direct search fails."""
    print(f"[agent] falling back to Google for {domain}")
    query = f"site:{domain} {TOPIC}"
    year_low = datetime.date.today().year - 5
    year_high = datetime.date.today().year
    tbs = f"cdr:1,cd_min:1/1/{year_low},cd_max:12/31/{year_high}"
    gurl = "https://www.google.com/search?q=" + quote_plus(query) + f"&tbs={tbs}"
    try:
        resp = SESSION.get(gurl, timeout=20)
        resp.raise_for_status()
    except Exception as e:
        logging.error(f"Google fallback failed for {domain}: {e}")
        return []
    soup = BeautifulSoup(resp.text, "html.parser")
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Google search links are often in /url?q=
        if href.startswith("/url?") and "q=" in href:
            import urllib.parse as up
            href = up.parse_qs(up.urlparse(href).query).get("q", [])[0]
        if href and href.startswith("http"):
            links.add(href)
    print(f"[agent] Google returned {len(links)} links for {domain}")
    return sorted(links)


def download_file(url, dest_dir):
    """Attempt to download a file if it looks like a PDF."""
    try:
        resp = SESSION.get(url, stream=True, timeout=30)
    except Exception as e:
        logging.error(f"Error downloading {url}: {e}")
        return None
    content_type = resp.headers.get("Content-Type", "")
    if "pdf" not in content_type.lower():
        # maybe the link is to a page that contains PDF link; skip
        return None
    fname = url.split("/")[-1].split("?")[0]
    if not fname.lower().endswith(".pdf"):
        fname = fname + ".pdf"
    path = os.path.join(dest_dir, fname)
    try:
        with open(path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        logging.info(f"Downloaded {url} -> {path}")
        return path
    except Exception as e:
        logging.error(f"Failed to save {url}: {e}")
        return None


def run_scholarly_search():
    if not scholarly:
        logging.warning("scholarly module not installed; skipping Google Scholar")
        return []
    results = []
    try:
        year_low = datetime.date.today().year - 5
        search_query = scholarly.search_pubs(TOPIC, year_low=year_low)
        for i, pub in enumerate(search_query):
            if i >= 10:
                break
            bib = scholarly.fill(pub)
            links = bib.get("eprint_url") or bib.get("url")
            if links:
                results.append(links)
    except Exception as e:
        logging.error(f"scholarly search failed: {e}")
    return results


def main():
    print("[agent] starting survey of domains...")
    load_blocklist()
    ensure_dirs()
    summary_data = []
    # do domain searches
    for domain, pattern in SEARCH_PATTERNS.items():
        links = search_domain(domain, pattern)
        notes = ""
        # if nothing found and we had a pattern, try google fallback
        if not links and pattern:
            notes = "fallback to Google search"
            links = google_domain_search(domain)
        downloaded = []
        for link in links:
            if link.lower().endswith(".pdf"):
                path = download_file(link, DOWNLOAD_DIR)
                if path:
                    downloaded.append(path)
            # optionally parse article pages to find pdf
        summary_data.append((domain, pattern.format(quote_plus(TOPIC)) if pattern else "", len(links), len(downloaded), notes))
        write_summary([domain, pattern.format(quote_plus(TOPIC)) if pattern else "", ";".join(links), ";".join(downloaded), notes])
        time.sleep(3)  # be polite
    # google scholar fallback
    gs_links = run_scholarly_search()
    for link in gs_links:
        if link.lower().endswith(".pdf"):
            path = download_file(link, DOWNLOAD_DIR)
            if path:
                write_summary(["scholar.google.com", TOPIC, link, path, "via scholarly"])
    logging.info("Search complete")
    print("[agent] search complete")


if __name__ == "__main__":
    main()
