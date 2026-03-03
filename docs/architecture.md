# Architecture Documentation

## System Overview

The AI Employee is a local-first, agent-driven digital FTE (Full-Time Equivalent) that autonomously manages personal and business affairs using an Obsidian vault as the dashboard and Python scripts as the execution layer.

```
                    +------------------+
                    |   Obsidian Vault  |
                    | (Dashboard + UI) |
                    +--------+---------+
                             |
              +--------------+--------------+
              |                             |
     +--------v--------+         +---------v--------+
     |    Watchers      |         |   Orchestrator   |
     | (Perception)     |         |   (Brain)        |
     +--------+---------+         +---------+--------+
              |                             |
   +----------+----------+      +----------+----------+
   |    |     |    |     |      |    |     |    |     |
   v    v     v    v     v      v    v     v    v     v
  FS  Gmail  WA  LI  Social   Plan HITL  CEO  Ralph  Watchdog
                                     |
                              +------+------+
                              |             |
                        +-----v---+   +-----v----+
                        | Actions |   | MCP Svrs |
                        | (Hands) |   | (APIs)   |
                        +---------+   +----------+
```

## Components

### 1. Watchers (Perception Layer)
Lightweight Python scripts that monitor external channels and create action files.

| Watcher | File | Channel |
|---------|------|---------|
| File System | `watchers/filesystem_watcher.py` | Local file drops |
| Gmail | `watchers/gmail_watcher.py` | Email (OAuth2) |
| WhatsApp | `watchers/whatsapp_watcher.py` | WhatsApp Web |
| LinkedIn | `watchers/linkedin_watcher.py` | LinkedIn |

All watchers extend `watchers/base_watcher.py` which provides:
- `check_for_updates()` — detect new items
- `create_action_file()` — write to Needs_Action/
- `log_action()` — audit logging

### 2. Orchestrator (Brain)
The master script `orchestrator.py` runs the main loop:

1. Scan `Needs_Action/` for new items
2. Process each item (categorize, create plan)
3. Check `Approved/` and `Rejected/` for HITL decisions
4. Update `Dashboard.md`
5. Log all actions

Key flags:
- `--once` — single run
- `--plan` — enable plan creation
- `--interval N` — continuous mode with N-second intervals

### 3. Actions (Execution Layer)

| Action | File | Purpose |
|--------|------|---------|
| LinkedIn Poster | `actions/linkedin_poster.py` | Draft + publish LinkedIn posts |
| Social Poster | `actions/social_poster.py` | Facebook, Instagram, Twitter |
| CEO Briefing | `actions/ceo_briefing.py` | Weekly audit + briefing |

### 4. MCP Servers (API Layer)

| Server | File | API |
|--------|------|-----|
| Email | `mcp_servers/email_server.py` | Gmail API (OAuth2) |
| Odoo Accounting | `mcp_servers/odoo_server.py` | Odoo JSON-RPC |

### 5. Utilities

| Utility | File | Purpose |
|---------|------|---------|
| Retry Handler | `utils/retry_handler.py` | Exponential backoff, error categories |
| Watchdog | `utils/watchdog_process.py` | Process health monitoring |
| Ralph Wiggum | `ralph_wiggum.py` | Autonomous task loop |

## Data Flow

```
External Input → Watcher → Needs_Action/ → Orchestrator → Plan.md
                                                       → Done/
                                                       → Dashboard.md

Sensitive Action → Pending_Approval/ → Human Review → Approved/ → Execute
                                                   → Rejected/ → Log + Skip
```

## Vault Structure

```
AI_Employee_Vault/
├── Inbox/              ← Drop files here
├── Needs_Action/       ← Watchers write here
├── Done/               ← Completed items
├── Plans/              ← Generated plans
├── Posts/              ← Social media drafts
├── Briefings/          ← CEO briefings
├── Accounting/         ← Transaction tracking
├── Logs/               ← JSON audit logs
├── Pending_Approval/   ← HITL: awaiting review
├── Approved/           ← HITL: approved
├── Rejected/           ← HITL: rejected
├── Dashboard.md        ← Live status
├── Company_Handbook.md ← AI behavior rules
└── Business_Goals.md   ← KPIs and targets
```

## Agent Skills (12 total)

| Skill | Description |
|-------|-------------|
| `process-inbox` | Process Needs_Action items |
| `update-dashboard` | Refresh Dashboard.md |
| `watch-gmail` | Gmail monitoring |
| `watch-whatsapp` | WhatsApp monitoring |
| `watch-linkedin` | LinkedIn monitoring |
| `post-linkedin` | LinkedIn posting |
| `post-social` | Cross-platform social posting |
| `create-plan` | Plan.md generation |
| `handle-approvals` | HITL approval workflow |
| `send-email` | Email via Gmail API |
| `manage-accounting` | Odoo accounting |
| `generate-briefing` | CEO briefing generation |
| `ralph-loop` | Autonomous task loop |

## Security

- Credentials in `.env` (never committed)
- OAuth2 for Gmail (token.json)
- Playwright sessions for social media
- DRY_RUN mode for safe testing
- HITL approval for all sensitive actions
- Full audit logging in Logs/

## Lessons Learned

1. **Windows Unicode**: Python on Windows cp1252 can't handle emoji — use ASCII markers
2. **SSL Issues**: VPN/antivirus can block OAuth — disable SSL verification for auth
3. **Gmail Scope**: `is:unread is:important` is too narrow — use `is:unread newer_than:1d`
4. **Port Conflicts**: Use `port=0` for OAuth redirect to auto-select available port
5. **Playwright Sessions**: Browser sessions expire — build re-login flows
6. **File Locking**: Obsidian may lock files — use atomic writes with temp files
