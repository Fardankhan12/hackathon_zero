# Windows Task Scheduler Setup Guide

## Overview

Use Windows Task Scheduler to automate your AI Employee on a schedule — no need to keep terminals open.

## Scheduled Tasks

### 1. Daily Morning Run (8:00 AM)

Processes any overnight items, updates the dashboard.

**PowerShell script** (`scripts/daily_morning.ps1`):
```powershell
Set-Location "C:\Users\Fahad Hussain\Documents\GitHub\hackathon_zero"
python orchestrator.py --once --plan
```

**Task Scheduler setup:**
1. Open Task Scheduler → Create Basic Task
2. Name: `AI Employee - Daily Morning`
3. Trigger: Daily at 8:00 AM
4. Action: Start a program
   - Program: `powershell.exe`
   - Arguments: `-ExecutionPolicy Bypass -File "C:\Users\Fahad Hussain\Documents\GitHub\hackathon_zero\scripts\daily_morning.ps1"`
5. Finish

### 2. Hourly Gmail Check

Checks Gmail every hour for new important emails.

**PowerShell script** (`scripts/hourly_gmail.ps1`):
```powershell
Set-Location "C:\Users\Fahad Hussain\Documents\GitHub\hackathon_zero"
python watchers/gmail_watcher.py --once
```

**Task Scheduler setup:**
1. Create Basic Task → Name: `AI Employee - Hourly Gmail`
2. Trigger: Daily, repeat every 1 hour for 24 hours
3. Action: Start a program
   - Program: `powershell.exe`
   - Arguments: `-ExecutionPolicy Bypass -File "C:\Users\Fahad Hussain\Documents\GitHub\hackathon_zero\scripts\hourly_gmail.ps1"`

### 3. LinkedIn Post Check (10:00 AM, Mon-Fri)

Checks for approved LinkedIn posts and publishes them.

**PowerShell script** (`scripts/linkedin_post.ps1`):
```powershell
Set-Location "C:\Users\Fahad Hussain\Documents\GitHub\hackathon_zero"
python actions/linkedin_poster.py --post
```

**Task Scheduler setup:**
1. Create Basic Task → Name: `AI Employee - LinkedIn Post`
2. Trigger: Weekly (Mon-Fri) at 10:00 AM
3. Action: Start a program (same pattern as above)

## Quick Setup via Command Line

```powershell
# Create daily task
schtasks /create /tn "AIEmployee-DailyMorning" /tr "powershell -ExecutionPolicy Bypass -File scripts\daily_morning.ps1" /sc daily /st 08:00

# Create hourly Gmail task
schtasks /create /tn "AIEmployee-HourlyGmail" /tr "powershell -ExecutionPolicy Bypass -File scripts\hourly_gmail.ps1" /sc hourly

# List tasks
schtasks /query /tn "AIEmployee*"

# Delete a task
schtasks /delete /tn "AIEmployee-DailyMorning" /f
```

## Notes
- Ensure Python is in your system PATH
- Tasks run even if you're not logged in (check "Run whether user is logged on or not")
- For LinkedIn/WhatsApp tasks, the browser session must be active
