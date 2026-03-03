---
name: update-dashboard
description: Refresh Dashboard.md with the current state of the Obsidian vault
---

# Update Dashboard Skill

This skill instructs the AI Employee to refresh the Dashboard.md file with the latest vault state.

## When to Use
- After processing items from `Needs_Action/`
- When the user asks for a status update
- On a scheduled basis (e.g., every morning)
- After any significant vault change

## Steps

1. **Count items** in each key folder:
   - `Inbox/` — files waiting to be picked up by the watcher
   - `Needs_Action/` — action items waiting to be processed
   - `Pending_Approval/` — items requiring human approval
   - `Done/` — completed items (count today's only)

2. **Read recent logs** from `AI_Employee_Vault/Logs/` (last 3 days):
   - Parse each JSON log entry
   - Extract the 10 most recent actions

3. **List pending tasks** from `Needs_Action/`:
   - Parse each `.md` file's frontmatter
   - Show file name, type, received time, and priority

4. **Regenerate** `AI_Employee_Vault/Dashboard.md` with:
   - System status table
   - Pending tasks table
   - Recent activity table
   - Quick stats summary

5. **Verify** the dashboard renders correctly in Obsidian

## Quick Method

The fastest way to update the dashboard is via the orchestrator:

```bash
python orchestrator.py --once
```

This automatically scans the vault and updates Dashboard.md.

## Manual Override

If you need to update the dashboard without processing items:

```python
from orchestrator import Orchestrator
orch = Orchestrator("AI_Employee_Vault")
orch.update_dashboard()
```
