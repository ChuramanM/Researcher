"""Service layer that encapsulates the scraping, download, and review logic for the research agent."""

from __future__ import annotations

import csv
import datetime
import html as html_lib
import logging
import os
import subprocess
import sys
import textwrap
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import quote_plus, urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

try:
    from scholarly import scholarly
except ImportError:
    scholarly = None

LOGGER = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Referer": "https://www.google.com/",
}

DEFAULT_SEARCH_PATTERNS: Dict[str, str] = {
    "https://www.emerald.com": "https://www.emerald.com/insight/search?q={}",
    "journals.aom.org": "https://journals.aom.org/action/doSearch?AllField={}",
    "sloanreview.mit.edu": "https://sloanreview.mit.edu/search/?q={}",
    "tandfonline.com": "https://www.tandfonline.com/action/doSearch?AllField={}",
    "hbsp.harvard.edu": "https://hbsp.harvard.edu/search?search_type=search-all&search={}",
    "proquest.com": "https://www.proquest.com/search?query={}",
    "scholar.google.com": "",
    "onlinelibrary.wiley.com": "https://onlinelibrary.wiley.com/action/doSearch?AllField={}",
    "econjournals.com": "https://econjournals.com/index.php?action=results&search={}#search_results",
    "mdpi.com": "https://www.mdpi.com/search?sort=datedesc&view=default&query={}",
}

DEFAULT_TOPIC = (
    "Alignment Between AI Deployment Maturity and Leadership Readiness in Industry 5.0 "
    "Contexts: Implications for Trust, Resilience, and Value Realisation in UAE Retail Organisations"
)

DEFAULT_METADATA_TITLE = "Literature review scan"


@dataclass
class ReviewEntry:
    title: str
    first_author: str
    all_authors: str
    publication_year: str
    summary: str
    findings: List[str]
    gaps: List[str]
    relevance_score: str
    relevance_explanation: str
    pdf_url: str

    def relevance_level(self) -> str:
        try:
            score = float(self.relevance_score)
        except (ValueError, TypeError):
            return "Tier 2"
        return "Tier 1" if score >= 2 else "Tier 2"

    def badge_class(self) -> str:
        try:
            score = float(self.relevance_score)
        except (ValueError, TypeError):
            score = 1.0
        if score >= 2.5:
            return "relevance-5"
        if score >= 2.0:
            return "relevance-4"
        if score >= 1.5:
            return "relevance-3"
        return "relevance-2"


@dataclass
class DomainSummary:
    domain: str
    search_url: str
    found_links: List[str] = field(default_factory=list)
    downloaded_files: List[str] = field(default_factory=list)
    notes: str = ""


class ResearchAgentService:
    """Encapsulates the network, review, download, and summary logic for the research agent."""

    def __init__(
        self,
        title: str = DEFAULT_METADATA_TITLE,
        keywords: str = "",
        topic: Optional[str] = None,
        year_start: Optional[int] = None,
        year_end: Optional[int] = None,
        base_dir: Optional[Path] = None,
        search_patterns: Optional[Dict[str, str]] = None,
        delay_seconds: float = 3.0,
    ) -> None:
        self.topic = topic
        self.metadata_title = (title or DEFAULT_METADATA_TITLE).strip()
        self.keywords = keywords.strip()
        self.base_dir = base_dir or Path(__file__).resolve().parents[2]
        self.download_dir = self.base_dir / "Agent Downloaded articles"
        self.csv_summary = self.base_dir / "article_summary.csv"
        self.review_csv = self.base_dir / "papers_reviewed.csv"
        self.blocklist_file = self.base_dir / "blocked_domains.txt"
        self.selected_portals_file = self.base_dir / "selected_search_portals.txt"
        self.custom_portals_file = self.base_dir / "custom_search_portals.txt"
        self.default_search_patterns = search_patterns or DEFAULT_SEARCH_PATTERNS
        self.search_patterns = self._build_active_search_patterns(self.default_search_patterns)
        self.delay_seconds = delay_seconds
        current_year = datetime.date.today().year
        y0 = int(year_start) if year_start else current_year - 5
        y1 = int(year_end) if year_end else current_year
        self.year_start = min(y0, y1)
        self.year_end = max(y0, y1)
        self.blocked_domains: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        self.literature_csv = self.base_dir / "papers_literature_review.csv"
        self.literature_html = self.base_dir / "papers_literature_review.html"

        self.ensure_dirs()
        self.load_blocklist()

    def _normalize_portal(self, value: str) -> str:
        cleaned = (value or "").strip().lower()
        if cleaned.startswith("http://") or cleaned.startswith("https://"):
            return urlparse(cleaned).netloc or cleaned
        return cleaned

    def _read_portal_lines(self, path: Path) -> List[str]:
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8") as fh:
            return [line.strip() for line in fh if line.strip()]

    def _coerce_url_template(self, url: str) -> str:
        if "{}" in url:
            return url
        lowered = url.lower()
        if lowered.endswith(("q=", "query=", "search=", "keyword=", "keywords=", "term=")):
            return f"{url}{{}}"
        if "?" in url:
            return f"{url}&q={{}}"
        return f"{url.rstrip('/')}/search?q={{}}"

    def _resolve_selected_entry(
        self,
        entry: str,
        base_by_norm: Dict[str, Tuple[str, str]],
    ) -> Optional[Tuple[str, str]]:
        cleaned = entry.strip()
        if not cleaned:
            return None
        if cleaned in self.default_search_patterns:
            return cleaned, self.default_search_patterns[cleaned]
        normalized = self._normalize_portal(cleaned)
        if normalized in base_by_norm:
            return base_by_norm[normalized]
        if cleaned.startswith("http://") or cleaned.startswith("https://"):
            parsed = urlparse(cleaned)
            if parsed.netloc:
                return parsed.netloc, self._coerce_url_template(cleaned)
            return cleaned, self._coerce_url_template(cleaned)
        return cleaned, ""

    def _resolve_custom_entry(
        self,
        entry: str,
        base_by_norm: Dict[str, Tuple[str, str]],
    ) -> Optional[Tuple[str, str]]:
        cleaned = entry.strip()
        if not cleaned:
            return None
        if cleaned in self.default_search_patterns:
            return cleaned, self.default_search_patterns[cleaned]
        normalized = self._normalize_portal(cleaned)
        if normalized in base_by_norm:
            return base_by_norm[normalized]
        if cleaned.startswith("http://") or cleaned.startswith("https://"):
            parsed = urlparse(cleaned)
            domain = parsed.netloc or cleaned
            return domain, self._coerce_url_template(cleaned)
        return cleaned, ""

    def _build_active_search_patterns(
        self, base_patterns: Dict[str, str]
    ) -> Dict[str, str]:
        base_by_norm: Dict[str, Tuple[str, str]] = {}
        for domain, pattern in base_patterns.items():
            base_by_norm[self._normalize_portal(domain)] = (domain, pattern)

        selected_entries = self._read_portal_lines(self.selected_portals_file)
        if not selected_entries:
            selected_entries = list(base_patterns.keys())

        active: Dict[str, str] = {}
        for entry in selected_entries:
            resolved = self._resolve_selected_entry(entry, base_by_norm)
            if resolved is None:
                continue
            domain, pattern = resolved
            active[domain] = pattern

        custom_entries = self._read_portal_lines(self.custom_portals_file)
        for entry in custom_entries:
            resolved = self._resolve_custom_entry(entry, base_by_norm)
            if resolved is None:
                continue
            domain, pattern = resolved
            active[domain] = pattern

        if not active:
            LOGGER.warning(
                "No active portals resolved from selection files; defaulting to configured patterns."
            )
            return dict(base_patterns)
        return active

    def _compose_topic(self, title: str, keywords: str) -> str:
        components = [comp for comp in [title, keywords] if comp]
        return " ".join(components) if components else DEFAULT_TOPIC

    def ensure_dirs(self) -> None:
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def load_blocklist(self) -> None:
        if self.blocklist_file.exists():
            with self.blocklist_file.open("r", encoding="utf-8") as fh:
                for line in fh:
                    domain = line.strip()
                    if domain:
                        self.blocked_domains.add(domain)

    def save_blocklist(self) -> None:
        with self.blocklist_file.open("w", encoding="utf-8") as fh:
            for domain in sorted(self.blocked_domains):
                fh.write(f"{domain}\n")

    def _search_url(self, pattern: str) -> str:
        if not pattern:
            return ""
        encoded = quote_plus(self.topic or self._compose_topic(self.metadata_title, self.keywords))
        return pattern.format(encoded)

    def search_domain(self, domain: str, pattern: str) -> List[str]:
        if domain in self.blocked_domains:
            LOGGER.info("Skipping previously blocked domain %s", domain)
            return []
        url = self._search_url(pattern)
        if not url:
            return []
        LOGGER.info("Fetching %s", url)
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response else ""
            LOGGER.error("Search request failed (%s): %s", status, exc)
            if status == 403:
                self.blocked_domains.add(domain)
                self.save_blocklist()
            return []
        except Exception as exc:
            LOGGER.error("Search request error for %s: %s", domain, exc)
            return []
        soup = BeautifulSoup(response.text, "html.parser")
        links: Set[str] = set()
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            if href.startswith("/"):
                prefix = domain if domain.startswith("http") else f"https://{domain}"
                href = urljoin(prefix, href)
            links.add(href)
        LOGGER.info("Collected %d links from %s", len(links), domain)
        return sorted(links)

    def google_domain_search(self, domain: str) -> List[str]:
        LOGGER.info("Executing Google fallback for %s", domain)
        query = f"site:{domain} {self.topic or self.metadata_title}"
        year_low = self.year_start
        year_high = self.year_end
        tbs = f"cdr:1,cd_min:1/1/{year_low},cd_max:12/31/{year_high}"
        url = f"https://www.google.com/search?q={quote_plus(query)}&tbs={tbs}"
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
        except Exception as exc:
            LOGGER.error("Google fallback failed for %s: %s", domain, exc)
            return []
        soup = BeautifulSoup(response.text, "html.parser")
        links: Set[str] = set()
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            if href.startswith("/url?") and "q=" in href:
                import urllib.parse as up
                parsed = up.parse_qs(up.urlparse(href).query)
                candidates = parsed.get("q")
                if candidates:
                    href = candidates[0]
            if href.startswith("http"):
                links.add(href)
        LOGGER.info("Google fallback returned %d links for %s", len(links), domain)
        return sorted(links)

    def download_file(self, url: str) -> Optional[Path]:
        try:
            response = self.session.get(url, stream=True, timeout=30)
        except Exception as exc:
            LOGGER.error("Download failed for %s: %s", url, exc)
            return None
        content_type = response.headers.get("Content-Type", "")
        if "pdf" not in content_type.lower():
            return None
        filename = url.split("/")[-1].split("?")[0]
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        destination = self.download_dir / filename
        try:
            with destination.open("wb") as fh:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        fh.write(chunk)
            LOGGER.info("Saved PDF %s", destination)
            return destination
        except Exception as exc:
            LOGGER.error("Failed to write PDF %s: %s", destination, exc)
            return None

    def run_scholarly_search(self, limit: int = 10) -> List[str]:
        if scholarly is None:
            LOGGER.warning("scholarly dependency missing; skip Google Scholar search")
            return []
        links: List[str] = []
        try:
            publications = scholarly.search_pubs(
                self.topic or self.metadata_title,
                year_low=self.year_start,
            )
            for idx, pub in enumerate(publications):
                if idx >= limit:
                    break
                bib = scholarly.fill(pub)
                link = bib.get("eprint_url") or bib.get("url")
                if link:
                    links.append(link)
        except Exception as exc:
            LOGGER.error("scholarly search error: %s", exc)
        LOGGER.info("Scholarly search returned %d links", len(links))
        return links

    def run_agent_script(
        self,
        script_name: str,
        timeout: int = 900,
        env_overrides: Optional[Dict[str, str]] = None,
    ) -> Tuple[bool, str]:
        script_path = self.base_dir / script_name
        if not script_path.exists():
            message = f"{script_name} not found"
            LOGGER.error(message)
            return False, message
        try:
            run_env = os.environ.copy()
            if env_overrides:
                run_env.update({k: str(v) for k, v in env_overrides.items()})
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=self.base_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=run_env,
            )
            output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
            success = result.returncode == 0
            if success:
                LOGGER.info("Agent %s completed successfully", script_name)
            else:
                LOGGER.error("Agent %s failed: %s", script_name, result.stderr.strip())
            return success, output.strip()
        except Exception as exc:
            message = f"{script_name} execution error: {exc}"
            LOGGER.error(message)
            return False, message

    def load_reviewed_papers(self, path: Optional[Path] = None) -> List[ReviewEntry]:
        source = path or self.review_csv
        if not source.exists():
            return []
        df = pd.read_csv(source, dtype=str, encoding="utf-8", keep_default_na=False)
        entries: List[ReviewEntry] = []
        for row in df.to_dict(orient="records"):
            entries.append(
                ReviewEntry(
                    title=row.get("title", "").strip(),
                    first_author=row.get("first_author", "").strip(),
                    all_authors=row.get("all_authors", "").strip(),
                    publication_year=row.get("publication_year", ""),
                    summary=row.get("summary", ""),
                    findings=self._split_list_field(row.get("key_findings", "")),
                    gaps=self._split_list_field(row.get("research_gaps", "")),
                    relevance_score=row.get("relevance_score", ""),
                    relevance_explanation=row.get("relevance_explanation", ""),
                    pdf_url=row.get("pdf_url", ""),
                )
            )
        return entries

    def _split_list_field(self, value: str) -> List[str]:
        return [line.strip(" â€¢•") for line in value.replace("\r", "").splitlines() if line.strip()]

    def _build_literature_records(self, summaries: List[DomainSummary]) -> List[Dict[str, str]]:
        header = ["domain", "search_url", "found_links", "downloaded_files", "notes"]
        records: List[Dict[str, str]] = []
        stamp = datetime.datetime.utcnow().isoformat()
        for summary in summaries:
            records.append(
                {
                    "domain": summary.domain,
                    "search_url": summary.search_url,
                    "found_links": ";".join(summary.found_links),
                    "downloaded_files": ";".join(summary.downloaded_files),
                    "notes": summary.notes,
                    "generated_at": stamp,
                }
            )
        return records

    def _append_summary(self, summary: DomainSummary) -> None:
        header = ["domain", "search_url", "found_links", "downloaded_files", "notes"]
        new_file = not self.csv_summary.exists()
        with self.csv_summary.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if new_file:
                writer.writerow(header)
            writer.writerow(
                [
                    summary.domain,
                    summary.search_url,
                    ";".join(summary.found_links),
                    ";".join(summary.downloaded_files),
                    summary.notes,
                ]
            )

    def _build_review_stats(self, entries: List[ReviewEntry]) -> Dict[str, str]:
        total = len(entries)
        unique_authors = len({entry.first_author for entry in entries if entry.first_author})
        return {
            "total_papers": str(total),
            "unique_authors": str(unique_authors),
            "generated_at": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        }

    def _render_paper_html(self, entry: ReviewEntry) -> str:
        findings_html = "".join(f"<li>{html_lib.escape(item)}</li>" for item in entry.findings) or "<li>No findings captured.</li>"
        gaps_html = "".join(f"<li>{html_lib.escape(item)}</li>" for item in entry.gaps) or "<li>No gaps captured.</li>"
        return f"""
        <div class="paper-entry">
          <div class="paper-title">{html_lib.escape(entry.title)}</div>
          <div class="paper-metadata">
            {html_lib.escape(entry.all_authors or entry.first_author)} &middot; {html_lib.escape(entry.publication_year)}
          </div>
          <span class="relevance-badge {entry.badge_class()}">
            Relevance {html_lib.escape(entry.relevance_score or "1")}
          </span>
          <div class="summary">{html_lib.escape(entry.summary)}</div>
          <div class="findings">
            <h4>Key findings</h4>
            <ul>{findings_html}</ul>
          </div>
          <div class="gaps">
            <h4>Research gaps</h4>
            <ul>{gaps_html}</ul>
          </div>
          <a class="pdf-link" href="{html_lib.escape(entry.pdf_url)}" target="_blank" rel="noopener noreferrer">View PDF</a>
        </div>
        """

    def _build_review_html(self, entries: List[ReviewEntry]) -> str:
        stats = self._build_review_stats(entries)
        tiers: Dict[str, List[ReviewEntry]] = {}
        for entry in entries:
            tiers.setdefault(entry.relevance_level(), []).append(entry)
        tier_content = "".join(
            f"<div class='tier-section'><div class='tier-header'>{html_lib.escape(tier)}</div>"
            + "".join(self._render_paper_html(entry) for entry in entries_list)
            + "</div>"
            for tier, entries_list in tiers.items()
        )
        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="UTF-8">
          <meta name="viewport" content="width=device-width, initial-scale=1.0">
          <title>{html_lib.escape(self.metadata_title or "Literature Review")}</title>
          <style>
            * {{margin: 0; padding: 0; box-sizing: border-box;}}
            body {{
              font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
              line-height: 1.7;
              color: #333;
              background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
              padding: 20px;
            }}
            .container {{
              max-width: 950px;
              margin: 0 auto;
              background: white;
              border-radius: 12px;
              box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
              padding: 40px;
            }}
            header {{
              border-bottom: 3px solid #2c3e50;
              padding-bottom: 20px;
              margin-bottom: 30px;
            }}
            h1 {{
              color: #2c3e50;
              font-size: 2.2em;
              margin-bottom: 10px;
            }}
            .meta {{
              color: #7f8c8d;
              font-size: 0.95em;
            }}
            .executive-summary {{
              background: #ecf0f1;
              padding: 20px;
              border-left: 4px solid #3498db;
              margin: 20px 0;
              border-radius: 4px;
            }}
            .stats {{
              display: grid;
              grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
              gap: 15px;
              margin: 20px 0;
            }}
            .stat-card {{
              background: #3498db;
              color: white;
              padding: 15px;
              border-radius: 4px;
              text-align: center;
            }}
            .stat-card .number {{
              font-size: 1.8em;
              font-weight: bold;
            }}
            .stat-card .label {{
              font-size: 0.9em;
              margin-top: 5px;
            }}
            h2 {{
              color: #2c3e50;
              font-size: 1.8em;
              margin-top: 40px;
              margin-bottom: 20px;
              border-bottom: 2px solid #3f66cc;
              padding-bottom: 10px;
            }}
            .paper-entry {{
              background: #f9f9f9;
              padding: 20px;
              margin: 20px 0;
              border-left: 4px solid #3498db;
              border-radius: 4px;
            }}
            .paper-title {{
              color: #2c3e50;
              font-size: 1.2em;
              font-weight: bold;
              margin-bottom: 10px;
            }}
            .paper-metadata {{
              color: #7f8c8d;
              font-size: 0.95em;
              margin: 10px 0;
            }}
            .relevance-badge {{
              display: inline-block;
              background: #5f7fd6;
              color: white;
              padding: 5px 12px;
              border-radius: 20px;
              font-size: 0.9em;
              margin: 10px 0;
            }}
            .relevance-5 {{ background: #27ae60; }}
            .relevance-4 {{ background: #3f66cc; }}
            .relevance-3 {{ background: #5f7fd6; }}
            .relevance-2 {{ background: #7e98e0; }}
            .summary {{
              background: white;
              padding: 12px;
              border-left: 3px solid #3498db;
              margin: 10px 0;
              font-style: italic;
              color: #555;
            }}
            .findings, .gaps {{
              margin: 15px 0;
            }}
            .findings h4, .gaps h4 {{
              color: #34495e;
              margin-bottom: 8px;
              font-size: 1em;
            }}
            .findings ul, .gaps ul {{
              margin-left: 20px;
            }}
            .findings li, .gaps li {{
              margin: 5px 0;
            }}
            .pdf-link {{
              display: inline-block;
              background: #3498db;
              color: white;
              padding: 8px 16px;
              border-radius: 4px;
              text-decoration: none;
              margin-top: 10px;
              font-size: 0.95em;
            }}
            .pdf-link:hover {{
              background: #2980b9;
            }}
            .tier-section {{
              margin: 30px 0;
            }}
            .tier-header {{
              background: #34495e;
              color: white;
              padding: 12px 15px;
              border-radius: 4px;
              margin-bottom: 15px;
              font-size: 1.1em;
            }}
            footer {{
              text-align: center;
              color: #95a5a6;
              font-size: 0.9em;
              margin-top: 40px;
            }}
          </style>
        </head>
        <body>
          <div class="container">
            <header>
              <h1>{html_lib.escape(self.metadata_title or "Literature Review")}</h1>
              <p class="meta">Keywords: {html_lib.escape(self.keywords or "N/A")}</p>
            </header>
            <div class="executive-summary">
              <p>
                Generated {stats['generated_at']} · {stats['total_papers']} papers reviewed.
                Built around "{html_lib.escape(self.metadata_title)}".
              </p>
            </div>
            <div class="stats">
              <div class="stat-card">
                <div class="number">{stats['total_papers']}</div>
                <div class="label">Papers reviewed</div>
              </div>
              <div class="stat-card">
                <div class="number">{stats['unique_authors']}</div>
                <div class="label">Unique lead authors</div>
              </div>
              <div class="stat-card">
                <div class="number">{stats['total_papers']}</div>
                <div class="label">Rich summaries</div>
              </div>
            </div>
            <h2>Tiered papers</h2>
            {tier_content}
            <footer>Generated by Research Agent · {stats['generated_at']}</footer>
          </div>
        </body>
        </html>
        """
        return textwrap.dedent(html)

    def generate_literature_outputs(
        self, summaries: List[DomainSummary], review_entries: Optional[List[ReviewEntry]] = None
    ) -> Tuple[Path, Path]:
        fields = [
            "title",
            "keywords",
            "domain",
            "search_url",
            "link_count",
            "pdf_count",
            "notes",
            "found_links",
            "downloaded_files",
            "generated_at",
        ]
        records = self._build_literature_records(summaries)
        df = pd.DataFrame(records, columns=fields)
        df.to_csv(self.literature_csv, index=False)
        entries = review_entries or self.load_reviewed_papers()
        html = self._build_review_html(entries) if entries else "<html><body><p>No reviewed papers yet.</p></body></html>"
        self.literature_html.write_text(html, encoding="utf-8")
        return self.literature_csv, self.literature_html

    def scan_all_domains(
        self,
        use_google_fallback: bool = True,
        use_scholar_fallback: bool = True,
        domain_limit: Optional[int] = None,
    ) -> List[DomainSummary]:
        summaries: List[DomainSummary] = []
        scholarly_links_cache: Optional[List[str]] = None
        for idx, (domain, pattern) in enumerate(self.search_patterns.items()):
            if domain_limit and idx >= domain_limit:
                break
            links = self.search_domain(domain, pattern)
            notes = ""
            normalized_domain = self._normalize_portal(domain)

            # Use Google Scholar search directly when the selected portal is Scholar.
            if not links and normalized_domain == "scholar.google.com":
                if scholarly_links_cache is None:
                    scholarly_links_cache = self.run_scholarly_search(limit=25)
                links = scholarly_links_cache
                if links:
                    notes = "Google Scholar search"

            if not links and use_google_fallback:
                notes = "fallback to Google search"
                links = self.google_domain_search(domain)

            if not links and use_scholar_fallback:
                if scholarly_links_cache is None:
                    scholarly_links_cache = self.run_scholarly_search(limit=25)
                links = scholarly_links_cache
                if links:
                    notes = (notes + "; " if notes else "") + "fallback to Google Scholar"
            downloaded_paths: List[str] = []
            for link in links:
                if link.lower().endswith(".pdf"):
                    path = self.download_file(link)
                    if path:
                        downloaded_paths.append(str(path))
            summary = DomainSummary(
                domain=domain,
                search_url=self._search_url(pattern),
                found_links=links,
                downloaded_files=downloaded_paths,
                notes=notes,
            )
            self._append_summary(summary)
            summaries.append(summary)
            time.sleep(self.delay_seconds)
        return summaries
