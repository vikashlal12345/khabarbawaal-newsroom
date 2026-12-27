"""Unique viral-style cards (owner 24 Nov 2026): debate split, 'which one are you' grid, star face-off.
All words are drawn by code (never inside AI pictures). Run: python viral_cards.py  -> viral_samples/*.jpg"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(ROOT, "assets", "fonts")
OUT = os.path.join(ROOT, "viral_samples")
W, H = 1080, 1350
RED, ORANGE, INK, PAPER = (214, 28, 42), (247, 158, 27), (14, 14, 18), (244, 240, 232)


def f(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def fit_font(draw, text, name, max_w, start, min_size=30):
    s = start
    while s > min_size and draw.textlength(text, font=f(name, s)) > max_w:
        s -= 4
    return f(name, s)


def shadow_text(im, xy, text, font, fill, anchor="mm", stroke=0, stroke_fill=(0, 0, 0)):
    d = ImageDraw.Draw(im)
    x, y = xy
    d.text((x + 5, y + 6), text, font=font, fill=(0, 0, 0), anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def banner(im, label="KHABARBAWAAL", tag="DESI DEBATE"):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 120), fill=RED)
    for i in range(5):
        d.polygon([(40 + i * 34, 30), (66 + i * 34, 60), (40 + i * 34, 90), (28 + i * 34, 90), (54 + i * 34, 60), (28 + i * 34, 30)],
                  fill=(255, 255, 255) if i % 2 == 0 else (255, 120, 120))
    d.text((W // 2 + 20, 62), label, font=f("Anton-Regular.ttf", 92), fill="white", anchor="mm")
    d.rounded_rectangle((W - 250, 18, W - 24, 62), 8, fill=(255, 255, 255))
    d.text((W - 137, 40), tag, font=f("Poppins-Bold.ttf", 24), fill=RED, anchor="mm")


def footer(im, line, credit=""):
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - 64, W, H), fill=INK)
    cf = f("Poppins-SemiBold.ttf", 24)
    credit = credit or "@khabarbawaal"
    cw = d.textlength(credit, font=cf)
    lf = fit_font(d, line, "Poppins-SemiBold.ttf", W - 100 - cw, 26, 16)
    d.text((34, H - 32), line, font=lf, fill="white", anchor="lm")
    d.text((W - 34, H - 32), credit, font=cf, fill=(247, 158, 27), anchor="rm")


def halftone(img, color_a, color_b):
    """Two-colour poster look for a photo/picture."""
    g = ImageOps.autocontrast(ImageOps.grayscale(img), cutoff=2)
    return ImageOps.colorize(g, black=color_a, white=color_b)


def torn_mask(w, h, seed=3):
    """White on the right of a jagged diagonal line."""
    rnd = random.Random(seed)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    pts, y = [], 0
    while y <= h:
        base = w * 0.62 - (y / h) * w * 0.16
        pts.append((base + rnd.randint(-22, 22), y))
        y += 34
    d.polygon(pts + [(w, h), (w, 0)], fill=255)
    return m


def vote_chip(im, x, y, w, text, fill, ink="white", size=74, angle=-3):
    chip = Image.new("RGBA", (w + 60, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(chip)
    d.polygon([(8, 20), (w + 40, 6), (w + 50, 130), (0, 144)], fill=(0, 0, 0, 255))
    d.polygon([(0, 12), (w + 36, 0), (w + 44, 122), (-6, 136)], fill=fill)
    font = fit_font(d, text, "Anton-Regular.ttf", w - 20, size)
    d.text(((w + 40) // 2, 70), text, font=font, fill=ink, anchor="mm")
    chip = chip.rotate(angle, expand=True, resample=Image.BICUBIC)
    im.paste(chip, (x, y), chip)


def drawn_side(size, dark, light, seed):
    """Poster background without a picture: radiating sunburst + dots."""
    import math
    w, h = size
    im = Image.new("RGB", size, dark)
    d = ImageDraw.Draw(im)
    cx, cy = (w * 0.25, h * 0.33) if seed == 1 else (w * 0.75, h * 0.33)
    for k in range(0, 360, 20):
        a0, a1 = math.radians(k), math.radians(k + 10)
        d.polygon([(cx, cy), (cx + 2000 * math.cos(a0), cy + 2000 * math.sin(a0)),
                   (cx + 2000 * math.cos(a1), cy + 2000 * math.sin(a1))], fill=light)
    for y in range(20, h, 36):
        for x in range(20 + (y // 36 % 2) * 18, w, 36):
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=dark)
    return im


# ---------- Card 1: two-sided debate ----------
def debate_card(left_img, right_img, headline_a, headline_b, left_vote, right_vote, kicker, path):
    im = Image.new("RGB", (W, H), PAPER)
    top, bot = 120, H - 64
    bh = bot - top
    if left_img is None:
        left, right = drawn_side((W, bh), (120, 10, 24), (214, 28, 42), 1), drawn_side((W, bh), (170, 90, 0), (247, 158, 27), 2)
    else:
        left = halftone(ImageOps.fit(left_img.convert("RGB"), (W, bh), centering=(0.5, 0.4)), (40, 0, 10), (255, 120, 120))
        right = halftone(ImageOps.fit(right_img.convert("RGB"), (W, bh), centering=(0.5, 0.4)), (50, 20, 0), (255, 215, 130))
    mask = torn_mask(W, bh)
    base = left.copy()
    base.paste(right, (0, 0), mask)
    im.paste(base, (0, top))
    d = ImageDraw.Draw(im)
    # dark band for the headline
    shade = Image.new("RGBA", (W, 560), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(560):
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, int(215 * (y / 560) ** 1.3)))
    im.paste(shade, (0, bot - 560), shade)
    banner(im)
    # kicker + headline
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((W // 2 - 270, 150, W // 2 + 270, 206), 10, fill=INK)
    d.text((W // 2, 178), kicker, font=f("Poppins-Bold.ttf", 28), fill=ORANGE, anchor="mm")
    hf = fit_font(d, headline_a, "Anton-Regular.ttf", W - 120, 118)
    shadow_text(im, (W // 2, 820), headline_a, hf, "white")
    hf2 = fit_font(d, headline_b, "Anton-Regular.ttf", W - 120, 118)
    shadow_text(im, (W // 2, 950), headline_b, hf2, ORANGE)
    vote_chip(im, 36, 1040, 440, left_vote, RED, size=84)
    vote_chip(im, W - 36 - 500, 1040, 440, right_vote, ORANGE, ink=INK, size=84, angle=3)
    d = ImageDraw.Draw(im)
    d.text((W // 2, 1250), "Ek shabd mein jawab do 👇".replace(" 👇", ""), font=f("Poppins-Bold.ttf", 34), fill="white", anchor="mm")
    footer(im, "Comment mein sirf apna side likho", "@khabarbawaal")
    im.save(path, quality=93)


# ---------- Card 2: which one are you ----------
def grid_card(title, sub, items, path):
    """items: 4 tuples (number, label, line). Colours rotate."""
    im = Image.new("RGB", (W, H), INK)
    banner(im, tag="TAG KARO")
    d = ImageDraw.Draw(im)
    tf = fit_font(d, title, "Anton-Regular.ttf", W - 100, 104)
    d.text((W // 2, 205), title, font=tf, fill="white", anchor="mm")
    d.text((W // 2, 280), sub, font=f("Poppins-SemiBold.ttf", 30), fill=ORANGE, anchor="mm")
    cols = [(214, 28, 42), (247, 158, 27), (38, 140, 90), (60, 90, 200)]
    inks = ["white", INK, "white", "white"]
    cw, ch, gap = 500, 455, 20
    x0, y0 = 30, 330
    for i, (num, label, line) in enumerate(items):
        x = x0 + (i % 2) * (cw + gap)
        y = y0 + (i // 2) * (ch + gap)
        d.rounded_rectangle((x, y, x + cw, y + ch), 34, fill=cols[i])
        d.ellipse((x + 24, y + 24, x + 124, y + 124), fill=INK)
        d.text((x + 74, y + 76), str(num), font=f("Anton-Regular.ttf", 74), fill="white", anchor="mm")
        lf = fit_font(d, label, "Anton-Regular.ttf", cw - 60, 92)
        # label may be two words: split on a space if too wide
        words = label.split()
        if len(words) > 1 and d.textlength(label, font=lf) > cw - 60:
            half = len(words) // 2
            rows = [" ".join(words[:half]), " ".join(words[half:])]
        else:
            rows = [label]
        yy = y + 225 - (len(rows) - 1) * 45
        for r in rows:
            rf = fit_font(d, r, "Anton-Regular.ttf", cw - 60, 92)
            d.text((x + cw // 2, yy), r, font=rf, fill=inks[i], anchor="mm")
            yy += 90
        # line, wrapped
        pf = f("Poppins-SemiBold.ttf", 30)
        words, rows2, cur = line.split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if d.textlength(t, font=pf) > cw - 70:
                rows2.append(cur)
                cur = wd
            else:
                cur = t
        rows2.append(cur)
        py = y + ch - 40 - (len(rows2) - 1) * 40
        for r in rows2:
            d.text((x + cw // 2, py), r, font=pf, fill=inks[i], anchor="mm")
            py += 40
    footer(im, "Apna number comment karo + us dost ko bhejo jo bilkul wahi hai", "@khabarbawaal")
    im.save(path, quality=93)


# ---------- Card 3: star face-off ----------
def faceoff_card(photos, names, question, credits, path):
    """photos: 3 PIL images, names: 3 strings."""
    im = Image.new("RGB", (W, H), INK)
    top, bot = 120, 1040
    tw = W // 3
    for i, (ph, nm) in enumerate(zip(photos, names)):
        tile = ImageOps.fit(ph.convert("RGB"), (tw + 2, bot - top), centering=(0.5, 0.25))
        im.paste(tile, (i * tw, top))
    d = ImageDraw.Draw(im)
    for i in range(1, 3):
        d.rectangle((i * tw - 4, top, i * tw + 4, bot), fill=INK)
    shade = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(330):
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, int(235 * (y / 330) ** 1.4)))
    im.paste(shade, (0, bot - 330), shade)
    for i, nm in enumerate(names):
        d = ImageDraw.Draw(im)
        nf = fit_font(d, nm, "Anton-Regular.ttf", tw - 30, 74)
        shadow_text(im, (i * tw + tw // 2, bot - 70), nm, nf, "white")
        d.ellipse((i * tw + tw // 2 - 34, bot - 190, i * tw + tw // 2 + 34, bot - 122), fill=RED)
        d.text((i * tw + tw // 2, bot - 156), str(i + 1), font=f("Anton-Regular.ttf", 52), fill="white", anchor="mm")
    banner(im, tag="FAN WAR")
    d = ImageDraw.Draw(im)
    d.rectangle((0, bot, W, H - 64), fill=RED)
    qf = fit_font(d, question, "Anton-Regular.ttf", W - 90, 82)
    d.text((W // 2, bot + 82), question, font=qf, fill="white", anchor="mm")
    d.text((W // 2, bot + 170), "Comment mein sirf NUMBER likho: 1, 2 ya 3", font=f("Poppins-Bold.ttf", 34), fill=(255, 235, 150), anchor="mm")
    footer(im, "Photos: " + credits, "@khabarbawaal")
    im.save(path, quality=93)


def main():
    os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, ROOT)
    import reel
    which = sys.argv[1:] or ["1", "2", "3"]
    if "2" in which:
        grid_card("SHAADI MEIN TUM KAUN HO?", "Number batao + tag karo apna wala",
                  [(1, "KHANA FIRST", "Baraat se pehle plate haath mein, DJ baad mein"),
                   (2, "PHOTO WALA", "Har kone mein selfie, shaadi ka asli photographer"),
                   (3, "RISHTEDAR CID", "Beta kya karte ho? Package kitna? Shaadi kab?"),
                   (4, "DANCE FLOOR KING", "Pehla gaana bajte hi stage par, sabse last tak")],
                  os.path.join(OUT, "2_shaadi_kaun.jpg"))
        print("card 2 ok")
    if "3" in which:
        names = ["Shah Rukh Khan", "Salman Khan", "Aamir Khan"]
        shots, credits = [], []
        for n in names:
            im, cr = reel.wiki_thumb(n, 800)
            if im is None:
                print("no photo for", n)
                return 1
            shots.append(im)
            credits.append(cr)
        faceoff_card(shots, ["SHAH RUKH", "SALMAN", "AAMIR"], "WEEKEND PAR EK FILM: KISKI?", ", ".join(dict.fromkeys(credits)),
                     os.path.join(OUT, "3_khan_faceoff.jpg"))
        print("card 3 ok")
    if "1" in which:
        prompts = ["Indian man in a steamy winter bathroom pouring a bucket of hot water over himself, cold winter morning, "
                   "breath mist, bold comic illustration, no text",
                   "Indian man cosy under a thick rajai quilt on a bed with a cup of chai, winter morning light through window, "
                   "bold comic illustration, no text"]
        pics = []
        for p in prompts:
            try:
                img, model = reel.flux_image(p + reel.FLUX_AVOID, random.randint(1, 999999)) if os.environ.get("TRY_PAINTERS") else (_ for _ in ()).throw(RuntimeError("skipped"))
                pics.append(img)
                print("painter ok:", model)
            except Exception as e:
                print("painter failed:", str(e)[:100])
                pics.append(None)
        if True:
            if any(p is None for p in pics):
                pics = [None, None]
            debate_card(pics[0], pics[1], "SARDI MEIN NAHANA:", "ROZ YA HAFTE MEIN?", "ROZ NAHANA", "RAJAI ZINDABAD",
                        "SARDI SPECIAL", os.path.join(OUT, "1_sardi_debate.jpg"))
            print("card 1 ok")
        else:
            print("card 1 skipped: painters busy")
    return 0


if __name__ == "__main__" and not (len(sys.argv) > 1 and sys.argv[1] == "v2"):
    sys.exit(main())


# ---------- v2 (owner 24 Nov 2026: 'not attractive, no one would stop'): big sharp faces, glow, huge hook ----------
def glow_text(im, xy, text, font, fill, glow, anchor="mm"):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=font, fill=glow + (255,), anchor=anchor, stroke_width=10, stroke_fill=glow + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(14))
    im.paste(layer, (0, 0), layer)
    ImageDraw.Draw(im).text((xy[0] + 5, xy[1] + 6), text, font=font, fill=(0, 0, 0), anchor=anchor)
    ImageDraw.Draw(im).text(xy, text, font=font, fill=fill, anchor=anchor)


def tint(img, color, strength=0.28):
    return Image.blend(img, Image.new("RGB", img.size, color), strength)


def hook_block(im, lines, y, hi=ORANGE, base=48):
    """lines: list of (text, colour). Huge Anton lines with glow."""
    for t, col in lines:
        fnt = fit_font(ImageDraw.Draw(im), t, "Anton-Regular.ttf", W - 90, 150)
        glow_text(im, (W // 2, y), t, fnt, col, (0, 0, 0))
        y += int(fnt.size * 1.02)
    return y


def place_face(canvas, photo, box, scale_w, face_fx, face_fy, tx, ty, color, strength):
    """Paste `photo` scaled to width scale_w so its face (fractions face_fx, face_fy) lands at canvas point (tx, ty),
    clipped to `box` (x0, y0, x1, y1); the rest of the box stays dark."""
    ph = photo.convert("RGB")
    h = int(ph.height * scale_w / ph.width)
    ph = tint(ph.resize((scale_w, h), Image.LANCZOS), color, strength)
    ox, oy = int(tx - face_fx * scale_w), int(ty - face_fy * h)
    x0, y0, x1, y1 = box
    layer = Image.new("RGB", (x1 - x0, y1 - y0), (14, 14, 18))
    layer.paste(ph, (ox - x0, oy - y0))
    canvas.paste(layer, (x0, y0))


def face_vs(left, right, hook1, hook2, name_l, name_r, credit, path, left_face=(0.6, 0.2), right_face=(0.44, 0.2),
            cl=(236, 64, 140), cr=(247, 168, 30)):
    im = Image.new("RGB", (W, H), INK)
    top, bot = 0, H - 64
    bh = bot
    rnd = random.Random(7)
    pts, y = [], 0
    while y <= bh:
        pts.append((W * 0.54 - (y / bh) * W * 0.08 + rnd.randint(-16, 16), y))
        y += 30
    m = Image.new("L", (W, bh), 0)
    ImageDraw.Draw(m).polygon(pts + [(W, bh), (W, 0)], fill=255)
    Lc = Image.new("RGB", (W, bh), INK)
    Rc = Image.new("RGB", (W, bh), INK)
    place_face(Lc, left, (0, 0, W, bh), 860, left_face[0], left_face[1], 250, 560, cl, 0.2)
    place_face(Rc, right, (0, 0, W, bh), 860, right_face[0], right_face[1], 830, 560, cr, 0.16)
    base = Lc.copy()
    base.paste(Rc, (0, 0), m)
    im.paste(base, (0, 0))
    # white torn edge line
    ImageDraw.Draw(im).line([(int(x), int(y)) for x, y in pts], fill=(255, 255, 255), width=8)
    # top + bottom darkening for text
    sh = Image.new("RGBA", (W, bh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for yy in range(bh):
        a = int(235 * max(0, 1 - yy / 430) ** 1.5) + int(235 * max(0, (yy - (bh - 520)) / 520) ** 1.4)
        sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, min(a, 240)))
    im.paste(sh, (0, 0), sh)
    # banner small
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 22, 330, 78), 12, fill=RED)
    d.text((178, 50), "KHABARBAWAAL", font=f("Anton-Regular.ttf", 34), fill="white", anchor="mm")
    d.rounded_rectangle((W - 250, 22, W - 26, 78), 12, fill=(255, 255, 255))
    d.text((W - 138, 50), "FACE-OFF", font=f("Poppins-Bold.ttf", 28), fill=RED, anchor="mm")
    hook_block(im, [(hook1, "white"), (hook2, (255, 214, 64))], 170)
    # names + VS
    d = ImageDraw.Draw(im)
    d.ellipse((W // 2 - 82, 640, W // 2 + 82, 804), fill=RED, outline="white", width=10)
    d.text((W // 2, 722), "VS", font=f("Anton-Regular.ttf", 92), fill="white", anchor="mm")
    nl = fit_font(d, name_l, "Anton-Regular.ttf", W // 2 - 60, 96)
    nr = fit_font(d, name_r, "Anton-Regular.ttf", W // 2 - 60, 96)
    glow_text(im, (W // 4, 1030), name_l, nl, "white", cl)
    glow_text(im, (3 * W // 4, 1030), name_r, nr, "white", cr)
    vote_chip(im, 40, 1100, 440, "COMMENT: " + name_l.split()[0], cl, size=58)
    vote_chip(im, W - 40 - 500, 1100, 440, "COMMENT: " + name_r.split()[0], cr, ink=INK, size=58, angle=3)
    footer(im, "Photos: " + credit, "@khabarbawaal")
    im.save(path, quality=94)


def trio(photos, names, hook1, hook2, credit, path, faces=((0.6, 0.2), (0.44, 0.2), (0.4, 0.2))):
    im = Image.new("RGB", (W, H), INK)
    bot = H - 64
    tw = W // 3
    cols = [(236, 64, 140), (247, 168, 30), (70, 140, 255)]
    for i, ph in enumerate(photos):
        place_face(im, ph, (i * tw, 0, (i + 1) * tw, bot), 660, faces[i][0], faces[i][1], i * tw + tw // 2, 600, cols[i], 0.18)
    d = ImageDraw.Draw(im)
    for i in range(1, 3):
        d.rectangle((i * tw - 6, 0, i * tw + 6, bot), fill="white")
    sh = Image.new("RGBA", (W, bot), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for yy in range(bot):
        a = int(235 * max(0, 1 - yy / 430) ** 1.5) + int(240 * max(0, (yy - (bot - 430)) / 430) ** 1.3)
        sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, min(a, 245)))
    im.paste(sh, (0, 0), sh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 22, 330, 78), 12, fill=RED)
    d.text((178, 50), "KHABARBAWAAL", font=f("Anton-Regular.ttf", 34), fill="white", anchor="mm")
    d.rounded_rectangle((W - 250, 22, W - 26, 78), 12, fill=(255, 255, 255))
    d.text((W - 138, 50), "VOTE KARO", font=f("Poppins-Bold.ttf", 28), fill=RED, anchor="mm")
    hook_block(im, [(hook1, "white"), (hook2, (255, 214, 64))], 170)
    for i, nm in enumerate(names):
        cx = i * tw + tw // 2
        d = ImageDraw.Draw(im)
        d.ellipse((cx - 62, 930 - 62, cx + 62, 930 + 62), fill=cols[i], outline="white", width=8)
        d.text((cx, 932), str(i + 1), font=f("Anton-Regular.ttf", 84), fill="white", anchor="mm")
        nf = fit_font(d, nm, "Anton-Regular.ttf", tw - 20, 76)
        glow_text(im, (cx, 1060), nm, nf, "white", cols[i])
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 1130, W - 70, 1236), 26, fill=RED)
    d.text((W // 2, 1183), "COMMENT MEIN SIRF NUMBER: 1, 2 YA 3", font=f("Anton-Regular.ttf", 52), fill="white", anchor="mm")
    footer(im, "Photos: " + credit, "@khabarbawaal")
    im.save(path, quality=94)


def main2():
    D = "/private/tmp/claude-501/-Users-vikashlal-personal-new-page-insta/3128f4c3-6d3f-440a-a02a-406b68d74081/scratchpad/stars/"
    ld = lambda n: Image.open(D + n)
    os.makedirs(OUT, exist_ok=True)
    face_vs(ld("Alia_Bhatt.jpg"), ld("Katrina_Kaif.jpg"), "KISKA STYLE", "NUMBER 1?", "ALIA", "KATRINA",
            "Alia: Gabriel Hutchinson (CC BY-SA 4.0); Katrina: PR Wire Silverscreen (CC BY-SA 3.0)",
            os.path.join(OUT, "v2_alia_vs_katrina.jpg"))
    trio([ld("Alia_Bhatt.jpg"), ld("Katrina_Kaif.jpg"), ld("Janhvi_Kapoor.jpg")], ["ALIA", "KATRINA", "JANHVI"],
         "3 HEROINES", "1 VOTE: KAUN?", "Alia & Janhvi: Gabriel Hutchinson (CC BY-SA 4.0); Katrina: PR Wire Silverscreen (CC BY-SA 3.0)",
         os.path.join(OUT, "v2_teen_heroine.jpg"))
    print("v2 ok")




if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "v2":
    main2()
