---
name: watch-gmail
description: Monitor Gmail for unread important emails, create action files in Needs_Action/
---

# Watch Gmail Skill

Monitor Gmail inbox for unread important emails and create action files for processing.

## When to Use
- When setting up continuous Gmail monitoring
- When manually checking for new emails to process
- When the Gmail watcher detects new messages

## Prerequisites
- Google Cloud project with Gmail API enabled
- OAuth2 credentials (`credentials.json`) in project root
- Python packages: `google-auth-oauthlib`, `google-api-python-client`

## Setup (One-Time)
1. Go to https://console.cloud.google.com/
2. Create a project → Enable Gmail API
3. Create OAuth2 credentials (Desktop App)
4. Download `credentials.json` to project root
5. Run `python watchers/gmail_watcher.py --auth` to complete OAuth flow

## Steps

1. **Authenticate** with Gmail API using stored OAuth2 token
2. **Query** for unread important emails: `is:unread is:important`
3. **For each new email**, create an action file:
   - Filename: `EMAIL_<message_id>.md`
   - Location: `AI_Employee_Vault/Needs_Action/`
   - Include: sender, subject, snippet, received time, priority
4. **Mark** processed IDs to prevent duplicates
5. **Log** detection events to `AI_Employee_Vault/Logs/`
6. **Update Dashboard** via `python orchestrator.py --once`

## Action File Format

```markdown
---
type: email
from: sender@example.com
subject: Invoice #1234
received: 2026-02-27T08:00:00
priority: high
status: pending
---

## Email Content
Preview of the email body...

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
```

## Running

```bash
# Start continuous monitoring
python watchers/gmail_watcher.py

# Single check
python watchers/gmail_watcher.py --once

# First-time auth setup
python watchers/gmail_watcher.py --auth
```

## Rules
- Follow `Company_Handbook.md` for email handling rules
- Never auto-reply without human approval for new contacts
- Flag emails with payment/invoice keywords as high priority
