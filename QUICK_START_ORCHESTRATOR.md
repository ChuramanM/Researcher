# Orchestrator Agent - Quick Start Guide

## What You Got

You now have a complete **automated literature review system** that runs every Monday morning at 8:00 AM:

1. **orchestrator_agent.py** — Main orchestration script
2. **run_orchestrator.bat** — Windows batch launcher
3. **setup_orchestrator_scheduler.ps1** — Automated Task Scheduler setup (Windows)
4. **ORCHESTRATOR_SETUP.md** — Comprehensive setup guide

---

## 30-Second Setup (Windows)

### Step 1: Open PowerShell as Administrator

```powershell
# Right-click PowerShell → "Run as Administrator"
```

### Step 2: Enable Script Execution

```powershell
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope CurrentUser -Force
```

### Step 3: Run the Setup Script

```powershell
cd d:\PhD\Claude\CLAUDE
.\setup_orchestrator_scheduler.ps1
```

This will:
- ✓ Create a Windows Task Scheduler task
- ✓ Schedule it for every Monday at 8:00 AM
- ✓ Offer to test it immediately
- ✓ Show you where files are saved

---

## What Happens Every Monday

```
Morning of Monday:
  08:00 AM → Task triggers automatically
    ↓
  arxiv_agent.py runs (fetches ~100 papers from arXiv)
    ↓
  reviewer_agent.py runs (analyzes papers, extracts summaries, scores relevance)
    ↓
  editor_agent.py runs (creates beautiful Markdown + HTML)
    ↓
  All files saved to: literature_reviews_archive/YYYY-MM-DD/
    ↓
  Logs saved to: orchestrator_logs/
```

---

## Where to Find Your Files

### Latest Review (This Week)

```
D:\PhD\Claude\CLAUDE\literature_reviews_archive\2026-03-08\
├── papers.csv                    ← Raw paper data
├── papers_reviewed.csv           ← Analyzed with relevance scores
├── papers_literature_review.md   ← For reading in VSCode
├── papers_literature_review.html ← For reading in browser ✨
└── run_summary.json              ← Execution report
```

### All Historical Reviews

```
D:\PhD\Claude\CLAUDE\literature_reviews_archive\
├── index.json                    ← Master index of all runs
├── 2026-03-08/
├── 2026-03-15/
├── 2026-03-22/
└── ...
```

### Logs

```
D:\PhD\Claude\CLAUDE\orchestrator_logs\
├── orchestrator_20260308_080015.log
├── orchestrator_20260315_080030.log
└── ...
```

---

## Manual Execution (Anytime)

### Option A: Run via PowerShell

```powershell
cd d:\PhD\Claude\CLAUDE
python orchestrator_agent.py
```

### Option B: Run via Batch File

```powershell
cd d:\PhD\Claude\CLAUDE
.\run_orchestrator.bat
```

### Option C: Manually Trigger Task

```powershell
Start-ScheduledTask -TaskName "Weekly Literature Review (Monday 8 AM)"
```

---

## Customization

### Change Schedule Time

Edit `setup_orchestrator_scheduler.ps1`, line 14:

```powershell
$launchTime = "08:00:00"  # Change to "09:00:00" for 9 AM, etc.
```

Then re-run the setup script.

### Change Relevance Keywords

Edit `reviewer_agent.py` and adjust the `RELEVANCE_KEYWORDS` list:

```python
RELEVANCE_KEYWORDS = [
    "AI deployment", "maturity", "AI leadership",  # Keep what matters
    "readiness", "Industry 5.0", "UAE AI Retail",
    "AI deployment maturity", "leadership readiness", "leadership–technology alignment", "artificial intelligence adoption", "machine learning transformation", "AI-enabled organisations", "AI-mediated leadership", "digital transformation", "Industry 5.0", "human-centric AI", "organisational trust", "organisational resilience", "value realisation", "leadership adaptation", "technology–human alignment", "AI governance", "responsible AI", "decision augmentation", "digital leadership", "organisational performance", "retail digital transformation", "UAE retail sector", "emerging leadership models", "strategic alignment", "socio-technical systems", "AI capability maturity", "transformation leadership", "innovation management", "technology adoption", "organisational change management"                 # Add/remove as needed
    # ... etc
]
```

Next Monday's run will use the updated keywords.

### Run on Different Days

Edit setup script, line 14 (replace Monday):

```powershell
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At $launchTime
```

Valid values: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday

Or run every day:

```powershell
$trigger = New-ScheduledTaskTrigger -Daily -At $launchTime
```

---

## Troubleshooting

### "Task did not run"

1. Open **Task Scheduler** (Windows + R → `taskschd.msc`)
2. Find "Weekly Literature Review (Monday 8 AM)"
3. Right-click → **Run**
4. Check logs in `orchestrator_logs/`

### "No papers found"

1. Check arXiv API: `python arxiv_agent.py`
2. Verify Internet connection
3. Check `orchestrator_logs/` for errors

### "PowerShell script won't run"

```powershell
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope CurrentUser -Force
```

---

## Monitoring

### View Latest Log

```powershell
$latestLog = Get-ChildItem d:\PhD\Claude\CLAUDE\orchestrator_logs -Name | Sort-Object -Descending | Select-Object -First 1
Get-Content "d:\PhD\Claude\CLAUDE\orchestrator_logs\$latestLog" -Tail 50
```

### View Task History

```powershell
Get-ScheduledTaskInfo -TaskName "Weekly Literature Review (Monday 8 AM)" | Format-List
```

### View Archive Index

```powershell
Get-Content d:\PhD\Claude\CLAUDE\literature_reviews_archive\index.json | ConvertFrom-Json | Format-Table
```

---

## Next Steps

1. **Run setup script:** `.\setup_orchestrator_scheduler.ps1`
2. **Test immediately:** Choose "Y" when asked to run now
3. **Review results:** Open `literature_reviews_archive/YYYY-MM-DD/papers_literature_review.html` in browser
4. **Adjust keywords** if needed (see Customization above)
5. **Forget about it!** Orchestrator will handle Monday mornings automatically

---

## Advanced: Email Notifications

To get email alerts when the run completes, edit `orchestrator_agent.py`:

1. Find function `send_completion_notification()` near line 240
2. Add your email setup (see ORCHESTRATOR_SETUP.md for full instructions)
3. Uncomment email call in `main()` before `send_completion_notification()`

---

## Support

For detailed configuration, see **ORCHESTRATOR_SETUP.md**.

All log files stored in: `D:\PhD\Claude\CLAUDE\orchestrator_logs\`

---

Happy automating! 🚀
