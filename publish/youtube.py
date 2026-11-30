import json, os, re, sys, glob

NEED = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
if not all(os.environ.get(k, "").strip() for k in NEED):
    print("YouTube not configured, skipping")
    sys.exit(0)

STATE = os.path.join("site", "youtube-posted.json")  # lives on gh-pages, pushed back by the workflow
try:
    metas = sorted(glob.glob("out/*.json"))
    if not metas:
        print("no reel rendered, skipping")
        sys.exit(0)
    meta = json.load(open(metas[-1], encoding="utf-8"))
    if meta.get("qa_fail") or meta.get("test"):
        print("YouTube: test or QA-failed reel, skipping")
        sys.exit(0)
    mp4 = os.path.join("out", meta["file"])
    if not os.path.exists(mp4):
        print("YouTube: mp4 missing, skipping")
        sys.exit(0)
    posted = {}
    if os.path.exists(STATE):
        posted = json.load(open(STATE, encoding="utf-8"))
    key = meta.get("made") or meta["file"]
    if key in posted:
        print("YouTube: already uploaded", key)
        sys.exit(0)

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    caption = (meta.get("caption") or "").strip()
    body_text = re.sub(r"(?:\s*#\w+)+\s*$", "", caption).strip()  # drop the trailing hashtag block for the title
    first = re.split(r"(?<=[.!?])\s", body_text or "Stolen Valour", maxsplit=1)[0].replace("\n", " ").strip()
    suffix = " #Shorts"
    room = 100 - len(suffix)
    if len(first) > room:
        first = first[: room - 3].rstrip() + "..."
    title = (first + suffix).replace("<", "").replace(">", "")
    desc = (caption + "\n\nMade by Stolen Valour, Johannesburg. stolenvalour.co.za\nMade with AI tools.\n#Shorts").replace("<", "").replace(">", "")

    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"].strip(),
                        token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"].strip(),
                        client_secret=os.environ["YT_CLIENT_SECRET"].strip(),
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {"snippet": {"title": title, "description": desc, "categoryId": "28"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(mp4, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    posted[key] = resp.get("id")
    os.makedirs("site", exist_ok=True)
    json.dump(posted, open(STATE, "w", encoding="utf-8"), indent=1)
    print("YouTube: uploaded", key, "as video", resp.get("id"))
except SystemExit:
    raise
except Exception as e:  # never fail the workflow
    msg = str(e)
    for k in NEED:
        v = os.environ.get(k, "")
        if v:
            msg = msg.replace(v, "***")
    print("YouTube upload failed, continuing:", msg[:500])
    sys.exit(0)