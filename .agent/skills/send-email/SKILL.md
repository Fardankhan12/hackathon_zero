---
name: send-email
description: Draft and send emails via Gmail API with HITL approval for sensitive sends
---

# Send Email Skill

Draft and send emails through the Gmail API, with human-in-the-loop approval for sensitive sends.

## When to Use
- When an approved action requires sending an email
- When drafting a reply to an incoming email
- When the orchestrator triggers an email action from a plan
- When manually composing and sending business emails

## Prerequisites
- Google Cloud project with Gmail API enabled
- OAuth2 credentials configured (see `watch-gmail` skill)
- `google-auth-oauthlib`, `google-api-python-client` installed

## Steps

1. **Read** the email action file (from `Approved/` or `Plans/`):
   - `to` — recipient email address
   - `subject` — email subject line
   - `body` — email content (markdown or plain text)
   - `attachments` — optional file paths
2. **Check** if the recipient is a known contact:
   - Known → proceed to draft
   - Unknown → create approval request in `Pending_Approval/`
3. **If DRY_RUN mode**: Log email details and exit without sending
4. **Draft** the email using Gmail API
5. **Send** the email (or save as draft if `--draft-only`)
6. **Log** the send action to `AI_Employee_Vault/Logs/`
7. **Move** the action file to `Done/`
8. **Update Dashboard**

## Email Action Format

```markdown
---
type: email_send
to: client@example.com
subject: Re: Invoice #1234
priority: high
status: approved
---

## Email Body

Dear Client,

Please find the requested invoice attached.

Best regards,
[Your Name]

## Attachments
- /path/to/invoice_1234.pdf
```

## Running

```bash
# Send all approved emails
python mcp_servers/email_server.py --send

# Draft only (save to Gmail drafts)
python mcp_servers/email_server.py --draft-only

# Dry run (log without sending)
python mcp_servers/email_server.py --dry-run
```

## MCP Server Tools

The Email MCP server exposes these tools for Claude Code:

| Tool | Description |
|------|-------------|
| `send_email` | Send an email to a recipient |
| `draft_email` | Create a draft in Gmail |
| `search_emails` | Search inbox by query |
| `get_email` | Read a specific email by ID |

## Rules
- **DRY_RUN is ON by default** — no emails sent until explicitly disabled
- New contacts always require HITL approval
- Bulk sends (>3 recipients) always require approval
- Log every email sent with full details
- Never send emails containing passwords or API keys
- Follow `Company_Handbook.md` communication style
