# Personal AI Employee - Gold Tier

> Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.

A **Digital FTE** (Full-Time Equivalent) built with Claude Code and Obsidian. This Gold tier adds full cross-domain integration, Odoo accounting, social media posting, CEO briefings, error recovery, and autonomous task completion.

## Architecture

```
External Inputs ──> Watchers ──> Needs_Action/ ──> Orchestrator ──> Plan.md
                                                                ──> Done/
                                                                ──> Dashboard.md

Sensitive Action ──> Pending_Approval/ ──> Human ──> Approved/ ──> Execute
                                                  ──> Rejected/ ──> Log
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy and configure .env
cp .env.example .env

# 3. Run the orchestrator
python orchestrator.py --once --plan

# 4. Start file watcher (continuous)
python watchers/filesystem_watcher.py

# 5. Start Gmail watcher (after OAuth setup)
python watchers/gmail_watcher.py --auth
python watchers/gmail_watcher.py
```

## Components

### Watchers (Perception)
| Watcher | Channel | Auth |
|---------|---------|------|
| `watchers/filesystem_watcher.py` | Local files | None |
| `watchers/gmail_watcher.py` | Gmail | OAuth2 |
| `watchers/whatsapp_watcher.py` | WhatsApp | Playwright session |
| `watchers/linkedin_watcher.py` | LinkedIn | Playwright session |

### Actions (Execution)
| Action | Purpose |
|--------|---------|
| `actions/linkedin_poster.py` | LinkedIn post drafts + publish |
| `actions/social_poster.py` | Facebook, Instagram, Twitter |
| `actions/ceo_briefing.py` | Weekly CEO Briefing generation |

### MCP Servers (APIs)
| Server | API |
|--------|-----|
| `mcp_servers/email_server.py` | Gmail (send/draft) |
| `mcp_servers/odoo_server.py` | Odoo Accounting (invoices/payments) |

### Utilities
| Utility | Purpose |
|---------|---------|
| `utils/retry_handler.py` | Error recovery + exponential backoff |
| `utils/watchdog_process.py` | Process health monitoring |
| `ralph_wiggum.py` | Autonomous multi-step task loop |

### Agent Skills (13 total)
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

## Documentation
- [Architecture](docs/architecture.md) — System design + lessons learned
- [Credential Setup](docs/credential_setup.md) — Gmail, WhatsApp, LinkedIn auth
- [Odoo Setup](docs/odoo_setup.md) — Accounting system setup
- [Scheduler Setup](docs/scheduler_setup.md) — Windows Task Scheduler automation

## Tier Status: Gold
- [x] Bronze — Foundation (vault, watcher, skills)
- [x] Silver — Functional Assistant (multi-channel, HITL, plans)
- [x] Gold — Autonomous Employee (accounting, social, briefings, Ralph Wiggum)
