"""👀 9 AM 'Kuch notice kiya?' spot-the-detail photo Reel (owner 30 Nov 2026).

Owner: 'is it possible to get bollywood celebrity videos from X and write according to the situation for people to watch, like
"kuch notice kiya kya?"'. Videos of other people are not re-uploaded (X / Instagram rules), so this format uses the story's own
credited NEWS PHOTO: hook -> 'dhyan se dekho' -> the same photo with a red box + a zoom on ONE visible detail -> a one-word comment ask.
The AI looks at the photos and may only name something that is really visible (no rumours, no guesses about relationships, health,
age or looks). The 9 AM slot (`reel_news_early`) uses it; any failure -> the normal viral news Reel (the slot's backup).
Switch off: environment NOTICE_REEL=0.
"""
from __future__ import annotations

import os
import re

from PIL import Image, ImageDraw

import reel as R

ON = os.environ.get("NOTICE_REEL", "1") != "0"
KINDS = {"reel_news_early"}
SKIP = re.compile(r"\b(dies?|died|death|dead|funeral|passes away|passed away|last rites|tribute|rip|accident|injur\w*|hospital\w*|ill|illness|surgery|"
                  r"arrest\w*|fir|jail|rape\w*|assault\w*|molest\w*|suicide|murder\w*|abuse\w*|court|case|trailer|teaser|poster|box office|"
                  r"collection|review|ticket|birthday|anniversary|wishes|rumou?rs?)\b", re.I)

SPOT = {"type": "object", "properties": {
    "photo": {"type": "integer", "description": "Photo number (1-based) that holds the detail"},
    "bbox": {"type": "array", "items": {"type": "number"}, "description": "[x0, y0, x1, y1] as 0-1 fractions of that photo's width / height: "
             "a tight box around the detail, at least 0.2 wide"},
    "face_x": {"type": "number", "description": "0-1 horizontal position of the main person's face"},
    "face_y": {"type": "number", "description": "0-1 vertical position of the main person's face"},
    "detail": {"type": "string", "description": "English, one sentence: exactly what is visible in the box (colours, objects, positions)"},
    "reveal": {"type": "string", "description": "Roman Hinglish, max 12 words, what the viewer should look at ('Unke haath mein jo ring hai, wo dekho')"},
    "hook": {"type": "string", "description": "Roman Hinglish, 4-8 words, the star's NAME first (only a name that is in the story text) then a notice "
             "hook ('Salman Khan ki is photo mein kuch notice kiya?')"},
    "confidence": {"type": "integer", "description": "0-10: how sure you are that the detail is clearly visible, neutral and safe to point out; "
                   "below 7 = there is no good detail in these photos"},
    "why": {"type": "string"}},
    "required": ["photo", "bbox", "face_x", "face_y", "detail", "reveal", "hook", "confidence", "why"], "additionalProperties": False}

SPOT_SYSTEM = """You make 'Kuch notice kiya?' (did you notice?) Reels for young Indians. Open every photo with the Read tool and pick the ONE photo and \
ONE detail that a viewer can SEE with their own eyes once you tell them where to look, and that makes them say 'arre haan!': a clearly visible \
accessory or outfit detail, matching or clashing outfits, a gesture, an object in a hand, who stands or sits next to whom, a banner or poster in the \
background, a funny or warm expression. STRICT RULES: describe only what is visible in the pixels (colours, objects, positions). NEVER guess or hint at \
relationships, pregnancy, health, weight, skin, age, religion, caste, money or rumours, and never state anything the story text does not support; no \
body or face shaming; no injuries, medical or legal details; do not name a person unless the story text names them. The photo must be ONE single \
photograph (never a collage, two pictures side by side, a film poster, a screenshot or a picture with text on it). Prefer a sharp photo of a \
well-known face with the detail near the middle. If nothing is clearly visible and neutral, give confidence below 7."""

WRITE = {"type": "object", "properties": {
    **{k: R.BREAK_OPTION["properties"][k] for k in ("caption", "pin_comment", "keywords", "hashtags", "topic", "songs")},
    "question": {"type": "string", "description": "Max 9 words, a ONE-WORD comment ask about the detail, the words to type in CAPITALS "
                 "('Kya dikha? Ek shabd mein likho', 'Dikha? HAAN ya NA likho')"},
    "fact_line": {"type": "string", "description": "Max 14 words, one fact of the story in plain Hinglish, supported by the story text"}},
    "required": ["caption", "pin_comment", "keywords", "hashtags", "topic", "songs", "question", "fact_line"], "additionalProperties": False}

NOTE = """
This is a 'KUCH NOTICE KIYA?' Reel: frame 1 = the story's photo with a hook, frame 2 = 'dhyan se dekho', frame 3 = a red box + zoom on one visible \
detail that the picker already chose (given below as DETAIL), then your one-word comment ask. The caption: first line = searchable keywords (names + \
event), 2 short lines with real facts from the story, then a LAST line that asks 'Tumne pehle notice kiya? Comment mein ek shabd likho 👇'. Never add a \
claim that is not in the story text or in DETAIL."""


def spot_detail(photos: list, title: str, facts: str, tmp: str) -> dict | None:
    """The AI looks at the story's photos and picks ONE visible, neutral detail (None when nothing good)."""
    import fun
    folder = os.path.join(tmp, "notice_check")
    os.makedirs(folder, exist_ok=True)
    for n, x in enumerate(photos[:4], 1):
        small = x[0].convert("RGB")
        small.thumbnail((900, 900))
        small.save(os.path.join(folder, f"photo{n}.jpg"), quality=88)
    try:
        res = fun.claude_json(SPOT_SYSTEM, f"Story: {title}\n\nStory text (facts only here): {facts[:1500]}\n\nPhotos: "
                              + ", ".join(f"photo{n}.jpg" for n in range(1, min(len(photos), 4) + 1)), SPOT,
                              R.CONFIG.get("membership_model", "sonnet"), purpose="notice detail", folder=folder)
    except Exception as e:
        if type(e).__name__ == "ClaudeLimit":
            raise
        print(f"  ! notice detail check failed: {str(e)[:100]}")
        return None
    bb = [min(1.0, max(0.0, float(v))) for v in (res.get("bbox") or [])][:4]
    if len(bb) != 4 or bb[2] - bb[0] < 0.15 or bb[3] - bb[1] < 0.1 or not 1 <= res["photo"] <= min(len(photos), 4):
        print(f"  notice: no usable box ({res.get('why', '')[:80]})")
        return None
    ph = photos[res["photo"] - 1][0]
    crop_px = (bb[2] - bb[0]) * ph.width * 1.5   # the zoom window shows the box plus 25 % context on each side
    if crop_px < 320:
        print(f"  notice: the box is only {crop_px:.0f} px wide in the photo: the zoom would be soft")
        return None
    res["bbox"] = bb
    print(f"  notice detail: photo {res['photo']} box {[round(v, 2) for v in bb]} confidence {res['confidence']}: {res['detail'][:90]}")
    return res if res["confidence"] >= 7 else None


def render_reel(photo: Image.Image, spot: dict, hook: str, question: str, credit: str, tag: str, out_mp4: str) -> list:
    """Frame 1 (3 s): the whole photo + the hook. Frame 2 (2.6 s): 'DHYAN SE DEKHO'. Frame 3 (5+ s): the photo with a red box, a zoom on the box,
    'YEH DEKHA?', the reveal line and the one-word ask. Then Follow. Returns [frame 1, frame 3] to proofread."""
    photo = photo.convert("RGB")
    focus = (float(spot.get("face_x", 0.5)), float(spot.get("face_y", 0.35)))
    reveal = R.printable(spot["reveal"])
    enc = R.Encoder(out_mp4)
    f1 = R.cover_window_frame(photo, focus, hook, tag, credit, R.auto_highlight(hook))
    f2 = R.cover_window_frame(photo, focus, "DHYAN SE DEKHO", tag, credit, set())
    for _ in range(int(3.0 * R.FPS)):
        enc.add(f1)
    for _ in range(int(2.6 * R.FPS)):
        enc.add(f2)
    x0, y0, x1, y1 = spot["bbox"]
    top, max_ph, pw = 230, 560, 1000
    ph = int(photo.height * pw / photo.width)
    if ph > max_ph:
        pw, ph = int(photo.width * max_ph / photo.height), max_ph
    small = photo.resize((pw, ph), Image.LANCZOS)
    px = (R.RW - pw) // 2
    win_w, win_h = 1000, 440
    padx, pady = (x1 - x0) * 0.25, (y1 - y0) * 0.25   # a little context around the detail
    cx0, cy0, cx1, cy1 = max(0.0, x0 - padx), max(0.0, y0 - pady), min(1.0, x1 + padx), min(1.0, y1 + pady)
    crop = photo.crop((int(cx0 * photo.width), int(cy0 * photo.height), int(cx1 * photo.width), int(cy1 * photo.height)))
    mask = Image.new("L", (win_w, win_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, win_w - 1, win_h - 1), radius=26, fill=255)
    q_lines, q_fnt, q_lh = R.fit_lines(R.printable(question), R.RIGHT - R.LEFT, 130, sizes=range(54, 38, -2))
    q_imgs = R.line_images(q_lines, q_fnt, q_lh, "#7CFF9B", "#7CFF9B", set(), stroke=0)
    r_lines, r_fnt, r_lh = R.fit_lines(reveal, R.RIGHT - R.LEFT, 150, sizes=range(58, 40, -2))
    r_imgs = R.line_images(r_lines, r_fnt, r_lh, "#FFFFFF", R.YELLOW, set(), stroke=0)
    yes_pill = R.pill("YEH DEKHA?", R.font("Anton-Regular.ttf", 60), R.RED, "#FFFFFF", pad=(34, 10))
    tag_img = R.pill(R.printable(tag).upper(), R.font("Anton-Regular.ttf", 50), R.RED, "#FFFFFF", pad=(26, 8))
    logo = R.logo_img()
    cred = R.font("Poppins-SemiBold.ttf", 24)
    d3 = max(5.0, R.read_secs(reveal + " " + question, 3.0))
    frame, c3 = None, None
    for i in range(int(d3 * R.FPS)):
        t = i / R.FPS
        frame = Image.new("RGBA", (R.RW, R.RH), "#0E0E12")
        if logo:
            frame.alpha_composite(logo, (60, 110))
        frame.alpha_composite(tag_img, (R.RW - tag_img.width - 60, 120))
        frame.paste(small, (px, top))
        grow = min(1.0, t / 0.5)   # the red box pops in over half a second
        gw, gh = (x1 - x0) * pw * (0.6 + 0.4 * grow), (y1 - y0) * ph * (0.6 + 0.4 * grow)
        bx, by = px + (x0 + x1) / 2 * pw, top + (y0 + y1) / 2 * ph
        d = ImageDraw.Draw(frame)
        d.rounded_rectangle((bx - gw / 2, by - gh / 2, bx + gw / 2, by + gh / 2), radius=14, outline="#FF2A2A", width=9)
        z = 1.0 + 0.07 * min(1.0, t / d3)
        k = max(win_w / crop.width, win_h / crop.height) * z
        big = crop.resize((int(crop.width * k) + 1, int(crop.height * k) + 1), Image.BICUBIC)
        wx, wy = (big.width - win_w) // 2, (big.height - win_h) // 2
        wy0 = top + ph + 30
        frame.paste(big.crop((wx, wy, wx + win_w, wy + win_h)), ((R.RW - win_w) // 2, wy0), mask)
        d.rounded_rectangle(((R.RW - win_w) // 2, wy0, (R.RW + win_w) // 2, wy0 + win_h), radius=26, outline="#FF2A2A", width=7)
        y = wy0 + win_h + 24
        frame.alpha_composite(yes_pill, ((R.RW - yes_pill.width) // 2, y))
        y += yes_pill.height + 20
        for n, img in enumerate(r_imgs):
            frame.alpha_composite(img, (R.LEFT, y + n * r_lh))
        y += len(r_imgs) * r_lh + 14
        for n, img in enumerate(q_imgs):
            frame.alpha_composite(img, (R.LEFT, y + n * q_lh))
        d.text((50, 1700), R.printable(credit)[:60], font=cred, fill="#888888")
        R.handle_tag(frame, 1790)
        if i == int(d3 * R.FPS) - 2:
            c3 = frame.convert("RGB")
        enc.add(frame)
    R.add_follow(enc, frame, 2.0)
    enc.close()
    return [f1.convert("RGB"), c3 or frame.convert("RGB")]


def make(kind: str, state: dict, feed: list, today: str, tmp: str, dry_out: str | None = None) -> None:
    """The 9 AM Reel. dry_out: a folder for a local TEST: the Reel goes there and NOTHING is saved to the feed or state."""
    import carousel
    import fun
    import generate as g
    import proofread
    import status
    used = state.get("reel_news_used", [])
    status.step("Picking a Bollywood story with a clear photo", 2)
    raw = g.fetch_candidates(set(state.get("seen", [])))
    if R.REMAKE.get("link"):   # a pinned / remade story is the story
        stories = [{"id": "", "title": R.REMAKE["title"], "link": R.REMAKE["link"], "source": R.REMAKE.get("source", ""), "summary": "", "category": "remake"}]
    else:
        stories = R.bollywood_first(R.drop_routine([i for i in raw if i["link"] not in used and i["link"] not in R.AVOID
                                                    and i["title"][:45].lower() not in R.AVOID and not R.covered_before(i["title"], 24)]))[:60]
        import emergency
        only = [x for x in stories if x.get("category") == "entertainment" or emergency.STARS.search(x["title"])]
        stories = only or stories
        stories = [s for s in stories if not SKIP.search(s["title"])]   # no deaths, crimes, hospital, trailers, box office, birthdays ...
        stories = R.fresh_only(stories, 20)
        pool = list(stories)
        R.rank_by_sites(stories, 20)
        if len(stories) < 5:   # few trending stories (early morning): the rest of today's Bollywood pool follows them, most covered first
            stories = stories + [x for x in pool if x not in stories]
    if not stories:
        raise RuntimeError("no fresh Bollywood story for a notice Reel")
    chosen = None
    for story in stories[:12]:
        item = {"link": story["link"], "source": story["source"], "title": story["title"]}
        R.LAST_PICK["link"], R.LAST_PICK["title"] = story["link"], story["title"]
        print(f"  notice candidate: {story['title'][:90]}")
        status.step(f"Looking at the photos: {story['title'][:60]}", 3)
        try:
            photos = R.news_photos(item, {"photo_query": story["title"], "wiki_title": ""})
        except Exception as e:
            print(f"  ! photos failed: {str(e)[:80]}")
            continue
        stats = [(x[0].size, round(R.photo_sharpness(x[0])), bool(x[3]), R.text_like(x[0])) for x in photos]
        real = [x for x in photos if not x[3] and not R.text_like(x[0]) and min(x[0].size) >= 520 and R.photo_sharpness(x[0]) >= 32]
        if not real:
            print(f"  no sharp photo (size, sharpness, tweet, text): {stats}: next story")
            continue
        facts = carousel.story_text(item["link"], item["title"], story.get("summary", ""))
        if len(facts.strip()) < 300 or carousel.unrelated_text(facts, item["title"]):
            print("  the article could not be read: next story")
            continue
        spot = spot_detail(real, story["title"], facts, tmp)
        if not spot:
            print("  no clear detail: next story")
            continue
        chosen = (story, item, real, facts, spot)
        break
    if not chosen:
        raise RuntimeError("no story had a sharp photo with a clear detail")
    story, item, real, facts, spot = chosen
    photo = real[spot["photo"] - 1]
    R.TAGS.update({"type": "news", "format": "notice", "photos": 1, "sharp": round(R.photo_sharpness(photo[0])), "cover": "window"})
    R.TAGS["age_h"] = R.story_age(story)
    status.step("Writing the Reel", 4)
    songs = R.trending_songs(state)
    write = fun.claude_json(R.NEWS_SYSTEM.format(page=R.CONFIG["page_name"]) + NOTE,
                            f"{fun.today_context()}\n\nWrite the post for THIS story, using ONLY facts from the story text and the DETAIL.\n\n"
                            f"Headline: {story['title']}\n\nDETAIL (checked by looking at the photo): {spot['detail']}\nThe reveal line is: {spot['reveal']}\n\n"
                            f"Full story:\n{facts[:4500]}" + R.songs_prompt(songs), WRITE,
                            R.CONFIG.get("membership_model", "sonnet"), purpose="notice write")
    hook = spot["hook"] if R.hook_names_ok(spot["hook"], story["title"] + " " + facts[:3000]) else "Is photo mein kuch notice kiya?"
    post = dict(write)
    post["caption"] = R.unescape(post["caption"])
    R.roman_only(post, ["caption", "pin_comment", "question"])
    hk = {"hook": hook, "reveal": spot["reveal"]}
    R.roman_only(hk, ["hook", "reveal"])
    spot = {**spot, "reveal": hk["reveal"]}
    songs_picked = R.checked_songs(post.pop("songs", []), songs)
    out = os.path.join(tmp, "reel.mp4")

    def render(d):
        return render_reel(photo[0], spot, hk["hook"], d["post"]["question"], f"Photo: {photo[1]}", "KUCH NOTICE KIYA?", out)
    status.step("Making the video + proofreading", 5)
    proof_facts = facts + f"\n\nWhat the photo shows (checked by looking at it): {spot['detail']}"
    frames, data, proof = proofread.run(render, {"post": post}, lambda d: g.full_caption(d["post"], item), proof_facts, drop=lambda d, n: None, strict=True)
    post = data["post"]
    caption = g.limit_hashtags(g.full_caption(post, item))
    if dry_out:
        import shutil
        os.makedirs(dry_out, exist_ok=True)
        shutil.copy(out, os.path.join(dry_out, "notice_test.mp4"))
        frames[0].save(os.path.join(dry_out, "notice_cover.jpg"), quality=90)
        frames[1].save(os.path.join(dry_out, "notice_reveal.jpg"), quality=90)
        with open(os.path.join(dry_out, "notice_post.txt"), "w") as f:
            f.write(f"{story['title']}\nHOOK: {hk['hook']}\nREVEAL: {spot['reveal']}\nDETAIL: {spot['detail']}\nQUESTION: {post['question']}\n\n"
                    f"{caption}\n\nPIN: {post.get('pin_comment', '')}\nPROOF: {proof}\n")
        print(f"  TEST Reel saved in {dry_out}: nothing was added to the feed")
        return
    state["reel_news_used"] = (used + [story["link"]])[-80:]
    state["reel_news_recent"] = (R.recent_news(state, today)[0] + [{"title": story["title"], "date": today}])[-40:]
    if story["id"]:
        state["seen"] = state.get("seen", []) + [story["id"]]
    R.save_reel(feed, state, frames[0], out, f"{kind}-{today}", {
        "headline": story["title"], "tag": "🎬 REEL · 👀 KUCH NOTICE KIYA?", "caption": caption, "source": story["source"], "source_url": story["link"],
        "pin_comment": post.get("pin_comment", ""), "songs": songs_picked, "proof": proof})
