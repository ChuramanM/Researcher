# Install and Run Orchestrator Task Scheduler
# Run this script with elevated (Admin) privileges

# Check for admin
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")

if (-not $isAdmin) {
    Write-Host "This script must run as Administrator. Relaunching..." -ForegroundColor Yellow
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit
}

# Configuration
$taskName = "Weekly Literature Review (Monday 8 AM)"
$taskDescription = "Run orchestrator_agent.py to update literature review every Monday at 8:00 AM"
$scriptPath = "D:\PhD\Claude\CLAUDE\run_orchestrator.bat"
$launchTime = "08:00:00"  # Change to desired time (HH:MM:SS format)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  ORCHESTRATOR TASK SCHEDULER SETUP" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Check if task already exists
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue

if ($existingTask) {
    Write-Host "[INFO] Task '$taskName' already exists." -ForegroundColor Yellow
    Write-Host "[?] Do you want to REPLACE it? (Y/N)" -ForegroundColor Yellow
    $response = Read-Host
    
    if ($response -eq "Y" -or $response -eq "y") {
        Write-Host "[*] Deleting existing task..." -ForegroundColor Yellow
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
        Write-Host "[OK] Task deleted." -ForegroundColor Green
    } else {
        Write-Host "[ABORT] Keeping existing task." -ForegroundColor Yellow
        exit
    }
}

# Verify script exists
if (-not (Test-Path $scriptPath)) {
    Write-Host "[ERROR] Script not found: $scriptPath" -ForegroundColor Red
    Write-Host "[HINT] Ensure run_orchestrator.bat exists in D:\PhD\Claude\CLAUDE\" -ForegroundColor Yellow
    exit 1
}

Write-Host "[OK] Script found: $scriptPath" -ForegroundColor Green
Write-Host ""

# Create trigger (Every Monday at specified time)
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At $launchTime

# Create action
$action = New-ScheduledTaskAction `
    -Execute "cmd.exe" `
    -Argument "/c `"$scriptPath`"" `
    -WorkingDirectory "D:\PhD\Claude\CLAUDE"

# Create settings
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -RunWithHighestPrivilege `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew

# Create the task
Write-Host "[*] Creating scheduled task..." -ForegroundColor Cyan
Register-ScheduledTask `
    -TaskName $taskName `
    -Description $taskDescription `
    -Trigger $trigger `
    -Action $action `
    -Settings $settings `
    -RunLevel Highest `
    -Force | Out-Null

Write-Host "[OK] Task created successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Task Details:" -ForegroundColor Cyan
Write-Host "  Name:        $taskName"
Write-Host "  Description: $taskDescription"
Write-Host "  Schedule:    Every Monday at $launchTime"
Write-Host "  Script:      $scriptPath"
Write-Host "  User:        SYSTEM (runs with highest privileges)"
Write-Host ""

# Display verification
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Verifying task..." -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Get-ScheduledTask -TaskName $taskName | Format-List TaskName, Description, @{Name="NextRunTime";Expression={$_.NextRunTime}}
Write-Host ""

# Offer to run manually now
Write-Host "[?] Do you want to test the task by running it NOW? (Y/N)" -ForegroundColor Yellow
$response = Read-Host

if ($response -eq "Y" -or $response -eq "y") {
    Write-Host "[*] Starting scheduled task..." -ForegroundColor Cyan
    Start-ScheduledTask -TaskName $taskName
    Write-Host "[OK] Task started. Check orchestrator_logs/ folder for progress." -ForegroundColor Green
    Write-Host ""
    Write-Host "[INFO] Waiting 5 seconds before checking status..." -ForegroundColor Gray
    Start-Sleep -Seconds 5
    
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName
    Write-Host "Task Status:" -ForegroundColor Cyan
    Write-Host "  Last Run Time:    $($taskInfo.LastRunTime)"
    Write-Host "  Next Run Time:    $($taskInfo.NextRunTime)"
    Write-Host "  Last Task Result: $($taskInfo.LastTaskResult)"
    Write-Host ""
    Write-Host "[*] To monitor progress, open: D:\PhD\Claude\CLAUDE\orchestrator_logs\" -ForegroundColor Yellow
} else {
    Write-Host "[INFO] You can manually start the task by running:" -ForegroundColor Yellow
    Write-Host "    Start-ScheduledTask -TaskName `"$taskName`"" -ForegroundColor Gray
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "SETUP COMPLETE!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Task will run every Monday at $launchTime" -ForegroundColor Gray
Write-Host "  2. Check D:\PhD\Claude\CLAUDE\literature_reviews_archive\ for results" -ForegroundColor Gray
Write-Host "  3. Review logs in D:\PhD\Claude\CLAUDE\orchestrator_logs\" -ForegroundColor Gray
Write-Host ""
