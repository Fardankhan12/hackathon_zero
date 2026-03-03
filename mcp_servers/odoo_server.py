# mcp_servers/odoo_server.py - Odoo Community Accounting MCP Server
#
# Integrates with Odoo 19+ via JSON-RPC APIs for accounting operations.
# Supports: invoices, payments, contacts, journal entries, balances.
#
# Usage:
#   python mcp_servers/odoo_server.py                    # Start MCP server
#   python mcp_servers/odoo_server.py --test              # Test connection
#   python mcp_servers/odoo_server.py --dry-run            # Dry-run mode

import os
import sys
import json
import logging
import argparse
import xmlrpc.client
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("OdooMCP")

PROJECT = Path(__file__).parent.parent
VAULT = Path(os.getenv("VAULT_PATH", str(PROJECT / "AI_Employee_Vault")))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# Odoo connection settings from .env
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "ai_employee")
ODOO_USER = os.getenv("ODOO_USER", "admin")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "admin")


class OdooClient:
    """JSON-RPC client for Odoo Community 19+."""

    def __init__(self, url=None, db=None, user=None, password=None):
        self.url = url or ODOO_URL
        self.db = db or ODOO_DB
        self.user = user or ODOO_USER
        self.password = password or ODOO_PASSWORD
        self.uid = None
        self.common = None
        self.models = None
        self.connected = False

    def connect(self):
        """Authenticate with Odoo and get user ID."""
        try:
            self.common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common")
            version = self.common.version()
            logger.info(f"[OK] Odoo server version: {version.get('server_version', 'unknown')}")

            self.uid = self.common.authenticate(self.db, self.user, self.password, {})
            if not self.uid:
                logger.error("[FAIL] Authentication failed. Check credentials.")
                return False

            self.models = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object")
            self.connected = True
            logger.info(f"[OK] Connected to Odoo as user {self.uid}")
            return True
        except Exception as e:
            logger.error(f"[FAIL] Cannot connect to Odoo at {self.url}: {e}")
            self.connected = False
            return False

    def _execute(self, model, method, *args, **kwargs):
        """Execute an Odoo RPC call."""
        if not self.connected:
            if not self.connect():
                return None
        try:
            return self.models.execute_kw(
                self.db, self.uid, self.password,
                model, method, list(args), kwargs
            )
        except Exception as e:
            logger.error(f"[FAIL] Odoo RPC error ({model}.{method}): {e}")
            return None

    # ---- Invoice Operations ----

    def create_invoice(self, partner_name, lines, invoice_type="out_invoice"):
        """Create a customer or vendor invoice."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would create invoice for {partner_name}: {lines}")
            return {"status": "dry_run", "partner": partner_name, "lines": lines}

        # Find or create partner
        partner_id = self._find_or_create_partner(partner_name)
        if not partner_id:
            return {"status": "error", "message": f"Could not find/create partner: {partner_name}"}

        invoice_lines = []
        for line in lines:
            invoice_lines.append((0, 0, {
                "name": line.get("description", "Service"),
                "quantity": line.get("quantity", 1),
                "price_unit": line.get("price", 0),
            }))

        invoice_id = self._execute("account.move", "create", [{
            "move_type": invoice_type,
            "partner_id": partner_id,
            "invoice_line_ids": invoice_lines,
        }])

        if invoice_id:
            logger.info(f"[OK] Invoice created: ID {invoice_id}")
            self._log("invoice_created", {
                "invoice_id": invoice_id,
                "partner": partner_name,
                "total": sum(l.get("price", 0) * l.get("quantity", 1) for l in lines),
            })
        return {"status": "success", "invoice_id": invoice_id}

    def list_invoices(self, status="all", limit=20):
        """List invoices with optional status filter."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would list invoices (status={status}, limit={limit})")
            return {"status": "dry_run", "invoices": []}

        domain = [("move_type", "in", ["out_invoice", "in_invoice"])]
        if status == "draft":
            domain.append(("state", "=", "draft"))
        elif status == "posted":
            domain.append(("state", "=", "posted"))
        elif status == "paid":
            domain.append(("payment_state", "=", "paid"))

        invoices = self._execute(
            "account.move", "search_read", domain,
            fields=["name", "partner_id", "amount_total", "state",
                     "payment_state", "invoice_date", "move_type"],
            limit=limit, order="create_date desc"
        )
        return {"status": "success", "invoices": invoices or []}

    def record_payment(self, invoice_id, amount, payment_method="manual"):
        """Record a payment against an invoice."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would record payment: invoice {invoice_id}, amount {amount}")
            return {"status": "dry_run", "invoice_id": invoice_id, "amount": amount}

        # Register payment via Odoo's payment wizard
        try:
            result = self._execute("account.move", "action_register_payment", [[invoice_id]])
            logger.info(f"[OK] Payment recorded for invoice {invoice_id}: ${amount}")
            self._log("payment_recorded", {
                "invoice_id": invoice_id,
                "amount": amount,
            })
            return {"status": "success", "invoice_id": invoice_id, "amount": amount}
        except Exception as e:
            logger.error(f"[FAIL] Payment registration failed: {e}")
            return {"status": "error", "message": str(e)}

    def get_balance(self):
        """Get current account balances."""
        if DRY_RUN:
            logger.info("[DRY RUN] Would get account balances")
            return {"status": "dry_run", "balances": [
                {"account": "Bank", "balance": 0},
                {"account": "Receivables", "balance": 0},
                {"account": "Payables", "balance": 0},
            ]}

        accounts = self._execute(
            "account.account", "search_read",
            [("account_type", "in", ["asset_bank", "asset_receivable", "liability_payable"])],
            fields=["name", "code", "current_balance"],
            limit=50,
        )
        return {"status": "success", "balances": accounts or []}

    def list_transactions(self, days=30, limit=50):
        """List recent journal entries / transactions."""
        if DRY_RUN:
            logger.info(f"[DRY RUN] Would list transactions (last {days} days)")
            return {"status": "dry_run", "transactions": []}

        from datetime import timedelta
        date_from = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        entries = self._execute(
            "account.move.line", "search_read",
            [("date", ">=", date_from)],
            fields=["date", "name", "account_id", "debit", "credit",
                     "partner_id", "move_id"],
            limit=limit, order="date desc"
        )
        return {"status": "success", "transactions": entries or []}

    # ---- Helper Methods ----

    def _find_or_create_partner(self, name):
        """Find a partner by name, or create a new one."""
        partners = self._execute(
            "res.partner", "search_read",
            [("name", "ilike", name)],
            fields=["id", "name"], limit=1
        )
        if partners:
            return partners[0]["id"]

        # Create new partner
        partner_id = self._execute("res.partner", "create", [{"name": name}])
        return partner_id

    def _log(self, action_type, details):
        """Log accounting events."""
        logs_dir = VAULT / "Logs"
        logs_dir.mkdir(exist_ok=True)
        log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "actor": "odoo_mcp",
            "action_type": action_type,
            "details": json.dumps(details) if isinstance(details, dict) else str(details),
        }
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


# ---- MCP-style Tool Interface ----

def handle_tool(tool_name, params, client):
    """Route MCP tool calls to the appropriate Odoo method."""
    tools = {
        "create_invoice": lambda p: client.create_invoice(
            p["partner"], p["lines"], p.get("type", "out_invoice")),
        "list_invoices": lambda p: client.list_invoices(
            p.get("status", "all"), p.get("limit", 20)),
        "record_payment": lambda p: client.record_payment(
            p["invoice_id"], p["amount"]),
        "get_balance": lambda p: client.get_balance(),
        "list_transactions": lambda p: client.list_transactions(
            p.get("days", 30), p.get("limit", 50)),
    }

    handler = tools.get(tool_name)
    if not handler:
        return {"status": "error", "message": f"Unknown tool: {tool_name}"}
    return handler(params)


# ---- Entry Point ----

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Employee - Odoo Accounting MCP")
    parser.add_argument("--test", action="store_true", help="Test Odoo connection")
    parser.add_argument("--dry-run", action="store_true", help="Run in dry-run mode")
    parser.add_argument("--list-invoices", action="store_true", help="List invoices")
    parser.add_argument("--balance", action="store_true", help="Show balances")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  AI Employee - Odoo Accounting MCP Server")
    print(f"  Odoo URL: {ODOO_URL}")
    print(f"  Database: {ODOO_DB}")
    print(f"  Dry Run:  {DRY_RUN}")
    print(f"{'='*60}\n")

    client = OdooClient()

    if args.test:
        if client.connect():
            print("[OK] Odoo connection successful!")
        else:
            print("[FAIL] Could not connect to Odoo.")
    elif args.list_invoices:
        if client.connect():
            result = client.list_invoices()
            print(json.dumps(result, indent=2, default=str))
    elif args.balance:
        if client.connect():
            result = client.get_balance()
            print(json.dumps(result, indent=2, default=str))
    else:
        print("Use --test to test connection, --list-invoices, or --balance")
