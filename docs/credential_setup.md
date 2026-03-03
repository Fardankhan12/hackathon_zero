# API & Credential Setup Guide

Complete setup instructions for Gmail, WhatsApp, and LinkedIn integrations.

---

## 1. Gmail API (OAuth2)

### Step 1: Create Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click **"Select a Project"** → **"New Project"**
3. Name: `AI-Employee` → Click **Create**

### Step 2: Enable Gmail API
1. Go to **APIs & Services** → **Library**
2. Search for **"Gmail API"**
3. Click **Gmail API** → Click **Enable**

### Step 3: Configure OAuth Consent Screen
1. Go to **APIs & Services** → **OAuth consent screen**
2. Select **External** → Click **Create**
3. Fill in:
   - App name: `AI Employee`
   - User support email: *your email*
   - Developer contact: *your email*
4. Click **Save and Continue**
5. **Scopes** → Click **Add or Remove Scopes** → Add:
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `https://www.googleapis.com/auth/gmail.send`
   - `https://www.googleapis.com/auth/gmail.compose`
6. Click **Save and Continue**
7. **Test users** → Add your Gmail address → **Save and Continue**

### Step 4: Create OAuth2 Credentials
1. Go to **APIs & Services** → **Credentials**
2. Click **+ Create Credentials** → **OAuth client ID**
3. Application type: **Desktop app**
4. Name: `AI Employee Desktop`
5. Click **Create**
6. Click **Download JSON** → Save as `credentials.json` in your project root

### Step 5: Authenticate
```bash
python watchers/gmail_watcher.py --auth
```
This opens a browser → sign in with your Google account → authorize → `token.json` is saved.

### Files Created
```
hackathon_zero/
├── credentials.json    ← Downloaded from Google Cloud
└── token.json          ← Auto-created after first auth
```

> **Important:** Add both to `.gitignore` (already done). Never commit these files.

---

## 2. WhatsApp (Playwright Session)

WhatsApp uses browser automation — no API key needed. You just log in once.

### Step 1: Install Playwright
```bash
pip install playwright
playwright install chromium
```

### Step 2: Log In (One-Time)
```bash
python watchers/whatsapp_watcher.py --login
```
1. A browser window opens to WhatsApp Web
2. **Scan the QR code** with your phone:
   - Open WhatsApp on your phone
   - Go to **Settings** → **Linked Devices** → **Link a Device**
   - Scan the QR code on screen
3. Wait for chats to load
4. Browser closes automatically — session saved to `.whatsapp_session/`

### Session Persistence
- The session stays active as long as your phone is connected to the internet
- If session expires, run `--login` again
- Session folder: `.whatsapp_session/` (already in `.gitignore`)

> **Note:** WhatsApp Web automation is against WhatsApp's ToS. Use at your own risk for hackathon purposes.

---

## 3. LinkedIn (Playwright Session)

LinkedIn also uses browser automation — no API key needed.

### Step 1: Install Playwright (if not done)
```bash
pip install playwright
playwright install chromium
```

### Step 2: Log In (One-Time)
```bash
python watchers/linkedin_watcher.py --login
```
1. Browser opens to LinkedIn login page
2. Enter your **email and password**
3. Complete **2FA** if enabled (phone/authenticator)
4. Wait for the feed to load
5. Browser closes — session saved to `.linkedin_session/`

### Session Persistence
- LinkedIn sessions typically last 1-2 weeks
- If you get logged out, run `--login` again
- Session folder: `.linkedin_session/` (already in `.gitignore`)

> **Note:** LinkedIn automation is against LinkedIn's ToS. Use responsibly.

---

## Quick Reference

| Service | Auth Type | Setup Command | Credentials |
|---------|-----------|---------------|-------------|
| Gmail | OAuth2 | `python watchers/gmail_watcher.py --auth` | `credentials.json` + `token.json` |
| WhatsApp | Browser session | `python watchers/whatsapp_watcher.py --login` | `.whatsapp_session/` |
| LinkedIn | Browser session | `python watchers/linkedin_watcher.py --login` | `.linkedin_session/` |

## .env Configuration

After setup, your `.env` should look like:
```env
# Vault
VAULT_PATH=./AI_Employee_Vault

# Safety
DRY_RUN=true

# Intervals (seconds)
WATCHER_INTERVAL=60
ORCHESTRATOR_INTERVAL=30
```

No API keys needed in `.env` — Gmail uses OAuth files, WhatsApp/LinkedIn use browser sessions.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Gmail: "Access blocked" | Add yourself as test user in OAuth consent screen |
| Gmail: Token expired | Delete `token.json`, run `--auth` again |
| WhatsApp: QR not showing | Run with `--login` flag, ensure Chromium is installed |
| WhatsApp: Session expired | Run `--login` again, re-scan QR |
| LinkedIn: Login fails | Check credentials, complete 2FA manually |
| LinkedIn: Session expired | Run `--login` again |
| Playwright: Browser not found | Run `playwright install chromium` |
