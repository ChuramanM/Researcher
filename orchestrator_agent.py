"""Orchestrator Agent: Automated weekly literature review pipeline.

Usage:
    python orchestrator_agent.py

Dependencies:
    (same as arxiv_agent, reviewer_agent, editor_agent)

Description:
    Orchestrates the complete literature review pipeline:
    1. Searches arXiv for papers (arxiv_agent.py)
    2. Analyzes papers with detailed reviews (reviewer_agent.py)
    3. Generates professional markdown & HTML (editor_agent.py)
    4. Uploads HTML to Google Drive (upload_to_drive.py)
    
    Output is organized in dated folders: YYYY-MM-DD/
    
    Can be scheduled to run automatically every Monday morning
    via Windows Task Scheduler or cron (Linux/macOS).
"""

import os
import sys
import shutil
import subprocess
import logging
from datetime import datetime, timedelta
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "orchestrator_logs")
ARCHIVE_DIR = os.path.join(BASE_DIR, "literature_reviews_archive")

# Ensure directories exist
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(ARCHIVE_DIR, exist_ok=True)

# Setup logging
log_file = os.path.join(LOG_DIR, f"orchestrator_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def get_next_monday():
    """Calculate the next Monday date."""
    today = datetime.now()
    days_until_monday = (7 - today.weekday()) % 7
    if days_until_monday == 0:
        days_until_monday = 7
    next_monday = today + timedelta(days=days_until_monday)
    return next_monday


def create_dated_folder():
    """Create folder with today's date (YYYY-MM-DD format)."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    folder_path = os.path.join(ARCHIVE_DIR, date_str)
    os.makedirs(folder_path, exist_ok=True)
    logger.info(f"Created/verified dated folder: {folder_path}")
    return folder_path, date_str


def run_arxiv_agent():
    """Execute arxiv_agent.py."""
    logger.info("=" * 70)
    logger.info("STEP 1: Running ArXiv Agent (Paper Discovery)")
    logger.info("=" * 70)
    
    arxiv_script = os.path.join(BASE_DIR, "arxiv_agent.py")
    
    try:
        result = subprocess.run(
            [sys.executable, arxiv_script],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=1800  # 30 minute timeout
        )
        
        logger.info(result.stdout)
        if result.stderr:
            logger.error(result.stderr)
        
        if result.returncode == 0:
            logger.info("✓ ArXiv Agent completed successfully")
            return True
        else:
            logger.error(f"FAILED ArXiv Agent failed with code {result.returncode}")
            return False
    
    except Exception as e:
        logger.error(f"FAILED ArXiv Agent error: {e}")
        return False


def run_reviewer_agent():
    """Execute reviewer_agent.py."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 2: Running Reviewer Agent (Paper Analysis)")
    logger.info("=" * 70)
    
    reviewer_script = os.path.join(BASE_DIR, "reviewer_agent.py")
    
    try:
        result = subprocess.run(
            [sys.executable, reviewer_script],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        logger.info(result.stdout)
        if result.stderr:
            logger.error(result.stderr)
        
        if result.returncode == 0:
            logger.info("✓ Reviewer Agent completed successfully")
            return True
        else:
            logger.error(f"FAILED Reviewer Agent failed with code {result.returncode}")
            return False
    
    except Exception as e:
        logger.error(f"FAILED Reviewer Agent error: {e}")
        return False


def run_editor_agent():
    """Execute editor_agent.py."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 3: Running Editor Agent (Professional Formatting)")
    logger.info("=" * 70)
    
    editor_script = os.path.join(BASE_DIR, "editor_agent.py")
    
    try:
        result = subprocess.run(
            [sys.executable, editor_script],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        logger.info(result.stdout)
        if result.stderr:
            logger.error(result.stderr)
        
        if result.returncode == 0:
            logger.info("✓ Editor Agent completed successfully")
            return True
        else:
            logger.error(f"FAILED Editor Agent failed with code {result.returncode}")
            return False
    
    except Exception as e:
        logger.error(f"FAILED Editor Agent error: {e}")
        return False


def run_upload_agent():
    """Execute upload_to_drive.py to publish HTML to Google Drive."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 4: Running Upload Agent (Google Drive Publishing)")
    logger.info("=" * 70)
    
    upload_script = os.path.join(BASE_DIR, "upload_to_drive.py")
    
    try:
        result = subprocess.run(
            [sys.executable, upload_script],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        logger.info(result.stdout)
        if result.stderr:
            logger.error(result.stderr)
        
        if result.returncode == 0:
            logger.info("✓ Upload Agent completed successfully")
            return True
        else:
            logger.error(f"FAILED Upload Agent failed with code {result.returncode}")
            return False
    
    except Exception as e:
        logger.error(f"FAILED Upload Agent error: {e}")
        return False


def archive_files(dated_folder, date_str):
    """Move generated files to dated folder."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 5: Archiving Generated Files")
    logger.info("=" * 70)
    
    files_to_archive = [
        "papers.csv",
        "papers_reviewed.csv",
        "papers_literature_review.md",
        "papers_literature_review.html",
    ]
    
    archived_count = 0
    for filename in files_to_archive:
        src = os.path.join(BASE_DIR, filename)
        if os.path.exists(src):
            dst = os.path.join(dated_folder, filename)
            shutil.copy2(src, dst)
            logger.info(f"  ✓ Archived: {filename}")
            archived_count += 1
        else:
            logger.warning(f"  ⚠ File not found: {filename}")
    
    logger.info(f"Archived {archived_count}/{len(files_to_archive)} files")
    return archived_count > 0


def create_summary(dated_folder, date_str, success_steps):
    """Create a summary report of the run."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 6: Creating Summary Report")
    logger.info("=" * 70)
    
    summary = {
        "date": date_str,
        "timestamp": datetime.now().isoformat(),
        "pipeline_steps": {
            "arxiv_agent": success_steps.get("arxiv", False),
            "reviewer_agent": success_steps.get("reviewer", False),
            "editor_agent": success_steps.get("editor", False),
            "upload_agent": success_steps.get("upload", False),
        },
        "overall_success": all(success_steps.values()),
    }
    
    summary_file = os.path.join(dated_folder, "run_summary.json")
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    
    logger.info(f"Summary saved to: {summary_file}")
    logger.info(f"Overall Success: {summary['overall_success']}")


def create_index():
    """Create an index of all dated reviews."""
    logger.info("\n" + "=" * 70)
    logger.info("STEP 7: Updating Archive Index")
    logger.info("=" * 70)
    
    index = {
        "last_updated": datetime.now().isoformat(),
        "archive_location": ARCHIVE_DIR,
        "reviews": []
    }
    
    # Scan for dated folders
    if os.path.exists(ARCHIVE_DIR):
        for folder_name in sorted(os.listdir(ARCHIVE_DIR), reverse=True):
            folder_path = os.path.join(ARCHIVE_DIR, folder_name)
            if os.path.isdir(folder_path):
                summary_file = os.path.join(folder_path, "run_summary.json")
                if os.path.exists(summary_file):
                    with open(summary_file, "r", encoding="utf-8") as f:
                        summary = json.load(f)
                    index["reviews"].append({
                        "date": folder_name,
                        "status": "Success" if summary.get("overall_success") else "Partial",
                        "timestamp": summary.get("timestamp")
                    })
    
    index_file = os.path.join(ARCHIVE_DIR, "index.json")
    with open(index_file, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
    
    logger.info(f"Index updated: {len(index['reviews'])} review(s)")


def send_completion_notification(success, dated_folder, date_str):
    """Log completion status."""
    # BUG FIX: was referencing undefined `status` variable — now uses `success` correctly
    status = "SUCCESS" if success else "PARTIAL/FAILED"
    logger.info("\n" + "=" * 70)
    logger.info("EXECUTION COMPLETE")
    logger.info("=" * 70)
    logger.info(f"Status: {status}")
    logger.info(f"Date: {date_str}")
    logger.info(f"Archive: {dated_folder}")
    logger.info(f"Log: {log_file}")


def main():
    """Main orchestration function."""
    logger.info("=" * 70)
    logger.info("ORCHESTRATOR AGENT: WEEKLY LITERATURE REVIEW")
    logger.info("=" * 70)
    logger.info(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Base Directory: {BASE_DIR}")
    
    # Create dated folder
    dated_folder, date_str = create_dated_folder()
    
    # Track success of each step
    success = {
        "arxiv": False,
        "reviewer": False,
        "editor": False,
        "upload": False,
        "archive": False,
    }
    
    # Run pipeline
    if run_arxiv_agent():
        success["arxiv"] = True
    
    if success["arxiv"] and run_reviewer_agent():
        success["reviewer"] = True
    
    if success["reviewer"] and run_editor_agent():
        success["editor"] = True
    
    if success["editor"] and run_upload_agent():
        success["upload"] = True
    
    # Archive files
    if success["editor"]:
        success["archive"] = archive_files(dated_folder, date_str)
    
    # Create reports
    create_summary(dated_folder, date_str, success)
    create_index()
    
    # Send notification
    overall_success = all(success.values())
    send_completion_notification(overall_success, dated_folder, date_str)
    
    logger.info("\n" + "=" * 70)
    logger.info("ORCHESTRATION COMPLETE")
    logger.info("=" * 70 + "\n")
    
    return 0 if overall_success else 1


if __name__ == "__main__":
    sys.exit(main())
