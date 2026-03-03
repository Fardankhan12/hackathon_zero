"""Helper script to use Playwright MCP for LinkedIn login."""
import json
import time
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

MCP_URL = "http://localhost:8808/mcp"
session_id = None
req_id = 0


def mcp_request(method, params=None, timeout=120):
    global session_id, req_id
    req_id += 1
    payload = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params:
        payload["params"] = params

    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id

    req = Request(MCP_URL, data=data, headers=headers, method="POST")
    resp = urlopen(req, timeout=timeout)

    # Capture session ID
    sid = resp.headers.get("Mcp-Session-Id")
    if sid:
        session_id = sid

    body = resp.read().decode("utf-8").strip()
    if not body:
        return {"result": "ok"}

    # Parse SSE format  
    for line in body.split("\n"):
        line = line.strip()
        if line.startswith("data:"):
            json_str = line[5:].strip()
            if json_str:
                return json.loads(json_str)
    
    # Try as plain JSON
    try:
        return json.loads(body)
    except:
        return {"result": body[:200]}


def mcp_notify(method, params=None):
    global session_id
    payload = {"jsonrpc": "2.0", "method": method}
    if params:
        payload["params"] = params
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    req = Request(MCP_URL, data=data, headers=headers, method="POST")
    try:
        urlopen(req, timeout=5)
    except:
        pass


def call_tool(name, arguments=None, timeout=120):
    params = {"name": name}
    if arguments:
        params["arguments"] = arguments
    return mcp_request("tools/call", params, timeout=timeout)


# 1. Initialize
print("[1/5] Initializing MCP session...")
result = mcp_request("initialize", {
    "protocolVersion": "2024-11-05",
    "capabilities": {},
    "clientInfo": {"name": "linkedin-login", "version": "1.0.0"},
})
server_info = result.get("result", {}).get("serverInfo", {})
print(f"  Server: {server_info.get('name', 'unknown')} v{server_info.get('version', '?')}")

# 2. Send initialized notification
mcp_notify("notifications/initialized")
print("  Session initialized.")

# 3. Navigate to LinkedIn
print("[2/5] Navigating to LinkedIn login...")
try:
    nav_result = call_tool("browser_navigate", {"url": "https://www.linkedin.com/login"})
    print(f"  LinkedIn login page loaded.")
except Exception as e:
    print(f"  Navigation sent (response: {e})")

# 4. Wait for user login
print()
print("=" * 60)
print("  BROWSER IS OPEN - LinkedIn login page should be showing.")
print("  Please log in with your credentials now!")
print()
print("  After you see your LinkedIn feed, press ENTER here.")
print("=" * 60)
sys.stdout.flush()

input()

# 5. Take snapshot to verify
print("[3/5] Checking login status...")
try:
    snap = call_tool("browser_snapshot", {})
    content = json.dumps(snap)
    if "feed" in content.lower() or "home" in content.lower() or "my network" in content.lower():
        print("  [OK] LinkedIn login SUCCESSFUL!")
    else:
        print("  [INFO] Page state captured. Checking URL...")
except Exception as e:
    print(f"  Snapshot error: {e}")

# 6. Save session info
print("[4/5] Saving session state...")
try:
    eval_result = call_tool("browser_evaluate", {"expression": "document.cookie"})
    cookies = json.dumps(eval_result)
    with open(".linkedin_cookies.json", "w") as f:
        f.write(cookies)
    print("  Cookies saved to .linkedin_cookies.json")
except Exception as e:
    print(f"  Could not save cookies: {e}")

print("[5/5] Done! You can close the browser.")
print()
print("To run the LinkedIn watcher now:")
print("  python watchers/linkedin_watcher.py --once")
