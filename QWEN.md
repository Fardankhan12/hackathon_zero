# QWEN.md - Project Context

## Project Overview

**hackathon_zero** is a hackathon project focused on building a **Personal AI Employee** (Digital FTE - Full-Time Equivalent). This is an autonomous AI agent system that manages personal and business affairs 24/7 using:

- **Claude Code** as the reasoning engine
- **Obsidian** (Markdown) as the knowledge base and GUI dashboard
- **Python "Watcher" scripts** for monitoring inputs (Gmail, WhatsApp, filesystem)
- **MCP (Model Context Protocol) servers** for external actions (browser automation, email, payments)

The architecture follows a **local-first, agent-driven, human-in-the-loop** design pattern.

### Key Concepts

| Concept | Description |
|---------|-------------|
| **Watchers** | Lightweight Python scripts that monitor Gmail, WhatsApp, and filesystems to trigger AI actions |
| **Ralph Wiggum Loop** | A persistence pattern using a Stop hook to keep Claude iterating until tasks are complete |
| **Human-in-the-Loop** | Sensitive actions require approval via file movement (/Pending_Approval → /Approved) |
| **CEO Briefing** | Autonomous weekly business audit generating revenue/bottleneck reports |

---

## Directory Structure

```
hackathon_zero/
├── .qwen/skills/           # Qwen skill configurations
│   └── browsing-with-playwright/
│       ├── SKILL.md        # Playwright MCP usage documentation
│       ├── scripts/        # Server management scripts
│       └── references/     # Tool reference documentation
├── Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md  # Main hackathon guide
├── skills-lock.json        # Skill version tracking
└── QWEN.md                 # This file
```

---

## Available Skills

### browsing-with-playwright

Browser automation via Playwright MCP server for web scraping, form submission, UI testing, and any browser interaction.

**Server Management:**

```bash
# Start server (Windows - use PowerShell or Git Bash)
bash .qwen/skills/browsing-with-playwright/scripts/start-server.sh

# Stop server
bash .qwen/skills/browsing-with-playwright/scripts/stop-server.sh

# Verify server is running
python .qwen/skills/browsing-with-playwright/scripts/verify.py
```

**Key Tools Available:**
- `browser_navigate` - Navigate to URLs
- `browser_snapshot` - Capture accessibility snapshot (preferred over screenshots)
- `browser_click`, `browser_type`, `browser_fill_form` - Element interaction
- `browser_take_screenshot` - Capture screenshots
- `browser_evaluate` - Execute JavaScript
- `browser_run_code` - Run complex Playwright code snippets

**Important:** The `--shared-browser-context` flag is required to maintain browser state across multiple calls.

See `.qwen/skills/browsing-with-playwright/SKILL.md` for detailed usage.

---

## Building and Running

### Prerequisites

| Component | Version | Purpose |
|-----------|---------|---------|
| Claude Code | Active subscription | Primary reasoning engine |
| Obsidian | v1.10.6+ | Knowledge base & dashboard |
| Python | 3.13+ | Watcher scripts & orchestration |
| Node.js | v24+ LTS | MCP servers |
| GitHub Desktop | Latest | Version control |

### Setup Checklist

1. Install all required software
2. Create Obsidian vault named `AI_Employee_Vault`
3. Verify Claude Code: `claude --version`
4. Set up Python virtual environment (UV recommended)
5. Install Playwright: `npm install -D @playwright/mcp`

### Vault Folder Structure

```
AI_Employee_Vault/
├── Inbox/              # Raw incoming items
├── Needs_Action/       # Items requiring processing
├── In_Progress/        # Items being worked on
├── Done/               # Completed items
├── Pending_Approval/   # Awaiting human approval
├── Approved/           # Approved actions ready to execute
├── Plans/              # Multi-step task plans
├── Briefings/          # CEO briefing reports
└── Accounting/         # Financial records
```

---

## Development Conventions

### Coding Style
- Python scripts follow PEP 8 conventions
- Use type hints where applicable
- Scripts should be modular with clear separation of concerns

### Watcher Pattern

All Watcher scripts inherit from a base class:

```python
class BaseWatcher(ABC):
    def check_for_updates(self) -> list:  # Return new items to process
        pass
    
    def create_action_file(self, item) -> Path:  # Create .md in Needs_Action
        pass
    
    def run(self):  # Main loop with error handling
        pass
```

### Human-in-the-Loop Pattern

For sensitive actions, Claude writes approval request files:

```markdown
---
type: approval_request
action: payment
amount: 500.00
status: pending
---

## To Approve
Move this file to /Approved folder.

## To Reject
Move this file to /Rejected folder.
```

---

## Key Documentation

- **[Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md](./Personal%20AI%20Employee%20Hackathon%200_%20Building%20Autonomous%20FTEs%20in%202026.md)** - Complete hackathon guide with architecture, tiered deliverables, and implementation templates

---

## Useful Commands

```bash
# Start Playwright MCP server
bash .qwen/skills/browsing-with-playwright/scripts/start-server.sh

# Verify server
python .qwen/skills/browsing-with-playwright/scripts/verify.py

# Navigate to URL via MCP
python scripts/mcp-client.py call -u http://localhost:8808 -t browser_navigate -p '{"url": "https://example.com"}'

# Take screenshot
python scripts/mcp-client.py call -u http://localhost:8808 -t browser_take_screenshot -p '{"type": "png", "fullPage": true}'
```

---

## Resources

- [Claude Code Documentation](https://claude.com/product/claude-code)
- [Obsidian Download](https://obsidian.md/download)
- [Playwright MCP](https://www.npmjs.com/package/@playwright/mcp)
- [MCP Server Reference](https://github.com/anthropics/claude-code/tree/main/.claude/plugins/ralph-wiggum)
