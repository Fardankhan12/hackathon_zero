"""
Gmail OAuth setup - bypasses SSL issues by disabling verification.
Run: python auth_gmail.py
"""
import os
import ssl
import warnings

# Disable SSL verification to bypass proxy/antivirus interference
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
ssl._create_default_https_context = ssl._create_unverified_context
warnings.filterwarnings('ignore')

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Monkey-patch requests to skip SSL verify
old_request = requests.Session.request
def patched_request(self, *args, **kwargs):
    kwargs['verify'] = False
    return old_request(self, *args, **kwargs)
requests.Session.request = patched_request

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def main():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0, open_browser=True)

        with open("token.json", "w") as f:
            f.write(creds.to_json())
        print("[OK] Token saved to token.json!")

    # Quick test
    from googleapiclient.discovery import build
    service = build("gmail", "v1", credentials=creds)
    profile = service.users().getProfile(userId="me").execute()
    print(f"[OK] Authenticated as: {profile['emailAddress']}")

if __name__ == "__main__":
    main()
