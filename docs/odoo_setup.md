# Odoo Community Setup Guide

## Overview
Odoo Community is used as the accounting system for the AI Employee. It runs locally and is accessed via JSON-RPC through `mcp_servers/odoo_server.py`.

## Option 1: Docker (Recommended)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed

### Setup
```bash
# Pull and run Odoo 19 + PostgreSQL
docker run -d --name odoo-db -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo -e POSTGRES_DB=postgres postgres:16

docker run -d --name odoo -p 8069:8069 --link odoo-db:db -e HOST=db -e USER=odoo -e PASSWORD=odoo odoo:19.0
```

### Access
- Open http://localhost:8069 in your browser
- Create a database named `ai_employee`
- Set admin password
- Install the **Accounting** module from the Apps page

## Option 2: Local Python Install (Windows)

### Prerequisites
- PostgreSQL 16+ installed
- Python 3.13+

### Setup
```bash
# Create Python virtualenv for Odoo
python -m venv odoo_env
odoo_env\Scripts\activate

# Clone Odoo
git clone https://github.com/odoo/odoo.git --branch 19.0 --depth 1

# Install dependencies
cd odoo
pip install -r requirements.txt

# Start Odoo
python odoo-bin -d ai_employee -r odoo -w odoo --db_host localhost
```

## Configuration

Add to your `.env`:
```env
ODOO_URL=http://localhost:8069
ODOO_DB=ai_employee
ODOO_USER=admin
ODOO_PASSWORD=your_admin_password
```

## Test Connection
```bash
python mcp_servers/odoo_server.py --test
```

## Initial Setup in Odoo
1. Go to http://localhost:8069
2. Install **Invoicing** module (or full Accounting)
3. Set up your company details
4. Create a default bank journal
5. Add chart of accounts (auto-generated for your country)

## MCP Server Tools
| Tool | Description |
|------|-------------|
| `create_invoice` | Create customer/vendor invoices |
| `list_invoices` | List with status filter |
| `record_payment` | Record payments |
| `get_balance` | Account balances |
| `list_transactions` | Recent journal entries |
