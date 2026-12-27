"""🎬 Remix ideas (owner 13 Dec 2026): every day at 7:00 IST the robot reads the PUBLIC numbers of the big OTT pages (config.json `ott_pages`, Meta's official
Business Discovery: caption, likes, comments, link; no scraping, no video downloaded) and picks their Reels of the last 5 days that do best compared with the
page's usual likes. Claude writes a relatable Hinglish line + caption + one-word ask for each, to docs/stats/remix_list.json. The Stats page shows them with
copy buttons. The OWNER taps Instagram's own Remix button on the official Reel (only when the button is there) and adds the line: nothing is downloaded or copied.

    python remix_list.py
"""
import json
import re
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs" / "stats" / "remix_list.json"

SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "n": {"type": "integer", "description": "number of the Reel in the list"},
    "line": {"type": "string", "description": "the text to put on the Remix: 4-12 words, relatable feeling, Hinglish in Roman letters"},
    "caption": {"type": "string", "description": "2 short lines for the caption, ending with a one-word comment ask in CAPITALS"},
    "hashtags": {"type": "array", "items": {"type": "string"}, "description": "at most 5 hashtags with #"},
    "why": {"type": "string", "description": "one plain sentence: why this Reel / feeling works"}},
    "required": ["n", "line", "caption", "hashtags", "why"], "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False}

SYSTEM = ("You help the Instagram page @khabarbawaal (Hinglish viral / Bollywood content for Indian 18-34s). The owner will use Instagram's own Remix button on an OFFICIAL "
          "OTT page's Reel and add one relatable line on top (like 'Group bane reh jate hai, log bichhad jate hai'). From the numbered list of official Reels (caption + likes) "
          "choose up to 5 whose scene / feeling most Indians would send to a friend, and write for each: the line, a short caption and up to 5 hashtags. Rules: Hinglish in "
          "ENGLISH (Roman) letters only, never Devanagari; the line is a FEELING anyone relates to (friends drifting, family, college, first job, nostalgia), 4-12 words, never a "
          "claim about the show or its actors, no spoilers, never quote a dialogue you are not sure of; skip pure advertisements, release-date or trailer posts, politics, religion, "
          "death and anything sad about real people; no hate; the caption ends with a one-word comment ask in CAPITALS ('Kaun yaad aaya? NAAM likho'). Plain and simple.")


def main() -> int:
    import fun
    import meta_stats as ms
    try:
        pages = json.loads((ROOT / "config.json").read_text()).get("ott_pages", [])
    except Exception:
        pages = []
    host = None
    for h in ms.HOSTS:
        st, _ = ms.get(h, ms.IG_ID, {"fields": "username"})
        if st == 200:
            host = h
            break
    if not host or not pages:
        print("no Meta access or no pages: nothing to do")
        return 0
    now = datetime.now(timezone.utc)
    cands = []
    for name in pages:
        d = ms.discover(host, name, 30)
        if not d or not d.get("media"):
            continue
        likes = [m["likes"] for m in d["media"] if m.get("likes")]
        if len(likes) < 5:
            continue
        med = statistics.median(likes)
        for m in d["media"]:
            try:
                age = (now - datetime.fromisoformat(m["time"].replace("+0000", "+00:00"))).total_seconds() / 3600
            except Exception:
                continue
            if m.get("type") == "REELS" and age <= 120 and m.get("likes") and m.get("permalink"):
                cands.append({"page": d["username"], "likes": m["likes"], "ratio": round(m["likes"] / med, 1), "caption": re.sub(r"\s+", " ", m.get("caption") or "")[:200],
                              "link": m["permalink"], "age_h": round(age)})
    cands.sort(key=lambda c: -c["ratio"])
    cands = cands[:12]
    if len(cands) < 3:
        print(f"only {len(cands)} recent official Reels: not enough")
        return 0
    listing = "\n".join(f"{i}. @{c['page']} ({c['likes']} likes, {c['ratio']}x its usual, {c['age_h']} h ago): {c['caption'] or '(no caption)'}" for i, c in enumerate(cands, 1))
    try:
        res = fun.claude_json(SYSTEM, f"Official Reels:\n{listing}", SCHEMA, "sonnet", purpose="remix ideas")["items"]
    except Exception as e:
        print(f"! remix ideas skipped ({type(e).__name__}: {str(e)[:120]})")
        return 0
    items = []
    for r in res[:5]:
        if not 1 <= r["n"] <= len(cands):
            continue
        c = cands[r["n"] - 1]
        tags = [t if t.startswith("#") else "#" + t for t in r["hashtags"]][:5]
        items.append({"page": c["page"], "link": c["link"], "likes": c["likes"], "ratio": c["ratio"], "scene": c["caption"][:120], "line": r["line"][:120],
                      "caption": r["caption"][:300], "hashtags": " ".join(tags), "why": r["why"][:200]})
    OUT.write_text(json.dumps({"created": now.isoformat(timespec="seconds"), "items": items}, ensure_ascii=False, indent=1))
    print(f"saved {len(items)} Remix ideas")
    try:
        import push
        push.send("🎬 Remix ideas are ready", f"{len(items)} official Reels with a line to add (Stats page)")
    except Exception as e:
        print(f"  alert not sent: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
