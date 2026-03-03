---
name: process-inbox
description: Read Needs_Action/ folder, reason about each item, create a plan, and update Dashboard.md
---

# Process Inbox Skill

This skill instructs the AI Employee to process all pending action items in the Obsidian vault.

## When to Use
- When there are new files in `AI_Employee_Vault/Needs_Action/`
- When triggered by the orchestrator after the file watcher detects new input
- When manually invoked to process the inbox

## Steps

1. **Read** all `.md` files in `AI_Employee_Vault/Needs_Action/`
2. **For each file**, parse the YAML frontmatter to understand:
   - `type` — what kind of item this is (file_drop, email, message, etc.)
   - `priority` — how urgent the item is
   - `status` — current processing status
3. **Reason** about the appropriate action:
   - For `file_drop` items: Identify the file type and suggest next steps (review, categorize, forward)
   - For `email` items: Draft a response or flag for human review
   - For unknown types: Create a note requesting human clarification
4. **Create a Plan** in `AI_Employee_Vault/Plans/`:
   - Filename: `PLAN_<descriptive_name>_<date>.md`
   - Include: objective, steps with checkboxes, and any approval requirements
5. **Update Dashboard** by running: `python orchestrator.py --once`
6. **Log** all actions taken to `AI_Employee_Vault/Logs/`

## Rules
- Follow `Company_Handbook.md` for permission boundaries
- Never auto-approve sensitive actions (payments, emails to new contacts)
- If unsure about an action, create an approval request in `Pending_Approval/`

## Example

```bash
# Trigger processing manually
python orchestrator.py --once
```

Or instruct the AI to:
> "Read all files in AI_Employee_Vault/Needs_Action/ and create plans for processing each one. Follow the rules in Company_Handbook.md."
