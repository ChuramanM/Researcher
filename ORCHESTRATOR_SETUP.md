# Orchestrator Agent: Weekly Automation Setup

## Overview

The **Orchestrator Agent** automatically runs your complete literature review pipeline every Monday morning:

1. **arxiv_agent.py** — Searches arXiv for papers matching your research topic
2. **reviewer_agent.py** — Analyzes papers and extracts summaries, key findings, gaps, relevance scores
3. **editor_agent.py** — Generates professional Markdown and HTML documents

All files are automatically saved to a **dated folder** (YYYY-MM-DD) for organization.

---

## Quick Start

### Option 1: Run Manually (Immediate Test)

```powershell
cd d:\PhD\Claude\CLAUDE
python orchestrator_agent.py
```

**Output:**
- Logs: `orchestrator_logs/orchestrator_YYYYMMDD_HHMMSS.log`
- Files: `literature_reviews_archive/YYYY-MM-DD/`
  - `papers.csv`
  - `papers_reviewed.csv`
  - `papers_literature_review.md`
  - `papers_literature_review.html`
  - `run_summary.json`
- Index: `literature_reviews_archive/index.json` (tracks all past runs)

---

## Option 2: Schedule with Windows Task Scheduler (Monday Mornings)

### Step 1: Open Task Scheduler

1. Press `Windows + R`
2. Type: `taskschd.msc`
3. Click **OK**

### Step 2: Create a New Task

1. Right-click **Task Scheduler Library** → **New Task**
2. Fill in the **General** tab:
   - **Name:** `Weekly Literature Review`
   - **Description:** `Run orchestrator_agent.py every Monday at 08:00 AM`
   - **Security Options:** Check "Run whether user is logged in or not"

### Step 3: Configure the Schedule (Triggers Tab)

1. Click **Triggers** → **New**
2. Set:
   - **Begin the task:** `On a schedule`
   - **Recurrence:** `Weekly`
   - **Every:** `1` week(s)
   - **On:** Check `Monday` only
   - **Time:** `08:00:00 AM` (adjust as needed)
3. Click **OK**

### Step 4: Configure the Action (Actions Tab)

1. Click **Actions** → **New**
2. Set:
   - **Action:** `Start a program`
   - **Program/script:** `C:\Windows\System32\cmd.exe`
   - **Add arguments:** `/c "D:\PhD\Claude\CLAUDE\run_orchestrator.bat"`
   - **Start in:** `D:\PhD\Claude\CLAUDE`
3. Click **OK**

### Step 5: Configure Conditions (Conditions Tab)

1. Check: `Start the task only if the computer is on AC power` (optional)
2. Uncheck: `Start the task only if the computer is idle for...` (unless preferred)

### Step 6: Save and Test

1. Click **OK** to create the task
2. Right-click the new task → **Run** to test immediately
3. Check logs in `orchestrator_logs/` folder

---

## Option 3: Schedule with Python (Using APScheduler)

Install APScheduler:

```powershell
pip install apscheduler
```

Create `scheduler_daemon.py`:

```python
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import subprocess
import os
import sys

BASE_DIR = r"D:\PhD\Claude\CLAUDE"
orchestrator_script = os.path.join(BASE_DIR, "orchestrator_agent.py")

def run_orchestrator():
    """Execute orchestrator in subprocess."""
    try:
        subprocess.run(
            [sys.executable, orchestrator_script],
            cwd=BASE_DIR,
            check=True
        )
        print("✓ Orchestrator completed successfully")
    except Exception as e:
        print(f"✗ Orchestrator failed: {e}")

if __name__ == "__main__":
    scheduler = BackgroundScheduler()
    
    # Run every Monday at 08:00 AM
    scheduler.add_job(
        run_orchestrator,
        CronTrigger(day_of_week=0, hour=8, minute=0)  # day_of_week: 0=Monday
    )
    
    scheduler.start()
    print("Scheduler started. Running every Monday at 08:00 AM.")
    print("Press Ctrl+C to stop.")
    
    try:
        while True:
            pass
    except KeyboardInterrupt:
        scheduler.shutdown()
        print("Scheduler stopped.")
```

Run with:

```powershell
python scheduler_daemon.py
```

Keep this running in background (or run as Windows Service).

---

## Option 4: Schedule with Cron (Linux/macOS)

Edit crontab:

```bash
crontab -e
```

Add line (8 AM every Monday):

```bash
0 8 * * 1 cd /home/user/PhD/Claude/CLAUDE && python orchestrator_agent.py >> orchestrator_logs/cron.log 2>&1
```

---

## File Structure After First Run

```
d:\PhD\Claude\CLAUDE\
├── orchestrator_agent.py          ← Main orchestrator script
├── run_orchestrator.bat           ← Windows batch launcher
├── arxiv_agent.py
├── reviewer_agent.py
├── editor_agent.py
│
├── orchestrator_logs/             ← Log files
│   ├── orchestrator_20260308_080015.log
│   ├── orchestrator_20260315_080030.log
│   └── ...
│
└── literature_reviews_archive/    ← Organized by date
    ├── index.json                 ← Master index of all runs
    ├── 2026-03-08/
    │   ├── papers.csv
    │   ├── papers_reviewed.csv
    │   ├── papers_literature_review.md
    │   ├── papers_literature_review.html
    │   └── run_summary.json
    ├── 2026-03-15/
    │   ├── papers.csv
    │   ├── papers_reviewed.csv
    │   ├── papers_literature_review.md
    │   ├── papers_literature_review.html
    │   └── run_summary.json
    └── ...
```

---

## Monitoring & Logs

### View Latest Log

```powershell
# PowerShell
Get-ChildItem d:\PhD\Claude\CLAUDE\orchestrator_logs -Name | Sort-Object -Descending | Select-Object -First 1 | ForEach-Object {
    Get-Content "d:\PhD\Claude\CLAUDE\orchestrator_logs\$_" -Tail 50
}
```

### View Archive Index

```powershell
Get-Content d:\PhD\Claude\CLAUDE\literature_reviews_archive\index.json | ConvertFrom-Json | Format-Table
```

### Check Task Scheduler Status (Windows)

```powershell
Get-ScheduledTask -TaskName "Weekly Literature Review" | Format-List
```

---

## Customization

### Change Schedule Time

**Task Scheduler:** Edit trigger → Change **Time** from 08:00 to desired time

**Cron:** Change `0 8` to desired `HH MM`

### Change Schedule Frequency

| Frequency | Task Scheduler | Cron |
|-----------|---|---|
| Every Monday | Weekly, Monday | 0 8 * * 1 |
| Every Sunday | Weekly, Sunday | 0 8 * * 0 |
| Twice per week | Create 2 triggers | 0 8 * * 0,3 |
| Every day | Daily | 0 8 * * * |

### Adjust Relevance Keywords

Edit **reviewer_agent.py**, find:

```python
RELEVANCE_KEYWORDS = [
    "AI deployment", "maturity", "leadership", "readiness",
    # ... add or remove keywords
]
```

Then orchestrator will use the updated keywords on next run.

---

## Troubleshooting

### "Task did not run" on Windows

1. **Check permissions:** Right-click Task Scheduler → Run as Administrator
2. **Verify path:** Confirm `D:\PhD\Claude\CLAUDE\run_orchestrator.bat` exists
3. **Test batch file:** Double-click `run_orchestrator.bat` to run manually
4. **Check logs:** View `orchestrator_logs/` for error details

### "Python not found"

Ensure Python is in PATH:

```powershell
python --version
```

If fails, use full path in Task Scheduler:
- **Program:** `C:\Users\YOUR_USERNAME\AppData\Local\Programs\Python\Python313\python.exe`

### arXiv API timeout

Orchestrator has 10-minute timeout for arxiv_agent. If papers.csv is not created:

1. Run `python arxiv_agent.py` manually to diagnose
2. Increase timeout in orchestrator_agent.py (line ~180): `timeout=1200`

### "Permission denied" on archive folder

Ensure `literature_reviews_archive/` folder has write permissions:

```powershell
# Windows
icacls "D:\PhD\Claude\CLAUDE\literature_reviews_archive" /grant:r $env:USERNAME`:F
```

---

## Advanced: Email Notification on Completion

Modify orchestrator_agent.py, add to imports:

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
```

Add function:

```python
def send_email_notification(success, date_str, dated_folder):
    """Send email notification of completion."""
    sender = "your_email@gmail.com"
    recipient = "your_email@gmail.com"
    password = "your_app_password"  # Use Gmail App Password, not account password
    
    subject = f"Literature Review Complete - {date_str}" if success else f"Literature Review FAILED - {date_str}"
    body = f"""
    Orchestrator Run Completed
    
    Date: {date_str}
    Status: {'SUCCESS' if success else 'FAILED'}
    Archive: {dated_folder}
    Log: {log_file}
    
    Check papers_literature_review.html to review the latest papers.
    """
    
    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(msg)
        logger.info(f"✓ Email sent to {recipient}")
    except Exception as e:
        logger.error(f"✗ Failed to send email: {e}")
```

Call before `send_completion_notification()` in `main()`:

```python
send_email_notification(overall_success, date_str, dated_folder)
```

---

## Next Steps

1. **Test the orchestrator immediately:**
   ```powershell
   cd d:\PhD\Claude\CLAUDE
   python orchestrator_agent.py
   ```

2. **Review the generated files:**
   - Check `literature_reviews_archive/YYYY-MM-DD/papers_literature_review.html`
   - Verify relevance scores and paper quality

3. **Schedule for Monday mornings:**
   - Use Task Scheduler (Option 2) or Cron (Option 4)
   - Set desired time (default: 8 AM)

4. **Monitor ongoing runs:**
   - Check `orchestrator_logs/` after first scheduled run
   - Verify `index.json` tracks all historical runs

---

## Support

For issues:
1. Check logs in `orchestrator_logs/`
2. Run `python orchestrator_agent.py` manually to diagnose
3. Verify all three agents (arxiv, reviewer, editor) run independently first
4. Confirm Internet connection for arXiv API access

Happy automating! 🚀
