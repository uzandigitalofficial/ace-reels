"""Run once on the laptop: python setup_youtube.py client_secret.json
Signs in to YouTube in the browser and stores the three secrets in GitHub Actions. Values are never printed."""
import subprocess, sys

REPO = "uzandigitalofficial/ace-reels"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python setup_youtube.py client_secret.json")
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not creds.refresh_token:
        sys.exit("No refresh token returned. Revoke the app at myaccount.google.com/permissions and run again.")
    vals = {"YT_CLIENT_ID": creds.client_id, "YT_CLIENT_SECRET": creds.client_secret,
            "YT_REFRESH_TOKEN": creds.refresh_token}
    for name, val in vals.items():
        r = subprocess.run(["gh", "secret", "set", name, "--repo", REPO], input=val.encode(),
                           capture_output=True)
        if r.returncode != 0:
            sys.exit(f"gh secret set {name} failed (is gh logged in?)")
    print("Saved 3 secrets")


main()