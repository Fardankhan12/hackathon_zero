---
name: ralph-loop
description: Autonomous multi-step task completion using the Ralph Wiggum persistence loop
---

# Ralph Loop Skill

Keep the AI Employee working on a task until it's complete, using the "Ralph Wiggum" stop-hook pattern.

## When to Use
- Multi-step tasks that need autonomous completion
- Processing a backlog of items
- Any task that should run until a condition is met

## Completion Strategies

### 1. Promise-based (Simple)
Claude outputs `TASK_COMPLETE` when done.

```bash
python ralph_wiggum.py --prompt "Process all files in Needs_Action" --completion-promise "TASK_COMPLETE"
```

### 2. File-movement (Advanced)
Loop detects when a specific file moves to Done/.

```bash
python ralph_wiggum.py --prompt "Process invoice.md" --watch-file "AI_Employee_Vault/Needs_Action/invoice.md"
```

### 3. Inbox-empty (Auto)
Loop stops when Needs_Action/ is empty.

## Commands
```bash
# Simple loop
python ralph_wiggum.py --prompt "Process all pending items" --max-iterations 10

# With timeout
python ralph_wiggum.py --prompt "Weekly audit" --timeout 30

# Check status
python ralph_wiggum.py --status
```

## Safety
- Max iterations limit (default: 10)
- Timeout limit (default: 30 minutes)
- State persisted to `.ralph_state/` for recovery
- All iterations logged to `Logs/`
