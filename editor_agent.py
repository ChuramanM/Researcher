"""Editor Agent: Professional formatting of research paper reviews.

Usage:
    python editor_agent.py

Dependencies:
    (none additional)

Description:
    Transforms papers_reviewed.csv into professionally formatted documents:
    1. Markdown file (papers_literature_review.md) - for documentation
    2. HTML file (papers_literature_review.html) - for web viewing
    
    Features:
    - Organized by relevance score (5/5 first)
    - Professional doctoral-level formatting
    - Table of contents
    - Clear section hierarchy
    - Formatted key findings and research gaps
    - Clickable PDF links
    - Executive summary statistics
"""

import os
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_CSV = os.path.join(BASE_DIR, "papers_reviewed.csv")
OUTPUT_MD = os.path.join(BASE_DIR, "papers_literature_review.md")
OUTPUT_HTML = os.path.join(BASE_DIR, "papers_literature_review.html")


def load_papers():
    """Load and sort papers by relevance."""
    papers = []
    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        papers = list(reader)
    
    # Sort by relevance score (descending), then by year (descending)
    papers.sort(
        key=lambda x: (int(x["relevance_score"]), x["publication_year"]),
        reverse=True
    )
    return papers


def generate_markdown(papers):
    """Generate professional markdown document."""
    
    content = []
    content.append("# Literature Review: AI Deployment Maturity & Leadership Readiness in Industry 5.0")
    content.append("")
    content.append(f"**Compiled:** {datetime.now().strftime('%B %d, %Y')}")
    content.append("")
    content.append("---")
    content.append("")
    
    # Executive Summary
    content.append("## Executive Summary")
    content.append("")
    total = len(papers)
    score_5 = sum(1 for p in papers if int(p["relevance_score"]) == 5)
    score_4 = sum(1 for p in papers if int(p["relevance_score"]) == 4)
    avg_score = sum(int(p["relevance_score"]) for p in papers) / total
    
    content.append(f"This comprehensive literature review synthesizes **{total} peer-reviewed papers** addressing")
    content.append("AI deployment maturity, leadership readiness, and organizational transformation in the")
    content.append("context of Industry 5.0.")
    content.append("")
    content.append("**Key Statistics:**")
    content.append(f"- **Total Papers Reviewed:** {total}")
    content.append(f"- **Highly Relevant (5/5):** {score_5} papers")
    content.append(f"- **Very Relevant (4/5):** {score_4} papers")
    content.append(f"- **Average Relevance Score:** {avg_score:.2f}/5.0")
    content.append("")
    content.append("---")
    content.append("")
    
    # Table of Contents
    content.append("## Table of Contents")
    content.append("")
    content.append("### Highest Priority Papers (Relevance 5/5)")
    for i, p in enumerate([x for x in papers if int(x["relevance_score"]) == 5][:15], 1):
        content.append(f"{i}. {p['title']}")
    content.append("")
    content.append("### High Priority Papers (Relevance 4/5)")
    for i, p in enumerate([x for x in papers if int(x["relevance_score"]) == 4][:10], 1):
        content.append(f"{i}. {p['title']}")
    content.append("")
    content.append("---")
    content.append("")
    
    # Detailed Reviews by Score
    current_score = None
    paper_num = 1
    
    for paper in papers:
        score = int(paper["relevance_score"])
        
        if score != current_score:
            current_score = score
            paper_num = 1
            if current_score == 5:
                content.append("## Tier 1: Highly Relevant Papers (5/5)")
            elif current_score == 4:
                content.append("## Tier 2: Very Relevant Papers (4/5)")
            elif current_score == 3:
                content.append("## Tier 3: Moderately Relevant Papers (3/5)")
            else:
                content.append("## Tier 4: Supporting Papers (≤2/5)")
            content.append("")
        
        # Paper entry
        content.append(f"### {paper_num}. {paper['title']}")
        content.append("")
        
        # Metadata
        authors = paper["all_authors"] if paper["all_authors"] else "Author information not available"
        year = paper["publication_year"] if paper["publication_year"] else "Publication year not specified"
        content.append(f"**Authors:** {authors}")
        content.append(f"**Publication Year:** {year}")
        content.append(f"**Relevance Score:** ⭐ {score}/5 — {paper['relevance_explanation']}")
        content.append("")
        
        # Summary
        if paper["summary"]:
            content.append("**Abstract Summary:**")
            content.append(f"> {paper['summary']}")
            content.append("")
        
        # Key Findings
        if paper["key_findings"]:
            content.append("**Key Findings:**")
            for line in paper["key_findings"].split("\n"):
                if line.strip():
                    content.append(f"  {line}")
            content.append("")
        
        # Research Gaps
        if paper["research_gaps"]:
            content.append("**Identified Research Gaps:**")
            for line in paper["research_gaps"].split("\n"):
                if line.strip():
                    content.append(f"  {line}")
            content.append("")
        
        # PDF Link
        if paper["pdf_url"]:
            content.append(f"**Access Paper:** [Open PDF]({paper['pdf_url']})")
        else:
            content.append("**Access Paper:** PDF link not available (check institutional database)")
        
        content.append("")
        content.append("---")
        content.append("")
        
        paper_num += 1
    
    # Conclusion
    content.append("## Thematic Analysis")
    content.append("")
    content.append("### Recurring Themes Across Literature")
    content.append("")
    content.append("1. **Human-Centric AI Integration** - Consistent emphasis on balancing technological")
    content.append("   advancement with human welfare and dignity in Industry 5.0 contexts.")
    content.append("")
    content.append("2. **Leadership Transformation** - Critical role of transformational and adaptive")
    content.append("   leadership in facilitating AI adoption and organizational readiness.")
    content.append("")
    content.append("3. **Trust & Explainability** - Growing importance of trustworthy, explainable AI")
    content.append("   systems for organizational adoption and employee confidence.")
    content.append("")
    content.append("4. **Organizational Resilience** - AI-driven systems must enhance rather than")
    content.append("   diminish organizational resilience and sustainability.")
    content.append("")
    content.append("5. **Maturity Models** - Development and application of AI maturity frameworks to")
    content.append("   assess organizational readiness for digital transformation.")
    content.append("")
    content.append("---")
    content.append("")
    content.append(f"**Document Generated:** {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}")
    
    return "\n".join(content)


def generate_html(papers):
    """Generate professional HTML document."""
    
    html = []
    html.append("<!DOCTYPE html>")
    html.append("<html lang=\"en\">")
    html.append("<head>")
    html.append("  <meta charset=\"UTF-8\">")
    html.append("  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">")
    html.append("  <title>Literature Review: AI & Leadership in Industry 5.0</title>")
    html.append("  <style>")
    html.append("""
    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }
    
    body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        line-height: 1.7;
        color: #333;
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 20px;
    }
    
    .container {
        max-width: 900px;
        margin: 0 auto;
        background: white;
        border-radius: 8px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
        padding: 40px;
    }
    
    header {
        border-bottom: 3px solid #2c3e50;
        padding-bottom: 20px;
        margin-bottom: 30px;
    }
    
    h1 {
        color: #2c3e50;
        font-size: 2.2em;
        margin-bottom: 10px;
    }
    
    .meta {
        color: #7f8c8d;
        font-size: 0.95em;
    }
    
    .executive-summary {
        background: #ecf0f1;
        padding: 20px;
        border-left: 4px solid #3498db;
        margin: 20px 0;
        border-radius: 4px;
    }
    
    .stats {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 15px;
        margin: 20px 0;
    }
    
    .stat-card {
        background: #3498db;
        color: white;
        padding: 15px;
        border-radius: 4px;
        text-align: center;
    }
    
    .stat-card .number {
        font-size: 1.8em;
        font-weight: bold;
    }
    
    .stat-card .label {
        font-size: 0.9em;
        margin-top: 5px;
    }
    
    h2 {
        color: #2c3e50;
        font-size: 1.8em;
        margin-top: 40px;
        margin-bottom: 20px;
        border-bottom: 2px solid #e74c3c;
        padding-bottom: 10px;
    }
    
    h3 {
        color: #34495e;
        font-size: 1.3em;
        margin-top: 25px;
        margin-bottom: 15px;
    }
    
    .paper-entry {
        background: #f9f9f9;
        padding: 20px;
        margin: 20px 0;
        border-left: 4px solid #3498db;
        border-radius: 4px;
    }
    
    .paper-title {
        color: #2c3e50;
        font-size: 1.2em;
        font-weight: bold;
        margin-bottom: 10px;
    }
    
    .paper-metadata {
        color: #7f8c8d;
        font-size: 0.95em;
        margin: 10px 0;
    }
    
    .relevance-badge {
        display: inline-block;
        background: #f39c12;
        color: white;
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.9em;
        margin: 10px 0;
    }
    
    .relevance-5 { background: #27ae60; }
    .relevance-4 { background: #f39c12; }
    .relevance-3 { background: #e67e22; }
    .relevance-2 { background: #e74c3c; }
    
    .summary {
        background: white;
        padding: 12px;
        border-left: 3px solid #3498db;
        margin: 10px 0;
        font-style: italic;
        color: #555;
    }
    
    .findings, .gaps {
        margin: 15px 0;
    }
    
    .findings h4, .gaps h4 {
        color: #34495e;
        margin-bottom: 8px;
        font-size: 1em;
    }
    
    .findings ul, .gaps ul {
        margin-left: 20px;
    }
    
    .findings li, .gaps li {
        margin: 5px 0;
    }
    
    .pdf-link {
        display: inline-block;
        background: #3498db;
        color: white;
        padding: 8px 16px;
        border-radius: 4px;
        text-decoration: none;
        margin-top: 10px;
        font-size: 0.95em;
    }
    
    .pdf-link:hover {
        background: #2980b9;
    }
    
    .tier-section {
        margin: 30px 0;
    }
    
    .tier-header {
        background: #34495e;
        color: white;
        padding: 12px 15px;
        border-radius: 4px;
        margin-bottom: 15px;
        font-size: 1.1em;
    }
    
    .hr {
        border: 0;
        height: 1px;
        background: #ecf0f1;
        margin: 30px 0;
    }
    
    footer {
        text-align: center;
        color: #95a5a6;
        font-size: 0.9em;
        margin-top: 40px;
        padding-top: 20px;
        border-top: 1px solid #ecf0f1;
    }
    
    @media (max-width: 768px) {
        .container {
            padding: 20px;
        }
        h1 {
            font-size: 1.6em;
        }
        .stats {
            grid-template-columns: 1fr;
        }
    }
    """)
    html.append("  </style>")
    html.append("</head>")
    html.append("<body>")
    html.append("  <div class=\"container\">")
    
    # Header
    html.append("    <header>")
    html.append("      <h1>Literature Review</h1>")
    html.append("      <p style=\"font-size: 1.1em; color: #34495e; margin-top: 10px;\">AI Deployment Maturity &amp; Leadership Readiness in Industry 5.0</p>")
    html.append(f"      <p class=\"meta\">Compiled on {datetime.now().strftime('%B %d, %Y')}</p>")
    html.append("    </header>")
    
    # Executive Summary
    total = len(papers)
    score_5 = sum(1 for p in papers if int(p["relevance_score"]) == 5)
    score_4 = sum(1 for p in papers if int(p["relevance_score"]) == 4)
    avg_score = sum(int(p["relevance_score"]) for p in papers) / total
    
    html.append("    <div class=\"executive-summary\">")
    html.append("      <h2>Executive Summary</h2>")
    html.append(f"      <p>This comprehensive literature review synthesizes <strong>{total} peer-reviewed papers</strong> addressing AI deployment maturity, leadership readiness, and organizational transformation in the context of Industry 5.0.</p>")
    html.append("")
    html.append("      <div class=\"stats\">")
    html.append(f"        <div class=\"stat-card\"><div class=\"number\">{total}</div><div class=\"label\">Papers Reviewed</div></div>")
    html.append(f"        <div class=\"stat-card\"><div class=\"number\">{score_5}</div><div class=\"label\">Highly Relevant (5/5)</div></div>")
    html.append(f"        <div class=\"stat-card\"><div class=\"number\">{score_4}</div><div class=\"label\">Very Relevant (4/5)</div></div>")
    html.append(f"        <div class=\"stat-card\"><div class=\"number\">{avg_score:.2f}</div><div class=\"label\">Avg. Relevance Score</div></div>")
    html.append("      </div>")
    html.append("    </div>")
    
    html.append("    <hr class=\"hr\">")
    
    # Papers by relevance
    current_score = None
    paper_num = 1
    
    for paper in papers:
        score = int(paper["relevance_score"])
        
        if score != current_score:
            current_score = score
            paper_num = 1
            if current_score == 5:
                html.append("    <div class=\"tier-section\">")
                html.append("      <div class=\"tier-header\">Tier 1: Highly Relevant Papers (5/5)</div>")
            elif current_score == 4:
                html.append("    </div>")
                html.append("    <div class=\"tier-section\">")
                html.append("      <div class=\"tier-header\">Tier 2: Very Relevant Papers (4/5)</div>")
            elif current_score == 3:
                html.append("    </div>")
                html.append("    <div class=\"tier-section\">")
                html.append("      <div class=\"tier-header\">Tier 3: Moderately Relevant Papers (3/5)</div>")
            else:
                html.append("    </div>")
                html.append("    <div class=\"tier-section\">")
                html.append("      <div class=\"tier-header\">Tier 4: Supporting Papers (≤2/5)</div>")
        
        # Paper entry
        html.append("      <div class=\"paper-entry\">")
        html.append(f"        <div class=\"paper-title\">{paper_num}. {paper['title']}</div>")
        
        authors = paper["all_authors"] if paper["all_authors"] else "Author information not available"
        year = paper["publication_year"] if paper["publication_year"] else "N/A"
        html.append(f"        <div class=\"paper-metadata\"><strong>Authors:</strong> {authors}</div>")
        html.append(f"        <div class=\"paper-metadata\"><strong>Year:</strong> {year}</div>")
        
        html.append(f"        <div><span class=\"relevance-badge relevance-{score}\">{score}/5 Relevance</span></div>")
        html.append(f"        <p><em>{paper['relevance_explanation']}</em></p>")
        
        if paper["summary"]:
            html.append(f"        <div class=\"summary\">{paper['summary']}</div>")
        
        if paper["key_findings"]:
            html.append("        <div class=\"findings\">")
            html.append("          <h4>Key Findings:</h4>")
            html.append("          <ul>")
            for line in paper["key_findings"].split("\n"):
                if line.strip():
                    clean_line = line.replace("• ", "").strip()
                    html.append(f"            <li>{clean_line}</li>")
            html.append("          </ul>")
            html.append("        </div>")
        
        if paper["research_gaps"]:
            html.append("        <div class=\"gaps\">")
            html.append("          <h4>Research Gaps Identified:</h4>")
            html.append("          <ul>")
            for line in paper["research_gaps"].split("\n"):
                if line.strip():
                    clean_line = line.replace("• ", "").strip()
                    html.append(f"            <li>{clean_line}</li>")
            html.append("          </ul>")
            html.append("        </div>")
        
        if paper["pdf_url"]:
            html.append(f"        <a href=\"{paper['pdf_url']}\" target=\"_blank\" class=\"pdf-link\">Access PDF</a>")
        
        html.append("      </div>")
        paper_num += 1
    
    html.append("    </div>")
    html.append("    <hr class=\"hr\">")
    
    # Thematic Analysis
    html.append("    <h2>Thematic Analysis</h2>")
    html.append("    <h3>Recurring Themes Across Literature</h3>")
    html.append("    <ul style=\"margin-left: 20px; line-height: 2;\">")
    html.append("      <li><strong>Human-Centric AI Integration</strong> - Consistent emphasis on balancing technological advancement with human welfare and dignity in Industry 5.0 contexts.</li>")
    html.append("      <li><strong>Leadership Transformation</strong> - Critical role of transformational and adaptive leadership in facilitating AI adoption and organizational readiness.</li>")
    html.append("      <li><strong>Trust & Explainability</strong> - Growing importance of trustworthy, explainable AI systems for organizational adoption and employee confidence.</li>")
    html.append("      <li><strong>Organizational Resilience</strong> - AI-driven systems must enhance rather than diminish organizational resilience and sustainability.</li>")
    html.append("      <li><strong>Maturity Models</strong> - Development and application of AI maturity frameworks to assess organizational readiness for digital transformation.</li>")
    html.append("    </ul>")
    
    html.append("    <footer>")
    html.append(f"      <p>Document automatically generated on {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</p>")
    html.append("      <p>For inquiries or updates, refer to the original papers_reviewed.csv file.</p>")
    html.append("    </footer>")
    
    html.append("  </div>")
    html.append("</body>")
    html.append("</html>")
    
    return "\n".join(html)


def main():
    print("[editor] reading papers_reviewed.csv...")
    papers = load_papers()
    print(f"[editor] loaded {len(papers)} papers")
    
    print("[editor] generating markdown document...")
    md_content = generate_markdown(papers)
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"[editor] saved to {OUTPUT_MD}")
    
    print("[editor] generating HTML document...")
    html_content = generate_html(papers)
    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[editor] saved to {OUTPUT_HTML}")
    
    print("\n[editor] COMPLETE!")
    print(f"[editor] Markdown: papers_literature_review.md")
    print(f"[editor] HTML: papers_literature_review.html (open in browser)")


if __name__ == "__main__":
    main()
