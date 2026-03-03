---
name: watch-linkedin
description: Monitor LinkedIn notifications and messages for business-relevant activity
---

# Watch LinkedIn Skill

Monitor LinkedIn for new notifications, connection requests, and messages that need attention.

## When to Use
- When monitoring LinkedIn for business leads or messages
- When checking for responses to posted content
- When tracking engagement on business posts

## Prerequisites
- Playwright installed: `pip install playwright && playwright install chromium`
- LinkedIn session saved in persistent browser context
- First login must be done manually (with 2FA if enabled)

## Setup (One-Time)
1. Run `python watchers/linkedin_watcher.py --login`
2. Log in to LinkedIn manually in the opened browser
3. Complete any 2FA verification
4. Close browser — session is saved to `.linkedin_session/`

## Steps

1. **Launch** Playwright with persistent browser context (headless)
2. **Navigate** to LinkedIn notifications page
3. **Scan** for unread notifications matching business keywords:
   - Connection requests
   - Messages containing: "pricing", "quote", "project", "opportunity"
   - Post engagement (comments, shares) above threshold
4. **Create action files** in `AI_Employee_Vault/Needs_Action/`:
   - Filename: `LINKEDIN_<type>_<timestamp>.md`
   - Include: notification type, sender, content preview, URL
5. **Log** events to `AI_Employee_Vault/Logs/`
6. **Close** browser session cleanly

## Action File Format

```markdown
---
type: linkedin_notification
subtype: message
from: John Doe
received: 2026-02-27T09:00:00
priority: medium
status: pending
url: https://www.linkedin.com/messaging/thread/...
---

## LinkedIn Message
John Doe sent you a message about a potential project...

## Suggested Actions
- [ ] Reply to message
- [ ] Add to CRM/contacts
- [ ] Schedule follow-up call
```

## Running

```bash
# Start monitoring
python watchers/linkedin_watcher.py

# Single check
python watchers/linkedin_watcher.py --once

# Initial login
python watchers/linkedin_watcher.py --login
```

## Rules
- Never auto-reply to LinkedIn messages without approval
- Flag connection requests from potential clients as high priority
- Respect LinkedIn rate limits (max 20 page loads per session)

> ⚠️ **Note:** LinkedIn automation is against LinkedIn's ToS. Use responsibly.
