#!/usr/bin/env python3
"""Stoep Reels: turn a client brief into reel specs (the ace-reels engine format) and render them. Never posts anywhere.

  python production/make_client_reels.py --brief production/clients/<slug>/brief.json            # specs only (review them first)
  python production/make_client_reels.py --brief ... --render                                    # specs (if missing) then render all
  python production/make_client_reels.py --brief ... --render --only sample-01,sample-02          # render some
  python production/make_client_reels.py --brief ... --ai-copy                                   # hook copy from the free models (cheap), rule-based fallback

Outputs: production/clients/<slug>/spec/{brand.json,content.json,SCRIPTS.md} and production/clients/<slug>/out/*.mp4 (+ cover, meta json, DELIVERY-NOTES.txt).
Zero Claude tokens: copy is rule-based, or comes from the free pool (ace-tools/cheap) when --ai-copy is used and the gateway is up.
"""
import argparse, json, os, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent  # the ace-reels repo (the engine) root

OFFERS = {  # reels per month, or 1 for the one-off promo
    "starter": {"label": "Starter", "reels": 4, "min_topics": 4},
    "growth": {"label": "Growth", "reels": 10, "min_topics": 10},
    "promo": {"label": "30-second promo", "reels": 1, "min_topics": 1},
}
DASH = re.compile("[\u2013\u2014]")
MUSIC_DEFAULT = "assets/music/lightless-dawn.mp3"
MUSIC_CREDIT = ('Music: "Lightless Dawn" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0. '
                "http://creativecommons.org/licenses/by/4.0/")
AI_LINE = "Voice and visuals made with AI tools."


def clean(t):
    """Plain words only: no em or en dashes, single spaces."""
    t = str(t)
    for bad, good in (("\u2010", "-"), ("\u2011", "-"), ("\u2012", "-"), ("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u00a0", " ")):
        t = t.replace(bad, good)
    t = DASH.sub(",", t).replace(" - ", ", ")
    return re.sub(r"\s+", " ", t).strip()


def die(msg):
    print("brief error:", msg, file=sys.stderr)
    sys.exit(2)


def load_brief(path):
    b = json.load(open(path, encoding="utf-8"))
    for k in ("business", "slug", "offer", "industry"):
        if not b.get(k):
            die(f"missing '{k}'")
    if b["offer"] not in OFFERS:
        die(f"offer must be one of {list(OFFERS)}")
    o = OFFERS[b["offer"]]
    topics = b.get("topics") or []
    if not (o["min_topics"] <= len(topics) <= 10):
        die(f"offer '{b['offer']}' needs {o['min_topics']} to 10 topics, got {len(topics)}")
    if b["offer"] != "promo" and len(topics) < 4:
        die("need at least 4 topics")
    for t in topics:
        if not t.get("title") or len(t.get("points", [])) < 3:
            die(f"topic needs a title and 3 short points: {t.get('title')}")
        for p in t["points"]:
            if re.search(r",|\band\b", p):
                die(f"point must not contain a comma or the word 'and' (it becomes a tick-list row): {p!r}")
    rights = b.get("rights") or {}
    if not (rights.get("client_owns_or_licenses_photos") and rights.get("client_confirms_facts")):
        die("rights.client_owns_or_licenses_photos and rights.client_confirms_facts must both be true (the client supplies facts and licensed photos)")
    return b


def lc(p):
    return p[0].lower() + p[1:] if p and not p[:2].isupper() else p


def say_join(items):
    items = [clean(x) for x in items]
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]


def short(t, n=30):
    t = clean(t).rstrip(".!?")
    if len(t) <= n:
        return t
    out = []
    for w in t.split():
        if len(" ".join(out + [w])) > n:
            break
        out.append(w)
    return " ".join(out)


def accent(t):
    """Mark the last word as the accent word (*word*) so the headline gets the italic accent."""
    w = t.split()
    if len(w) >= 2:
        w[-1] = "*" + w[-1] + "*"
    return " ".join(w)


HOOKS = ["Looking for {t}? Here is the short version.", "{T}. Here is why people choose {b}.",
         "Why do customers keep coming back to {b} for {t}?", "{T}: three things worth knowing."]


def cta_for(b):
    c = b.get("contact") or {}
    if c.get("whatsapp"):
        return ({"say": f"Message {b['business']} on WhatsApp on {c['whatsapp']} to get started.", "show": short(b.get("cta_show", "Message us today"))},
                {"channel": "whatsapp", "phone": c["whatsapp"], "text": b.get("cta_word", "Hi, I saw your reel")})
    word = b.get("cta_word", "MENU")
    return ({"say": f"Send us a message with the word {word} on Instagram to get started.", "show": short(b.get("cta_show", "Message us today"))},
            {"channel": "dm", "handle": c.get("instagram", ""), "text": word})


def rule_reel(b, t, k, rid):
    biz, title = re.sub(r"^SAMPLE:?\s*", "", b["business"]), clean(t["title"])
    tl = title[0].lower() + title[1:]
    hook_say = clean(t.get("hook") or HOOKS[k % len(HOOKS)].format(t=tl, T=title, b=biz))
    pts = [clean(p) for p in t["points"][:3]]
    close = clean(t.get("closing") or b.get("tagline") or "Come and see for yourself")
    l1 = clean(t.get("intro") or f"{biz} brings you {tl}.")
    cta, _ = cta_for(b)
    ph = b.get("photos") or []
    photo = t.get("photo") or (ph[k % len(ph)] if ph else None)
    return {"id": rid, "pillar": "niche", "visual": "type",
            "hook": {"say": hook_say, "show": accent(short(title, 28)), "scene": "kinetic"},
            "lines": [
                {"say": l1, "show": accent(short(title, 28)), "scene": "photo" if photo else "kinetic", **({"photo": photo} if photo else {})},
                {"say": "That means " + say_join([lc(p) for p in pts]) + ".", "show": ", ".join(short(p, 26) for p in pts[:-1]) + " and " + short(pts[-1], 26), "scene": "checklist", "head": "What *you get*"},
                {"say": close.rstrip(".") + ".", "show": accent(short(close, 28)), "scene": "kinetic"}],
            "cta": {**cta, "scene": "cta"},
            "caption": f"{title}. {l1} {', '.join(pts)}. {AI_LINE}" + (" (SAMPLE reel for a fictional business.)" if b.get("sample") else ""), "hashtags": [h if h.startswith("#") else "#" + h for h in b.get("hashtags", [])],
            "copy_source": "rules"}


def promo_reel(b, t, rid):
    r = rule_reel(b, t, 0, rid)
    facts = [clean(f) for f in (b.get("facts") or [])][:4]
    loc = (b.get("contact") or {}).get("area") or b.get("city", "")
    if len(facts) >= 3:
        r["lines"].insert(2, {"say": "Why us? " + say_join(facts[:3]) + ".", "show": ", ".join(short(f, 24) for f in facts[:2]) + " and " + short(facts[2], 24), "scene": "checklist", "head": "Why *choose us*"})
    if loc:
        r["lines"].insert(len(r["lines"]) - 1, {"say": f"Find us in {loc}.", "show": accent(short(f"Find us in {loc}", 28)), "scene": "kinetic"})
    return r


def cheap_key():
    if os.environ.get("FREELLMAPI_KEY"):
        return os.environ["FREELLMAPI_KEY"]
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, "FREELLMAPI_KEY")[0]
    except Exception:
        return None


def ai_hook(b, t):
    """Ask the free pool (ace-tools/cheap) for a hook question and one friendly line. Returns (hook, line) or None. Never raises, never prints the key."""
    cmd = pathlib.Path(os.environ.get("CHEAP_CMD", r"C:\Users\muwai\ace-tools\cheap\cheap.cmd"))
    key = cheap_key()
    if not cmd.exists() or not key:
        return None
    prompt = (f"Business type: {b['industry']}. Business name: {b['business']}. Topic: {t['title']}. Facts: {'; '.join(t['points'])}. "
              "Write one hook question of at most 12 words about this topic, then one friendly sentence of at most 14 words that uses only these facts. "
              "Write exactly two sentences. Do not invent prices, awards or numbers.")
    try:
        r = subprocess.run([str(cmd), "caption"], input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=120,
                           env={**os.environ, "FREELLMAPI_KEY": key})
        if r.returncode != 0:
            return None
        txt = clean(r.stdout)
        m = re.match(r"^(.{8,110}?[?.!])\s+(.{8,140}[.!?])$", txt)
        if not m or re.search(r"\d", txt):
            return None
        return m.group(1), m.group(2)
    except Exception:
        return None


def build(b, ai=False):
    o = OFFERS[b["offer"]]
    topics = b["topics"]
    reels = []
    n = o["reels"]
    if len(topics) < n:
        print(f"warning: {len(topics)} topics for {n} reels, using {len(topics)}")
    for k, t in enumerate(topics[:n]):
        rid = f"{b['slug']}-{k + 1:02d}" if b["offer"] != "promo" else f"{b['slug']}-promo"
        r = promo_reel(b, t, rid) if b["offer"] == "promo" else rule_reel(b, t, k, rid)
        if ai:
            got = next((g for g in (ai_hook(b, t) for _ in range(3)) if g), None)
            if got:
                r["hook"]["say"], r["lines"][0]["say"] = got
                r["copy_source"] = "free pool (ace-tools/cheap), review before delivery"
        for g in [r["hook"]] + r["lines"] + [r["cta"]]:  # last guard: no dashes anywhere
            g["say"], g["show"] = clean(g["say"]), clean(g["show"])
        reels.append(r)
    return reels


def brand_file(b):
    c = b.get("colors") or {}
    ink, acc = c.get("primary", "#14213D"), c.get("accent", c.get("primary", "#14213D"))
    _, cta = cta_for(b)
    music = b.get("music") or MUSIC_DEFAULT
    mono = b.get("mono") or "".join(w[0] for w in re.sub(r"^SAMPLE:?\s*", "", b["business"]).split()[:2]).upper() or "R"
    d = {"name": b["business"], "url": b.get("website", ""), "contact": cta.get("phone", cta.get("handle", "")), "contact_short": cta.get("phone", cta.get("handle", "")),
         "accent": acc, "phone": cta.get("phone", ""), "handle": cta.get("handle", ""), "mono": mono,
         "kicker": b.get("kicker", "SAMPLE REEL" if b.get("sample") else "WATCH THIS"), "cta_text": cta["text"],
         "sticker": b.get("sticker", "SAMPLE" if b.get("sample") else "Message us"),
         "colors": {"paper": c.get("paper", "#F2EBDD"), "ink": ink, "acc": acc, "soft": c.get("soft", ink), "card": "#FFFFFF", "cream": c.get("cream", "#FBF7EE"), "acc2": c.get("soft", ink)},
         "tts": {"engine": "kokoro", "voice": b.get("voice", "af_heart"), "lang": b.get("voice_lang", "a"), "speed": 1.0},
         "music": [music], "music_credit": MUSIC_CREDIT if music == MUSIC_DEFAULT else b.get("music_credit", "")}
    if b.get("logo"):
        d["logo"] = b["logo"]
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--ai-copy", action="store_true")
    ap.add_argument("--regen", action="store_true", help="rebuild specs even if they already exist")
    ap.add_argument("--preview", action="store_true", help="render without a voice model (layout check)")
    a = ap.parse_args()
    bp = pathlib.Path(a.brief).resolve()
    b = load_brief(bp)
    cdir = bp.parent
    rel = lambda p: (cdir / p).resolve().relative_to(ROOT).as_posix()  # asset paths in specs are relative to the repo root
    b["photos"] = [rel(p) for p in b.get("photos", [])]
    for t in b["topics"]:
        if t.get("photo"):
            t["photo"] = rel(t["photo"])
    if b.get("logo"):
        b["logo"] = rel(b["logo"])
    if b.get("music") and not str(b["music"]).startswith("assets/"):
        b["music"] = rel(b["music"])
    spec = cdir / "spec"; out = cdir / "out"; spec.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
    bf, cf = spec / "brand.json", spec / "content.json"
    if a.regen or not cf.exists():
        reels = build(b, ai=a.ai_copy)
        bf.write_text(json.dumps(brand_file(b), ensure_ascii=False, indent=1), encoding="utf-8")
        cf.write_text(json.dumps(reels, ensure_ascii=False, indent=1), encoding="utf-8")
        md = [f"# Scripts for {b['business']} ({b['offer']}), review before rendering", ""]
        for r in reels:
            md += [f"## {r['id']} (copy: {r['copy_source']})", f"- Hook: {r['hook']['say']}"] + [f"- {l['say']}" for l in r["lines"]] + [f"- CTA: {r['cta']['say']}", f"- Caption: {r['caption']}", ""]
        (spec / "SCRIPTS.md").write_text("\n".join(md), encoding="utf-8")
        print(f"specs written: {cf} ({len(reels)} reels)")
    else:
        print(f"specs exist, using: {cf} (use --regen to rebuild)")
    if not a.render:
        return
    reels = json.load(open(cf, encoding="utf-8"))
    want = [x for x in a.only.split(",") if x] or [r["id"] for r in reels]
    for rid in want:
        cmd = [sys.executable, "render/render5.py", "--brand", b["slug"], "--brand-file", str(bf), "--content-file", str(cf), "--id", rid, "--out", str(out.relative_to(ROOT))]
        if a.preview:
            cmd.append("--preview")
        print(">>", " ".join(cmd))
        subprocess.run(cmd, cwd=ROOT, check=True, env={**os.environ, "REEL_TEST": "true"})
    notes = [f"Delivery notes for {b['business']}", "",
             "Files: the .mp4 files in this folder are 1080x1920 vertical, ready for the client to upload.",
             "Nothing is posted by us. The client uploads under their own account.", "",
             "AI label: the voice and the visuals are made with AI tools. Instagram, Facebook, TikTok and YouTube ask creators to label realistic AI-made or AI-altered content. "
             "These reels use a synthetic voice, so switch on the platform's AI label when uploading.", "",
             "Music: " + (MUSIC_CREDIT if (b.get("music") or MUSIC_DEFAULT) == MUSIC_DEFAULT else "client supplied licensed track"), "Keep the music credit in the caption."]
    (out / "DELIVERY-NOTES.txt").write_text("\n".join(notes), encoding="utf-8")


if __name__ == "__main__":
    main()
