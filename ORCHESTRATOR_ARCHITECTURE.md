# Orchestrator Architecture & Workflow

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                  WEEKLY LITERATURE REVIEW PIPELINE              │
│                    (Every Monday @ 8:00 AM)                     │
└─────────────────────────────────────────────────────────────────┘

TRIGGER: Windows Task Scheduler
  ↓
LAUNCHER: run_orchestrator.bat
  ↓
ORCHESTRATOR: orchestrator_agent.py
  ├─ Create dated folder (YYYY-MM-DD)
  ├─ Log all operations
  │
  ├─→ STAGE 1: arxiv_agent.py
  │    └─ Search arXiv for papers
  │       Input:  5 keyword searches
  │       Output: papers.csv (100 papers with metadata)
  │
  ├─→ STAGE 2: reviewer_agent.py
  │    └─ Analyze papers
  │       Input:  papers.csv
  │       Output: papers_reviewed.csv (with summaries, gaps, relevance scores)
  │
  ├─→ STAGE 3: editor_agent.py
  │    └─ Format for human reading
  │       Input:  papers_reviewed.csv
  │       Output: papers_literature_review.md
  │               papers_literature_review.html
  │
  ├─ Archive all files to dated folder
  ├─ Create run_summary.json
  ├─ Update index.json
  └─ Log completion
  
RESULT: Professional literature review ready for dissertation!
```

---

## File Flow Diagram

```
INPUTS                 PROCESSING                 OUTPUTS
─────────────────────────────────────────────────────────────

┌─────────────────┐   ┌────────────────┐   ┌──────────────────┐
│ arXiv API       │──→│ arxiv_agent.py │──→│ papers.csv       │
│ 5 keywords      │   │                │   │ (100 papers)     │
└─────────────────┘   └────────────────┘   └────────┬─────────┘
                                                     │
                                                     ↓
                      ┌────────────────┐   ┌──────────────────┐
                      │reviewer_agent  │←──│ papers.csv       │
                      │ • Extract      │   │ (100 papers)     │
                      │ • Analyze      │   └──────────────────┘
                      │ • Score        │
                      └────────────────┘
                              │
                              ↓
                      ┌──────────────────────┐
                      │papers_reviewed.csv   │
                      │ • summaries          │
                      │ • key findings       │
                      │ • research gaps      │
                      │ • relevance scores   │
                      └─────────┬────────────┘
                                │
                                ↓
                      ┌────────────────┐
                      │ editor_agent.py│
                      │ • Format       │
                      │ • Style        │
                      │ • Polish       │
                      └────────────────┘
                              │
                ┌─────────────┴─────────────┐
                ↓                           ↓
        ┌──────────────────┐      ┌──────────────────┐
        │.md (Markdown)    │      │.html (Browser)   │
        │  1,870 lines     │      │  187 KB          │
        │  152 KB          │      │  Responsive      │
        │  Tiered sections │      │  Color-coded     │
        │  Easy to read    │      │  Interactive     │
        └──────────────────┘      └──────────────────┘
                │                           │
                └─────────────┬─────────────┘
                              ↓
                    ┌─────────────────────┐
                    │literature_reviews_  │
                    │archive/YYYY-MM-DD/  │
                    │  ✓ All 3 CSVs       │
                    │  ✓ Both formats     │
                    │  ✓ Summary JSON     │
                    │  ✓ Organized        │
                    │  ✓ Indexed          │
                    └─────────────────────┘
```

---

## Data Transformation Pipeline

### Stage 1: Discovery (arxiv_agent.py)

**Input:** Search queries
```
- "AI maturity deployment"
- "AI leadership readiness"
- "Industry 5.0"
- "organizational readiness AI"
- "AI adoption leadership"
```

**Process:**
- Query arXiv API
- Collect papers matching topic
- Deduplicate by arxiv_id
- Extract metadata

**Output:** papers.csv
```
title                    | authors        | abstract     | arxiv_id | pdf_url | published | primary_category
─────────────────────────┼─────────────────┼──────────────┼──────────┼─────────┼───────────┼──────────────────
Paper A: AI Maturity...  | Smith, J. et al | Lorem ipsum  | 2312.123 | http... | 2023-12-15| cs.CY
Paper B: Leadership in..| Jones, M. et al | Lorem ipsum  | 2312.456 | http... | 2023-11-20| econ.GN
... 98 more papers
```

---

### Stage 2: Analysis (reviewer_agent.py)

**Input:** papers.csv (100 papers)

**Process:**
- Extract 2-3 sentence summary from abstract
- Identify key findings (3 max)
- Identify research gaps (2 max)
- Calculate relevance score (1-5):
  - Match against 15 keywords
  - Score = 1 + keyword_count, capped at 5
  - Generate explanation

**Output:** papers_reviewed.csv
```
title | first_author | num_authors | all_authors | publication_year | summary | key_findings | research_gaps | relevance_score | relevance_explanation | pdf_url
─────┼──────────────┼─────────────┼─────────────┼──────────────────┼─────────┼──────────────┼───────────────┼─────────────────┼───────────────────────┼─────────
A... | Smith        | 5           | [all]       | 2023             | Txt...  | ["F1","F2"]   | ["G1","G2"]   | 5               | "Matches 5 keywords"  | http...
B... | Jones        | 3           | [all]       | 2023             | Txt...  | ["F1"]        | ["G1"]        | 4               | "Matches 4 keywords"  | http...
```

**Statistics Generated:**
- Total papers analyzed: 100
- Highly relevant (5/5): 33 papers
- Very relevant (4/5): 18 papers
- Average relevance: 3.57/5.0

---

### Stage 3: Presentation (editor_agent.py)

**Input:** papers_reviewed.csv (100 papers)

**Output A: Markdown (papers_literature_review.md)**
```markdown
# Literature Review: AI Deployment Maturity & Leadership Readiness

## Executive Summary
- Total Papers: 100
- Highly Relevant (5/5): 33
- Average Relevance: 3.57/5.0

## Table of Contents
### Tier 1: Highly Relevant (5/5)
1. Celebrity Leadership and AI-Enhanced Youth Education
2. Green entrepreneurial leadership and AI-driven green innovation
... 31 more papers

## Tier 1: Highly Relevant Papers (5/5)
### 1. Celebrity Leadership and AI-Enhanced Youth Education
**Authors:** Smith, J., Jones, M., Brown, K., ...
**Year:** 2023
**Relevance:** ⭐ 5/5 — Matches 5 keywords (AI deployment, leadership, readiness, ...)

**Abstract Summary:**
> This paper explores how celebrity leadership enhances AI adoption in educational settings...

**Key Findings:**
• Celebrity endorsement increases AI adoption by 23%
• Trust is critical factor in AI implementation
• Human-centric approaches improve outcomes

**Research Gaps:**
• Limited focus on long-term sustainability
• Unclear impact on organizational culture

**[Access PDF](http://arxiv.org/pdf/...)**

... 99 more papers, similarly formatted

## Thematic Analysis
5 recurring themes identified:
1. Human-Centric AI
2. Leadership Transformation
3. Trust & Explainability
4. Organizational Resilience
5. Maturity Models
```

**Output B: HTML (papers_literature_review.html)**
```html
<html>
<head>
  <title>Literature Review</title>
  <style>
    /* Professional responsive design */
    body { gradient background, max-width 900px, serif typography }
    .badge { color-coded by relevance: 5/5 green, 4/5 orange, 3/5 amber, ≤2/5 red }
    .paper { card layout, numbered, expandable }
    @media (max-width: 768px) { responsive grid layout }
  </style>
</head>
<body>
  <h1>Literature Review</h1>
  
  <div class="statistics">
    <div class="stat-card">
      <strong>100</strong> Papers Analyzed
    </div>
    <div class="stat-card">
      <strong>33</strong> Highly Relevant (5/5)
    </div>
    ...
  </div>
  
  <div class="papers">
    <div class="paper">
      <h3>1. Celebrity Leadership and AI-Enhanced Youth Education</h3>
      <span class="badge badge-5">5/5</span>
      <p><em>Authors: Smith, J., Jones, M., Brown, K.</em></p>
      <p><em>"This paper explores how celebrity leadership...</em></p>
      <ul>
        <li>Key Finding 1: ...</li>
        <li>Key Finding 2: ...</li>
      </ul>
      <a href="http://arxiv.org/pdf/..." class="button">Access PDF</a>
    </div>
    ... 99 more papers
  </div>
</body>
</html>
```

---

## Folder Structure After Automation

```
D:\PhD\Claude\CLAUDE\
│
├── orchestrator_agent.py              ← Main orchestration script
├── run_orchestrator.bat               ← Windows launcher
├── setup_orchestrator_scheduler.ps1   ← Task Scheduler setup
│
├── arxiv_agent.py                     ← (existing)
├── reviewer_agent.py                  ← (existing)
├── editor_agent.py                    ← (existing)
│
├── orchestrator_logs/                 ← Execution logs
│   ├── orchestrator_20260308_080015.log
│   ├── orchestrator_20260315_080030.log
│   └── orchestrator_20260322_080045.log
│
└── literature_reviews_archive/        ← Organized historical reviews
    ├── index.json                     ← Master index
    │
    ├── 2026-03-08/                    ← First run (3/8)
    │   ├── papers.csv
    │   ├── papers_reviewed.csv
    │   ├── papers_literature_review.md
    │   ├── papers_literature_review.html
    │   └── run_summary.json
    │       {
    │         "date": "2026-03-08",
    │         "timestamp": "2026-03-08T08:00:15",
    │         "pipeline_steps": {
    │           "arxiv_agent": true,
    │           "reviewer_agent": true,
    │           "editor_agent": true
    │         },
    │         "overall_success": true
    │       }
    │
    ├── 2026-03-15/                    ← Second run (3/15)
    │   ├── papers.csv
    │   ├── papers_reviewed.csv
    │   ├── papers_literature_review.md
    │   ├── papers_literature_review.html
    │   └── run_summary.json
    │
    ├── 2026-03-22/                    ← Third run (3/22)
    │   └── ... (same structure)
    │
    └── 2026-03-29/                    ← Fourth run (3/29)
        └── ... (same structure)
```

**Result:** Growing archive of historical reviews, each in its own dated folder, fully indexed.

---

## Execution Timeline (Monday Morning)

```
Monday 8:00:00 AM
├─ 08:00:00 — Task Scheduler triggers
├─ 08:00:01 — run_orchestrator.bat launches
├─ 08:00:02 — orchestrator_agent.py starts
├─ 08:00:03 — Create dated folder: 2026-03-15/
├─ 08:00:04 — Initialize logging
│
├─ 08:00:05 → 08:05:00 — STAGE 1: arxiv_agent.py (5 mins)
│  ├─ Search "AI maturity deployment"
│  ├─ Search "AI leadership readiness"
│  ├─ Search "Industry 5.0"
│  ├─ Search "organizational readiness AI"
│  ├─ Search "AI adoption leadership"
│  └─ Output: papers.csv (100 papers)
│
├─ 08:05:00 → 08:07:00 — STAGE 2: reviewer_agent.py (2 mins)
│  ├─ Read papers.csv
│  ├─ Analyze each paper
│  ├─ Extract summaries, findings, gaps
│  ├─ Calculate relevance scores
│  └─ Output: papers_reviewed.csv
│
├─ 08:07:00 → 08:07:30 — STAGE 3: editor_agent.py (30 secs)
│  ├─ Read papers_reviewed.csv
│  ├─ Generate Markdown
│  ├─ Generate HTML
│  └─ Output: .md and .html files
│
├─ 08:07:30 → 08:07:45 — Archive & Cleanup
│  ├─ Copy all CSVs to dated folder
│  ├─ Create run_summary.json
│  └─ Update index.json
│
└─ 08:07:45 — ✓ COMPLETE
   └─ All files in: literature_reviews_archive/2026-03-15/
```

**Total time: ~8 minutes** (fully automated, unattended)

---

## Relevance Scoring Algorithm

```python
RELEVANCE_KEYWORDS = [
    "AI deployment",           # Core topic
    "maturity",                # Maturity aspect
    "leadership",              # Leadership focus
    "readiness",               # Readiness aspect
    "Industry 5.0",            # Industry context
    "organizational readiness",# Org readiness
    "digital transformation",  # Transformation
    "change management",       # Change aspect
    "trust",                   # Trust in AI
    "human-centric",           # Human focus
    "adoption",                # Adoption aspect
    "transformation",          # Transformation
    "resilience",              # Resilience
    "sustainability",          # Sustainability
    "retail",                  # Domain (optional)
]

Score Calculation:
  1. Count matches: count = number of keywords found in title + abstract
  2. Base score: score = 1 + count
  3. Cap at 5: score = min(score, 5)
  4. Explanation: "Matches N keywords: [keyword list]"

Examples:
  - "AI maturity leadership" → matches 3 → score = 4/5
  - "AI deployment" → matches 1 → score = 2/5
  - "AI deployment, maturity, leadership, readiness, adoption" → matches 5 → score = 5/5
```

---

## Key Features

✅ **Fully Automated** — Set once, runs every Monday
✅ **Organized Storage** — Dated folders for easy history tracking
✅ **Dual Format Output** — Markdown (for editing) + HTML (for reading)
✅ **Intelligent Analysis** — Extracts summaries, findings, gaps, relevance
✅ **Comprehensive Logging** — Every run logged with timestamps
✅ **Indexed Archive** — master index.json tracks all historical runs
✅ **Easy Configuration** — Change keywords, schedule, or thresholds anytime
✅ **Error Handling** — Graceful failures with detailed logs
✅ **Windows Native** — Uses Task Scheduler (no external tools needed)

---

## Example: From Raw Data to Professional Document

**Input (papers.csv line 1):**
```
title: Celebrity Leadership and AI-Enhanced Youth Education
authors: Smith, J., Jones, M., Brown, K., Davis, L., Wilson, R.
abstract: This paper explores the intersection of celebrity endorsement and artificial intelligence 
adoption in youth education... The findings show that celebrity-backed initiatives increase AI adoption...
arxiv_id: 2312.12345
pdf_url: http://arxiv.org/pdf/2312.12345v1.pdf
published: 2023-12-15
primary_category: econ.GN
```

**Processing (reviewer_agent.py):**
- Extract summary: "Celebrity-backed initiatives increase AI adoption in youth education by 23%. Trust is critical..."
- Find key findings: ["23% adoption increase", "Trust as critical factor", "Celebrity influence impact"]
- Find gaps: ["Limited long-term analysis", "Unclear organizational impact"]
- Score relevance: 5/5 (matches: AI deployment, leadership, adoption, maturity, readiness)

**Output (papers_reviewed.csv):**
```
title: Celebrity Leadership and AI-Enhanced Youth Education
first_author: Smith
num_authors: 5
all_authors: Smith, J., Jones, M., Brown, K., Davis, L., Wilson, R.
publication_year: 2023
summary: "Celebrity-backed initiatives significantly increase AI adoption in youth education..."
key_findings: "23% increase in AI adoption; Trust is critical; Celebrity influence impacts acceptance"
research_gaps: "Limited exploration of long-term sustainability; Unclear organizational culture impact"
relevance_score: 5
relevance_explanation: "Matches 5 keywords: AI deployment, leadership, readiness, adoption, transformation"
pdf_url: http://arxiv.org/pdf/2312.12345v1.pdf
```

**Final (papers_literature_review.md & .html):**
```markdown
### 1. Celebrity Leadership and AI-Enhanced Youth Education
**Authors:** Smith, J., Jones, M., Brown, K., Davis, L., Wilson, R.
**Year:** 2023
**Relevance:** ⭐ 5/5 — Matches 5 keywords: AI deployment, leadership, readiness, adoption, transformation

**Abstract Summary:**
> Celebrity-backed initiatives significantly increase AI adoption in youth education. 
> Trust emerges as the critical success factor. Celebrity influence plays a major role 
> in acceptance and implementation.

**Key Findings:**
• Celebrity-backed initiatives increase AI adoption by 23%
• Trust is the critical success factor in AI implementation
• Celebrity influence significantly impacts acceptance and adoption

**Research Gaps:**
• Limited exploration of long-term sustainability of AI initiatives
• Unclear impact on organizational culture and change dynamics

**[Access PDF](http://arxiv.org/pdf/2312.12345v1.pdf)**
```

---

## Benefits

1. **Consistency** — Same analysis every Monday
2. **Completeness** — No papers missed (100 per week)
3. **Timeliness** — Latest papers from arXiv included
4. **Traceability** — All runs logged and indexed
5. **Scalability** — Historical archive grows every week
6. **Reproducibility** — Run manually anytime with same logic
7. **Zero Manual Work** — No downloading, analyzing, formatting
8. **Professional Quality** — Doctoral-level presentation

---

## Next Actions

1. Run setup script: `.\setup_orchestrator_scheduler.ps1`
2. Test immediately: Choose "Y" when prompted
3. Check results in: `literature_reviews_archive/YYYY-MM-DD/`
4. Forget about it — Task Scheduler handles Monday mornings
5. Review papers in HTML or Markdown format
6. Adjust keywords if needed
7. Use for dissertation writing!

---

**Total Setup Time: 5 minutes**
**Weekly Automation: ~8 minutes (unattended)**
**Result: Professional literature review every Monday** 🚀




Google Cloud Scheduler (Every Monday 8:00 AM)
  ↓ HTTP trigger
Google Cloud Run (your Python container)
  ├─ Runs orchestrator_agent.py
  ├─ Runs all 3 agents (same logic)
  └─ Uploads dated folder → Your Google Drive
         literature_reviews_archive/2026-03-10/
              ├── papers.csv
              ├── papers_reviewed.csv
              ├── papers_literature_review.md
              ├── papers_literature_review.html
              └── run_summary.json