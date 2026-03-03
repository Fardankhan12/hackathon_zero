---
name: watch-whatsapp
description: Monitor WhatsApp Web for urgent business messages using Playwright
---

# Watch WhatsApp Skill

Monitor WhatsApp Web for business-critical messages using Playwright browser automation.

## When to Use
- When monitoring WhatsApp for urgent client messages
- When tracking keywords like "invoice", "payment", "urgent"
- When watching for new business inquiries

## Prerequisites
- Playwright installed: `pip install playwright && playwright install chromium`
- WhatsApp Web session saved in persistent browser context
- First login requires scanning QR code from your phone

## Setup (One-Time)
1. Run `python watchers/whatsapp_watcher.py --login`
2. Scan the WhatsApp Web QR code with your phone
3. Wait for WhatsApp to load completely
4. Close browser — session is saved to `.whatsapp_session/`

## Steps

1. **Launch** Playwright with persistent browser context (headless)
2. **Navigate** to WhatsApp Web (`https://web.whatsapp.com`)
3. **Wait** for chat list to load
4. **Scan** for unread messages matching business keywords:
   - `urgent`, `asap`, `invoice`, `payment`, `help`
   - `pricing`, `quote`, `project`, `deadline`
5. **For each matching message**, create action file:
   - Filename: `WHATSAPP_<sender>_<timestamp>.md`
   - Location: `AI_Employee_Vault/Needs_Action/`
   - Include: sender name, message preview, keyword matches
6. **Log** events to `AI_Employee_Vault/Logs/`
7. **Close** browser session cleanly

## Action File Format

```markdown
---
type: whatsapp_message
from: Client A
received: 2026-02-27T10:30:00
priority: high
keywords: invoice, urgent
status: pending
---

## WhatsApp Message
"Hi, I need the invoice sent urgently for Project X..."

## Suggested Actions
- [ ] Reply to message
- [ ] Create invoice if needed
- [ ] Flag for human response
```

## Running

```bash
# Start monitoring (checks every 30s)
python watchers/whatsapp_watcher.py

# Single check
python watchers/whatsapp_watcher.py --once

# Initial QR login
python watchers/whatsapp_watcher.py --login
```

## Rules
- **Never auto-reply** to WhatsApp messages without human approval
- Flag messages with payment/invoice keywords as high priority
- Respect WhatsApp rate limits — avoid rapid navigation
- Keep session alive by checking at reasonable intervals (30s+)

> ⚠️ **Note:** WhatsApp Web automation may violate WhatsApp's ToS. Use at your own risk.
