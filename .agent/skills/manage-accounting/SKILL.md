---
name: manage-accounting
description: Manage business accounting via Odoo Community ERP (invoices, payments, balances)
---

# Manage Accounting Skill

Interact with Odoo Community ERP for accounting operations via JSON-RPC.

## When to Use
- When invoices need to be created
- When payments need to be recorded
- When account balances are needed
- When transaction history is requested
- During CEO briefing generation

## Available Operations

| Tool | Description |
|------|-------------|
| `create_invoice` | Create customer/vendor invoice |
| `list_invoices` | List invoices (all/draft/posted/paid) |
| `record_payment` | Record payment against invoice |
| `get_balance` | Get account balances |
| `list_transactions` | List recent journal entries |

## Commands
```bash
# Test Odoo connection
python mcp_servers/odoo_server.py --test

# View balances
python mcp_servers/odoo_server.py --balance

# List invoices
python mcp_servers/odoo_server.py --list-invoices
```

## Configuration (.env)
```
ODOO_URL=http://localhost:8069
ODOO_DB=ai_employee
ODOO_USER=admin
ODOO_PASSWORD=admin
```

## Prerequisites
- Odoo Community 19+ running locally or on Docker
- See `docs/odoo_setup.md` for installation guide
