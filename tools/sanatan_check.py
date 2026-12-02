"""Run on GitHub's computer: can the Sanatan Vigyan Reel reach every source it needs from there? Prints OK / FAIL per link; saves nothing."""
import sys, time
sys.path.insert(0, ".")
import requests
import sanatan
import reel as R

ok = bad = 0
def line(flag, text):
    global ok, bad
    ok += flag; bad += (not flag)
    print(("OK   " if flag else "FAIL ") + text)

print("== sources per topic (PubMed / Wikipedia / pages)")
for tid in ("haldi", "tulsi", "surya_namaskar", "om", "tamba", "pranayama", "vedic_chant", "yoga_day", "aryabhata"):
    t = next(x for x in sanatan.load_topics() if x["id"] == tid)
    try:
        s = sanatan.gather(t)
        kinds = [x["type"] for x in s]
        need = ("study" in kinds or "official" in kinds) if t["kind"] == "ritual" else bool(s)
        line(need, f"{tid}: {len(s)} sources {kinds}")
    except Exception as e:
        line(False, f"{tid}: {str(e)[:100]}")
    time.sleep(1.2)

print("== official pages")
for u in ("https://www.un.org/en/observances/yoga-day", "https://ich.unesco.org/en/RL/yoga-01163", "https://www.nobelprize.org/prizes/medicine/2016/press-release/",
          "https://www.isro.gov.in/", "https://www.who.int/news-room/fact-sheets/detail/physical-activity"):
    p = sanatan.seed_page(u)
    line(bool(p), f"{u[:70]} -> {len(p['text']) if p else 0} chars")

print("== photo search + download")
ov = sanatan.openverse_images(["turmeric powder", "Konark Sun Temple wheel"])
line(len(ov) >= 5, f"Openverse: {len(ov)} usable candidates")
cm = [c for c in R.commons_images(["Konark Sun Temple wheel"]) if max(c["w"], c["h"]) >= 1500]
line(len(cm) >= 3, f"Commons: {len(cm)} usable candidates")
hosts = {}
for c in ov + cm:
    hosts.setdefault(c["url"].split("/")[2], c)
for host, c in list(hosts.items())[:6]:
    im = sanatan.download_image(c["url"], c.get("w", 0))
    line(im is not None and max(im.size) >= 1200, f"download from {host}: " + (f"{im.size[0]}x{im.size[1]} sharp {R.photo_sharpness(im):.0f}" if im else "no image"))
    time.sleep(0.8)
print(f"\nSUMMARY: {ok} OK, {bad} FAIL")
sys.exit(0)


print("\n== diagnostics: photo downloads, exact status codes")
UA = sanatan.UA
def code(u, **kw):
    try:
        r = requests.get(u, headers=UA, timeout=40, **kw)
        return f"{r.status_code} {len(r.content)} bytes"
    except Exception as e:
        return "ERR " + str(e)[:60]
r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=30, params={
    "action": "query", "format": "json", "generator": "search", "gsrsearch": "Konark Sun Temple wheel filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 8,
    "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": 1280})
print("Commons API:", r.status_code, r.text[:120].replace("\n", " "))
try:
    pages = list(r.json()["query"]["pages"].values())
except Exception:
    pages = []
for p in pages[:3]:
    ii = p["imageinfo"][0]
    print(" file", p["title"][:50], ii["width"], "x", ii["height"])
    print("   thumburl(1280):", code(ii["thumburl"]))
    print("   original      :", code(ii["url"]))
    print("   thumb 1920    :", code(sanatan.wm_url(ii["url"], ii["width"])))
    time.sleep(1.5)
for host, c in list(hosts.items()):
    print(" openverse host", host, "->", code(sanatan.wm_url(c["url"], c.get("w", 0))))
p = [x for x in ov if "flickr" in x["url"]][:2]
print("flickr candidates in Openverse:", len(p), [code(x["url"]) for x in p])
print("UNESCO page:", code("https://ich.unesco.org/en/RL/yoga-01163"))
