"""Reviewer Agent: Detailed analysis and synthesis of research papers.

Usage:
    python reviewer_agent.py

Dependencies:
    (none additional)

Description:
    Reads papers.csv and produces a detailed analysis CSV with:
    - Authors (separate column)
    - Publication Year (separate column)
    - Summary (2-3 sentences)
    - Key Findings (bullet points)
    - Research Gaps (identified limitations/future work)
    - Relevance Score (1-5) + Relevance Explanation
    
    Output: papers_reviewed.csv
"""

import os
import csv
import re
import sys
import io

# ── Force UTF-8 output on Windows to handle international paper titles ────────
# MUST be after "import sys" and "import io" — fixes Greek letters, accents, etc.
if hasattr(sys.stdout, 'buffer') and sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'buffer') and sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
# ─────────────────────────────────────────────────────────────────────────────


# Research topic keywords
USER_TOPIC = (
    "Alignment Between AI Deployment Maturity and Leadership Readiness in Industry 5.0 Contexts: Implications for Trust, Resilience, and Value Realisation in UAE Retail sector."
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_CSV = os.path.join(BASE_DIR, "papers.csv")
OUTPUT_CSV = os.path.join(BASE_DIR, "papers_reviewed.csv")


def extract_summary(abstract: str, max_sentences: int = 3) -> str:
    """Extract 2-3 sentence summary from abstract."""
    if not abstract:
        return ""
    
    # Split by periods, keep sentences with reasonable length
    sentences = re.split(r'(?<=[.!?])\s+', abstract)
    summary_sents = []
    
    for sent in sentences:
        if len(sent.strip()) > 20:  # meaningful sentence
            summary_sents.append(sent.strip())
        if len(summary_sents) >= max_sentences:
            break
    
    return " ".join(summary_sents)


def extract_key_findings(abstract: str) -> str:
    """Extract key findings from abstract."""
    if not abstract:
        return ""
    
    findings = []
    
    # Look for sentences containing result/finding keywords
    result_keywords = [
        "findings show",
        "results indicate",
        "study found",
        "demonstrates",
        "reveals",
        "suggests",
        "shows that",
        "identified",
        "conclude",
    ]
    
    sentences = re.split(r'(?<=[.!?])\s+', abstract)
    
    for sent in sentences:
        sent_lower = sent.lower()
        if any(kw in sent_lower for kw in result_keywords):
            findings.append("• " + sent.strip())
    
    # If no explicit findings, extract from conclusion-like sentences
    if not findings:
        for sent in sentences[-3:]:  # Last few sentences often contain conclusions
            if len(sent.strip()) > 30:
                findings.append("• " + sent.strip())
    
    return "\n".join(findings[:3])  # Max 3 findings


def identify_research_gaps(abstract: str) -> str:
    """Identify research gaps from abstract."""
    if not abstract:
        return ""
    
    gaps = []
    
    # Look for gap indicators
    gap_keywords = [
        "limited",
        "unclear",
        "gap",
        "future research",
        "further study",
        "understudied",
        "missing",
        "lack of",
        "remains unclear",
        "little known",
        "not well understood",
    ]
    
    sentences = re.split(r'(?<=[.!?])\s+', abstract)
    
    for sent in sentences:
        sent_lower = sent.lower()
        if any(kw in sent_lower for kw in gap_keywords):
            gaps.append("• " + sent.strip())
    
    return "\n".join(gaps[:2])  # Max 2 gaps


def calculate_relevance(title: str, abstract: str, authors: str) -> tuple:
    """Calculate relevance score (1-5) with weighted keyword matching."""

    full_text = f"{title} {abstract}".lower()
    title_text = title.lower()

    # Tier 1: Core dissertation topics (strongest signal)
    core_keywords = [
        "ai maturity", "ai deployment", "leadership readiness",
        "industry 5.0", "organisational readiness", "organizational readiness",
        "ai governance", "human-centric ai", "value realisation", "value realization",
        "socio-technical", "ai capability", "responsible ai", "decision augmentation",
        "digital transformation", "digital leadership", "organisational performance", "organizational performance",
            "retail transformation", "uae retail", "emerging leadership models", "strategic alignment", "organisational change", "organizational change",
            "technology adoption", "innovation management", "organisational resilience", "organizational resilience", "organisational trust", "organizational trust", "transformation leadership", 
            "technology-human alignment", "ai-enabled organisations", "ai-enabled organizations", "ai-mediated leadership", "ai-mediated organizations", "ai-mediated organisations", 
            "ai adoption", "machine learning transformation", "human-centric organizations", "human-centric organisations", "organisational change management", "organizational change management",
            

    ]

    # Tier 2: Strongly related topics
    strong_keywords = [
        "leadership", "readiness", "maturity", "digital transformation",
        "change management", "trust", "resilience", "adoption",
        "retail", "uae", "artificial intelligence", "machine learning",
        "transformation", "strategic alignment", "organisational change",
        "digital leadership", "technology adoption", "innovation",
    ]

    score = 0
    matched = []

    # Title matches (strongest signal — worth more)
    for kw in core_keywords:
        if kw in title_text:
            score += 3
            matched.append(f"{kw} (title)")

    for kw in strong_keywords:
        if kw in title_text:
            score += 2
            matched.append(f"{kw} (title)")

    # Abstract matches
    for kw in core_keywords:
        if kw in full_text and f"{kw} (title)" not in matched:
            score += 2
            matched.append(kw)

    for kw in strong_keywords:
        if kw in full_text and f"{kw} (title)" not in matched:
            score += 1
            matched.append(kw)

    # Normalize to 1-5 scale
    if score == 0:
        final_score = 1
    elif score <= 2:
        final_score = 2
    elif score <= 4:
        final_score = 3
    elif score <= 7:
        final_score = 4
    else:
        final_score = 5

    if matched:
        explanation = f"Matches {len(matched)} indicators: {', '.join(matched[:4])}"
    else:
        explanation = "Tangentially related to AI/business transformation"

    return final_score, explanation


def review_papers():
    """Read papers.csv and produce detailed reviews."""
    
    if not os.path.exists(INPUT_CSV):
        print(f"[reviewer] ERROR: {INPUT_CSV} not found")
        return 1
    
    papers = []
    print("[reviewer] reading papers.csv...")
    
    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        papers = list(reader)
    if not papers:
        print("[reviewer] ERROR: papers.csv is empty")
        return 2
    
    print(f"[reviewer] found {len(papers)} papers")
    print("[reviewer] analyzing each paper...")
    
    reviewed = []
    for i, paper in enumerate(papers, 1):
        title = paper.get("title", "")
        abstract = paper.get("abstract", "")
        authors = paper.get("authors", "")
        year = paper.get("published", "").split("-")[0] if paper.get("published") else ""
        
        # Parse authors
        author_list = [a.strip() for a in authors.split(";") if a.strip()]
        first_author = author_list[0] if author_list else "Unknown"
        
        # Extract components
        summary = extract_summary(abstract)
        key_findings = extract_key_findings(abstract)
        research_gaps = identify_research_gaps(abstract)
        relevance_score, relevance_explanation = calculate_relevance(title, abstract, authors)
        
        reviewed.append({
            "title": title,
            "first_author": first_author,
            "num_authors": len(author_list),
            "all_authors": authors,
            "publication_year": year,
            "summary": summary,
            "key_findings": key_findings,
            "research_gaps": research_gaps,
            "relevance_score": relevance_score,
            "relevance_explanation": relevance_explanation,
            "pdf_url": paper.get("pdf_url", ""),
        })
        
        print(f"[reviewer] processed {i}/{len(papers)}: {title[:60]}...")
            
    # Write output
    fieldnames = [
        "title",
        "first_author",
        "num_authors",
        "all_authors",
        "publication_year",
        "summary",
        "key_findings",
        "research_gaps",
        "relevance_score",
        "relevance_explanation",
        "pdf_url",
    ]
    
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reviewed)
    
    print(f"[reviewer] saved detailed reviews to papers_reviewed.csv")
    
    # Print summary stats
    avg_relevance = sum(int(p["relevance_score"]) for p in reviewed) / len(reviewed)
    high_relevance = sum(1 for p in reviewed if int(p["relevance_score"]) >= 4)
    
    print(f"\n[reviewer] SUMMARY:")
    print(f"  Total papers: {len(reviewed)}")
    print(f"  Average relevance: {avg_relevance:.1f}/5.0")
    print(f"  Highly relevant (4-5): {high_relevance}")
    print(f"\n[reviewer] Results: {OUTPUT_CSV}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(review_papers())
    except Exception as e:
        print(f"[reviewer] ERROR: {e}")
        import traceback
        traceback.print_exc()
        raise SystemExit(3)
