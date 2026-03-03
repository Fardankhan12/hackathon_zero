---
name: create-plan
description: Analyze action items in Needs_Action/ and create structured Plan.md files with reasoning
---

# Create Plan Skill

Analyze pending action items and create structured plans with step-by-step instructions.

## When to Use
- When new items appear in `Needs_Action/`
- When the orchestrator detects items requiring multi-step processing
- When manually triggered to plan upcoming tasks
- After any watcher creates new action files

## Steps

1. **Read** all `.md` files in `AI_Employee_Vault/Needs_Action/`
2. **For each file**, parse YAML frontmatter to understand:
   - `type` — file_drop, email, linkedin_notification, etc.
   - `priority` — urgency level
   - `from` — source/sender
3. **Read context** from:
   - `AI_Employee_Vault/Company_Handbook.md` — rules and boundaries
   - `AI_Employee_Vault/Business_Goals.md` — current objectives
4. **Reason** about the best course of action:
   - What category does this item belong to?
   - What are the required steps to handle it?
   - Does it need human approval?
   - What is the expected outcome?
5. **Create Plan** in `AI_Employee_Vault/Plans/`:

```markdown
---
created: 2026-02-27T08:00:00
source: EMAIL_abc123.md
type: action_plan
status: pending
priority: high
requires_approval: false
---

# Plan: Respond to Client Invoice Request

## Objective
Reply to Client A's email requesting invoice #1234.

## Steps
- [ ] Locate invoice #1234 in records
- [ ] Attach invoice PDF to reply
- [ ] Draft professional response
- [ ] Send reply (requires approval if new contact)

## Approval Required
No — known contact, standard reply.

## Expected Outcome
Client receives invoice within 2 hours.
```

6. **Log** plan creation to `AI_Employee_Vault/Logs/`
7. **Update Dashboard** with new plan count

## Reasoning Templates

### File Drop
- Identify file type (invoice, document, image, data)
- Suggest: review, categorize, forward, archive

### Email
- Assess urgency from subject/keywords
- Draft response outline
- Flag payments/invoices for finance tracking

### LinkedIn Notification
- Categorize: lead, engagement, connection request
- Suggest: reply, add to CRM, schedule follow-up

### Unknown Type
- Create note requesting human clarification
- Set priority to medium
- Place in `Pending_Approval/` if sensitive

## Running

```bash
# Process all pending items and create plans
python orchestrator.py --once --plan

# Or instruct the AI:
# "Read all files in Needs_Action/ and create a plan for each one"
```

## Rules
- Every action item must have a plan before execution
- Plans for sensitive actions must be routed to `Pending_Approval/`
- Reference `Business_Goals.md` for prioritization
- Include checkboxes so humans can track progress in Obsidian
