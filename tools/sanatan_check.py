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
