---
name: generate-briefing
description: Generate weekly CEO Briefing reports with business audit, task summary, and proactive suggestions
---

# Generate Briefing Skill

Create "Monday Morning CEO Briefing" reports by auditing vault activity.

## When to Use
- Every Monday morning (scheduled)
- When the user asks for a business summary
- When a weekly audit is needed
- End of month / quarter reporting

## What It Analyzes
1. **Done/** — Completed tasks and their categories
2. **Logs/** — All actions taken, errors, channel breakdown
3. **Business_Goals.md** — Targets and KPIs
4. **Accounting data** — Transactions and subscriptions (if Odoo connected)

## Briefing Sections
- Executive Summary
- Tasks Completed (by category)
- Action Log Summary
- Channel Activity (Email, WhatsApp, LinkedIn, etc.)
- Bottlenecks
- Proactive Suggestions
- Business Goals Progress
- Upcoming Deadlines

## Commands
```bash
# Generate briefing for last 7 days
python actions/ceo_briefing.py

# Custom period
python actions/ceo_briefing.py --days 14
```

## Output
Saved to: `AI_Employee_Vault/Briefings/YYYY-MM-DD_CEO_Briefing.md`
