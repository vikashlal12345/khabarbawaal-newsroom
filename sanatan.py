"""🔱 Sanatan Vigyan Reel: the 6 AM Reel on days WITHOUT a festival (owner 2 Dec 2026).

Festival / Navratri day -> the God Reel as before. Every other day -> one tradition + what real research or history says + a proud Sanatan message.
Owner: 'can't you do it at runtime at 6 AM daily?' -> yes, with guard rails, because health / science claims about rituals are a minefield
(many viral 'scientific reasons' are myths):
  1. the topic comes from assets/sanatan_topics.json (names + search hints only, never facts), least recently used first;
  2. the robot FETCHES real sources at run time: PubMed abstracts (reviews / trials), Wikipedia, whitelisted pages (UN, UNESCO, Nobel, ...);
  3. the writer may use ONLY that text; every fact carries a source id; careful words (research suggests / ek study mein), never 'proved' / 'cure';
  4. a second AI call judges every claim against the sources (+1 rewrite), then the strict proofreader looks at the finished frames;
  5. a free credited Wikimedia Commons photo (AI-checked), sources + photo credit printed on the last screen and in the caption;
  6. ANY failure -> the normal God / weekday Reel (reel.make_devotion_reel), so the slot never goes empty.
Switch off: environment SANATAN_REEL=0.
"""
from __future__ import annotations

import io
import json
import os
import random
import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter

import reel as R

ON = os.environ.get("SANATAN_REEL", "1") != "0"
UA = {"User-Agent": "KhabarBawaalStudio/1.0 (github.com/vikashlal12345)"}
TOPICS_FILE = Path(__file__).parent / "assets" / "sanatan_topics.json"
ALLOWED_DOMAINS = ("wisdomlib.org", "koreascience.or.kr", "nih.gov", "ncbi.nlm.nih.gov", "europepmc.org", "ebi.ac.uk", "wikipedia.org", "wikimedia.org", "nobelprize.org", "who.int",
                   "un.org", "unesco.org", "isro.gov.in", "pib.gov.in", "csir.res.in", "ayush.gov.in", "icmr.gov.in", "cdc.gov", "medlineplus.gov")
FORBIDDEN = re.compile(r"(?i)\b(prove[sd]?|proof|cures?|cured|guarantee[sd]?|100\s*%|miracle|scientists? (say|confirm)|doctors? (hate|don't)|"
                       r"treats?|heals?|rog (door|khatam)|ilaaj|pakka fayda)\b")
MYTHS = ("peepal gives oxygen all night; tilak activates the pineal gland; the temple bell kills germs; sleeping head to north and the Earth's magnetic "
         "field; rudraksha or havan 'curing' anything; any 'NASA says' claim; anything about ancient flying machines")

WRITE = {"type": "object", "properties": {
    "hook": {"type": "string", "description": "Roman Hinglish, 3-7 words, the STRONGEST scroll-stopper: the most surprising TRUE detail of the best source (a number, a 'pehli baar' fact, a famous name, a myth the finding corrects) or a question the finding answers. Never 'X kya hai?' or 'X par research kya kehti hai?'"},
    "hook_sub": {"type": "string", "description": "Roman Hinglish, max 7 words, a teaser line that the sources support, or EMPTY"},
    "scenes": {"type": "array", "minItems": 5, "maxItems": 8, "description": "THE REEL, one confident line per screen, in this order: shastra (what a scripture says, only if a source gives it), parampara (what the tradition says / does), kaaran (the traditional reason), material (the material or object: its make), vigyan (the physical / scientific fact a source states), study (a real study, openly naming a different object if it is one), matlab (what it means for us). Use only the kinds the sources support; at least 5 scenes.", "items": {"type": "object", "properties": {
        "label": {"type": "string", "enum": ["shastra", "parampara", "kaaran", "material", "vigyan", "study", "matlab"]},
        "text": {"type": "string", "description": "Roman Hinglish, 6-12 words, ONE confident sentence like a documentary line ('Skanda Purana: ghanti bajane se paap kat'te hain', 'Tamba aur tin ki dhaatu: awaaz lambi aur goonjti hui'). Name the scripture / tradition / study that says it; NEVER a website or author."},
        "src": {"type": "string", "description": "the source id that states it, e.g. S2"}},
        "required": ["label", "text", "src"], "additionalProperties": False}},
    "question": {"type": "string", "description": "Roman Hinglish, max 9 words, a ONE-WORD comment ask, the word in CAPITALS ('Pata tha? HAAN ya NA likho')"},
    "pin_comment": {"type": "string", "description": "Roman Hinglish, max 14 words, a share nudge ('Apne parivar ko bhejo jo ...')"},
    "hashtags": {"type": "array", "items": {"type": "string"}, "description": "exactly 5 hashtags"},
    "keywords": {"type": "array", "items": {"type": "string"}, "description": "6-10 search words (English + Roman Hindi), no #"},
    "photo_query": {"type": "string", "description": "one English Wikimedia Commons search for a clear photo of the thing itself"},
    "usable": {"type": "boolean", "description": "true ONLY if at least one source directly studies / describes THIS practice (not a different herb, group, activity or a general review) and gives a "
               "concrete finding or fact you could state as a scene. false otherwise (the topic is then skipped)"}},
    "required": ["hook", "hook_sub", "scenes", "question",
                 "pin_comment", "hashtags", "keywords", "photo_query", "usable"], "additionalProperties": False}

SYSTEM = f"""You write a 'Sanatan Vigyan' Instagram Reel for young Indians: one tradition, what REAL sources say about it, and a proud Sanatan message.
Plain words for a 20-year-old: 'trials' not RCTs, 'logon' not participants, 'review of 17 studies' is fine, no technical terms. Language: Hinglish in English (Roman) letters ONLY. Never type a single Devanagari character, not even inside a quote. Tone: curious, warm, proud, never preachy.
THE SOURCES BELOW ARE THE ONLY FACTS YOU MAY USE. Every scene must be stated by the source you name (S1, S2, ...); copy numbers, years and
names exactly; do not add anything from your own memory.
Careful words are mandatory for research: 'research suggests', 'ek study mein', 'dikha', 'sanket'. Say if the evidence is small, lab-only or an association.
NEVER write: proved, proof, cure, heal, treat, guarantee, miracle, '100%', 'scientists confirm'. Never give medical advice or tell anyone to stop treatment.
Never use these viral myths: {MYTHS}.
PARAMPARA comes from the 'Owner-approved tradition note' (S0) or the Wikipedia page; never from memory. Never say or hint that the tradition was created for the
researched benefit, that ancestors 'knew' the science, or that the research proves the tradition right: the Reel only puts the tradition and what research says side by side.
The hook must not claim that research explains why the tradition exists: it asks a curiosity question about the thing or the finding ('Haldi par research kya kehti hai?').
Use ONLY what the sources say about the practice itself (scripture and tradition lines count when a source states them): if a study tested something else (a handshake, a different herb, a different group), do not apply it here.
Respect: no hate or put-down of any community, religion or science; no politics; no claims about living people unless a source says it. The Sanatan message
is about pride in the tradition's wisdom ('hamari parampara mein gehri samajh hai'), not about being better than others.
MYTH topics (kind=myth): the owner note S0 says what many people wrongly or narrowly believe. the 'parampara' scene = that common belief in plain words (from S0); the other scenes = what the SOURCES
actually say (texts, versions, history). Where texts or traditions differ, say so by naming each version exactly as the source gives it ('Valmiki Ramayana mein ... , Adhyatma Ramayana mein ...'); never decide theology, never mock
the belief or anyone, never blame a person or community. The hook is a myth-vs-reality curiosity the sources back ('Sita ki Agni Pariksha: sach kya hai?').
KYUN topics (kind=kyun): 'why do we do this'. the 'parampara' scene = the practice (S0); the other scenes = the reasons or meanings the sources give, each as 'kuch parampara / kathaon ke anusaar ...' (exactly as sourced), or what real research says if a study covers it. Never invent a reason.
For myth / kyun topics the 'question' asks a ONE-WORD comment and 'pin_comment' is a share nudge ('Yeh us dost ko bhejo jo ... samajhta hai').
NEVER name a website, newspaper, channel or author inside any text line (hook, hook_sub, any scene, question): the sources are printed separately at the bottom of every frame. Write the fact itself ('Parampara ke anusaar ...', 'Ek study mein ...' are fine; 'Navbharat Live ke anusaar ...' or 'Daily Jagran: ...' are NOT).
SCIENCE LINE (owner 4 Dec 2026): for a custom, ritual or object, if ANY source explains the physical or scientific reason (the metal / material, the sound frequency, ringing time, resonance, shape, smoke, light) or reports a study of it, give it as its own 'vigyan' or 'study' scene, in plain words, with the honest limit as a short scene or inside the line ('abhi tak ghanti par seedha study nahi'). A study of a closely related thing (a metal singing bowl for a temple bell) may be used ONLY if the line openly says it is a different object ('Alag cheez, par dhaatu ki dhwani par ek study mein ...'). Never claim germ-killing, chakra, healing or 'frequency cures'.
SOURCES AND ANGLE: sources come from many places (Wikipedia, research papers, Hindu organisations, temple and scripture sites, news). Prefer the original text or the most authoritative page; never rely on one site when others cover it.
When sources differ, say 'alag-alag parampara / granth mein ...' and show each version; never pick a winner and never put down any view. Choose the angle the sources support best: (1) meaning in the scriptures / tradition, (2) the traditional reason or story behind the practice, (3) what real research says, ONLY if a source studies this practice. Science is NOT required: a practice with no study is told through meaning and tradition.
Heritage topics (kind=heritage): history and culture facts exactly as the sources state them; if the source says 'debated' or 'according to', keep that wording.
SCENES (owner 4 Dec 2026, after a short he liked: 'frame sentences with confidence'): write 5-8 SCENES, each ONE confident, short documentary-style line (6-12 words), a new idea per scene, in the order shastra -> parampara -> kaaran -> material -> vigyan -> study -> matlab (skip a kind no source supports). Take scripture and tradition lines from the sources (Purana, Veda, Shastra, kathas, temple custom: name the text exactly as the source does, 'Skanda Purana: ...', 'Parampara: ...'); the science and study scenes only what a source states. Confident does not mean exaggerated: attribute every benefit to the one who says it (scripture / tradition / a study), never state an unproven benefit as plain fact, no medical advice. Every scene needs the source id that states it. A string of 5+ scenes where only tradition lines exist is fine when no study covers the practice.
HOOK: the hook decides whether anyone watches. Make it very strong but TRUE: lead with the most surprising concrete detail the sources give, e.g. '15 trials ne haldi ko parkha',
'Ek study: 1,621 logon par haldi', 'Zero ka sabse purana saboot Bharat se', 'Panini: 2,500 saal purana code', 'Dadi ka nuskha, lab mein test hua' (only if the source shows it). Short, spoken
words, no jargon, no clickbait that the sources do not back (the judge checks the hook like any claim).
Pick the single most CONCRETE finding of the BEST source (group size, what was measured, what changed, a year, a number) and say it plainly: a dull or off-topic line is worse than
no Reel. If no source directly studies this practice, set usable=false (the robot then skips the topic); never stretch a study of something else to fit."""

JUDGE = {"type": "object", "properties": {
    "ok": {"type": "boolean", "description": "true only when EVERY claim in the Reel text is stated by the SOURCES, with no stronger wording"},
    "problems": {"type": "array", "items": {"type": "object", "properties": {
        "field": {"type": "string"}, "text": {"type": "string"}, "why": {"type": "string"}}, "required": ["field", "text", "why"],
        "additionalProperties": False}}}, "required": ["ok", "problems"], "additionalProperties": False}

JUDGE_SYSTEM = """You are a strict fact-checker for a health / history Reel. Compare each text field with the SOURCES. Flag a field when: it states something the sources do not
say; it is stronger than the sources (cause instead of association, 'proves', 'cures', a bigger number, a wider group of people); a year, number or name differs; it
mixes lab or animal findings with human results; or it gives medical advice. A short neutral tradition description in 'parampara' is fine if it matches the 'Owner-approved tradition note' (S0) or the Wikipedia page. Also flag any line that
implies the research proves the tradition right, applies a study of something else to this practice, or gives a benefit the sources do not state. The hook is a curiosity
question: accept it unless it states an unsupported fact or claims the research explains the tradition. A line about a closely related object is acceptable when it openly says it is a different object and the source really states the finding. Check hook_sub and every scene (field 'scene N') too. A scene may state what a scripture or the tradition says, exactly as a source gives it; attribute-style lines ('Skanda Purana: ...') are fine when a source says so. Return ok=false with the problems, or ok=true."""


# ---------------------------------------------------------------- topics

def load_topics() -> list[dict]:
    return json.loads(TOPICS_FILE.read_text())["topics"]


def wanted(day: date) -> bool:
    """True on days without a festival (the God Reel keeps festival / Navratri days)."""
    try:
        return R.devotion_subject(day)["kind"] == "weekday"
    except Exception as e:
        print(f"  ! festival check failed ({str(e)[:80]}): the God Reel stays")
        return False


def pick_topics(state: dict, how_many: int = 3) -> list[dict]:
    """Least recently used first (never used = first); rituals twice as often as heritage."""
    used = state.get("sanatan_used", [])
    topics = load_topics()
    def age(t):
        return used[::-1].index(t["id"]) if t["id"] in used else 10 ** 6   # larger = longer ago
    random.shuffle(topics)
    forced = os.environ.get("SANATAN_TOPIC", "").strip()
    if forced and any(t["id"] == forced for t in topics):
        return [t for t in topics if t["id"] == forced][:1]
    boost = {"myth": 0, "kyun": 0, "ritual": 15, "heritage": 40}   # owner 3 Dec 2026: shareable myth-vs-reality / 'why do we do this' first
    ranked = sorted(topics, key=lambda t: (-age(t) - 0 + boost.get(t["kind"], 40)))
    return ranked[:how_many]


DISCOVER = {"type": "object", "properties": {
    "name": {"type": "string", "description": "short Roman name of the practice / symbol / belief, e.g. 'Nimbu mirchi ka totka'"},
    "kind": {"type": "string", "enum": ["myth", "kyun"], "description": "myth = a widespread wrong or narrow belief about it; kyun = 'why do we do this'"},
    "note": {"type": "string", "description": "Roman Hinglish, max 30 words: NEUTRAL description of the practice, or of what many people believe. No facts, dates, reasons or benefits."},
    "pubmed": {"type": "string", "description": "English PubMed search words ONLY if medical research on this exact practice plausibly exists, else empty"},
    "wiki": {"type": "array", "items": {"type": "string"}, "description": "1-2 English Wikipedia page titles that may cover it"},
    "photo": {"type": "array", "items": {"type": "string"}, "description": "2-3 English picture searches for a respectful real photo or traditional artwork of it"},
    "hint": {"type": "string", "description": "English, one line: the physical / scientific facts worth looking up for this practice (the material or metal, sound frequency, smoke, light, posture, food ...) and any study of it, or empty"}},
    "required": ["name", "kind", "note", "pubmed", "wiki", "photo", "hint"], "additionalProperties": False}


def discover_topic(state: dict) -> dict | None:
    """Runtime topic search (owner 3 Dec 2026): Claude proposes ONE Hindu practice / ritual / symbol / belief that young Indians wonder about and would send to a friend.
    It gives only the name and a neutral note, never facts: the facts come from the sources found afterwards (a topic with no real sources is skipped)."""
    import fun
    done = [t["name"] for t in load_topics()] + state.get("sanatan_found", [])[-60:]
    user = ("Already covered (do not repeat or pick a close variant): " + "; ".join(done) + ".\n\nPropose ONE new topic: a Sanatan / Hindu practice, ritual, custom, symbol, festival habit or widespread misconception "
            "that young Indians ask about ('why do we ...?') or get wrong, and that friends would forward. Examples of the kind: nimbu-mirchi, tilak, conch, ringing the temple bell, fasting on Ekadashi, "
            "touching feet, rangoli, mehendi, Tulsi vivah, peepal pooja, sindoor, mangalsutra, shaving the head, 7 pheras. Skip anything about caste, other communities, politics or conflict.")
    out = fun.claude_json("You pick topics for a respectful, proud Sanatan Dharma explainer Reel. Output the topic only, in the schema. Never state facts.", user, DISCOVER,
                          R.CONFIG.get("membership_model", "sonnet"), purpose="sanatan topic search")
    if not out.get("name") or out["name"].lower() in (n.lower() for n in done):
        return None
    slug = re.sub(r"[^a-z0-9]+", "_", out["name"].lower()).strip("_")[:40]
    t = {"id": f"d_{slug}", "kind": out["kind"], "name": out["name"], "pubmed": out.get("pubmed", ""), "wiki": out.get("wiki", [])[:2], "seeds": [], "photo": out.get("photo", [])[:3], "hint": out.get("hint", ""),
         "care": "Folk or traditional practice: give only what the sources state; say 'maanyata hai' / 'parampara ke anusaar'; claim science only if a source studies this exact practice. Never mock the belief."}
    t["perception" if out["kind"] == "myth" else "tradition"] = out["note"]
    return t


# ---------------------------------------------------------------- sources

def pubmed(query: str, n: int = 4) -> list[dict]:
    """Abstracts of reviews / trials (free NCBI E-utilities)."""
    out = []
    for filt in (" AND (systematic review[pt] OR meta-analysis[pt] OR randomized controlled trial[pt] OR review[pt])", ""):
        try:
            r = requests.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", headers=UA, timeout=25, params={
                "db": "pubmed", "term": f"({query}){filt}", "retmax": 8, "sort": "relevance", "retmode": "json"}).json()
            ids = r["esearchresult"]["idlist"]
            if not ids:
                continue
            x = requests.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", headers=UA, timeout=30, params={
                "db": "pubmed", "id": ",".join(ids), "retmode": "xml"}).text
            for art in ET.fromstring(x).findall(".//PubmedArticle"):
                abstract = " ".join("".join(t.itertext()) for t in art.findall(".//Abstract/AbstractText")).strip()
                if len(abstract) < 250:
                    continue
                year = (art.findtext(".//JournalIssue/PubDate/Year") or (art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4])
                out.append({"label": f"PubMed {art.findtext('.//PMID')}: {''.join(art.find('.//ArticleTitle').itertext())[:140]} "
                                     f"({art.findtext('.//Journal/Title') or ''}, {year})",
                            "short": f"PubMed {art.findtext('.//PMID')} ({year})", "type": "study",
                            "types": [p.text for p in art.findall(".//PublicationType")][:4], "text": abstract[:2300],
                            "url": f"https://pubmed.ncbi.nlm.nih.gov/{art.findtext('.//PMID')}/"})
            if len(out) >= n:
                break
        except Exception as e:   # NCBI answers fast repeats with an error page: wait and try this filter once more
            print(f"  ! PubMed '{query[:40]}' failed: {str(e)[:100]}")
            import time
            time.sleep(2.0)
    return out[:n]


def pubmed_by_ids(ids: list[str]) -> list[dict]:
    """Abstracts of exact PubMed papers the topic names (owner-curated, e.g. a study of the same kind of sound)."""
    import time
    out = []
    for attempt in range(3):
        try:
            x = requests.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", headers=UA, timeout=30, params={
                "db": "pubmed", "id": ",".join(ids), "retmode": "xml"}).text
            for art in ET.fromstring(x).findall(".//PubmedArticle"):
                abstract = " ".join("".join(t.itertext()) for t in art.findall(".//Abstract/AbstractText")).strip()
                if len(abstract) < 250:
                    continue
                year = (art.findtext(".//JournalIssue/PubDate/Year") or (art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4])
                out.append({"label": f"PubMed {art.findtext('.//PMID')}: {''.join(art.find('.//ArticleTitle').itertext())[:140]} "
                                     f"({art.findtext('.//Journal/Title') or ''}, {year})",
                            "short": f"PubMed {art.findtext('.//PMID')} ({year})", "type": "study", "types": [p.text for p in art.findall(".//PublicationType")][:4],
                            "text": abstract[:2300], "url": f"https://pubmed.ncbi.nlm.nih.gov/{art.findtext('.//PMID')}/"})
            return out
        except Exception as e:
            print(f"  ! PubMed ids {ids} failed ({attempt + 1}): {str(e)[:80]}")
            time.sleep(2.5 * (attempt + 1))
    return out


def wikipedia(title: str, chars: int = 2600) -> dict | None:
    import time
    for attempt in range(3):
        try:
            resp = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=25, params={
                "action": "query", "format": "json", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": title})
            r = resp.json()
            page = next(iter(r["query"]["pages"].values()))
            text = re.sub(r"\n=+ (See also|References|External links|Further reading|Notes|Bibliography|Sources) =+.*", "", (page.get("extract") or "").strip(), flags=re.S)[:chars].strip()
            if len(text) < 200:
                return None
            return {"label": f"Wikipedia: {page['title']}", "short": f"Wikipedia ({page['title']})", "type": "reference", "text": text,
                    "url": f"https://en.wikipedia.org/wiki/{page['title'].replace(' ', '_')}"}
        except Exception as e:   # Wikipedia answers bursts with a non-JSON page: wait and ask again
            if attempt == 2:
                print(f"  ! Wikipedia '{title}' failed: {str(e)[:100]}")
                return None
            time.sleep(2.5 * (attempt + 1))
    return None


def seed_page(url: str) -> dict | None:
    import carousel
    host = re.sub(r"^https?://([^/]+).*$", r"\1", url).lower()
    if not any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS):
        return None
    try:
        html = carousel.page_html(url)
        text = carousel.article_text(html, limit=9000 if "wisdomlib" in host else 3000)
        if len(text or "") < 300:   # some official pages (UNESCO) have no article tag: take the paragraphs
            body = re.sub(r"(?is)<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>", " ", html or "")
            paras = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p)).strip() for p in re.findall(r"(?is)<(?:p|li)[^>]*>(.*?)</(?:p|li)>", body)]
            text = " ".join(p for p in paras if len(p) > 60)[:3000]
    except Exception as e:
        print(f"  ! page {url[:60]} failed: {str(e)[:80]}")
        return None
    if len(text or "") < 300:
        print(f"  ! page {url[:70]}: too little text ({len(text or '')} chars): not used")
        return None
    return {"label": f"{host}: {url}", "short": host.replace("www.", ""), "type": "official", "text": text, "url": url}


def gather(topic: dict) -> list[dict]:
    sources = []
    if topic.get("tradition"):
        sources.append({"label": "Owner-approved tradition note", "short": "tradition note", "type": "tradition", "text": topic["tradition"], "url": ""})
    if topic.get("perception"):
        sources.append({"label": "Owner note: what many people believe", "short": "common belief note", "type": "tradition", "text": topic["perception"], "url": ""})
    if topic.get("pubmed"):
        sources += pubmed(topic["pubmed"])
    if topic.get("pmids"):
        sources += pubmed_by_ids(topic["pmids"])
    for t in topic.get("wiki", [])[:2]:
        w = wikipedia(t, 14000 if topic["kind"] in ("myth", "kyun") else 3500)
        if w and all(w["label"] != s["label"] for s in sources):
            sources.append(w)
    for u in topic.get("seeds", [])[:2]:
        s = seed_page(u)
        if s:
            sources.append(s)
    seen_t, uniq = set(), []
    for sc in sources:   # the same abstract twice (a PubMed paper found by two searches) is one source
        k = sc["text"][:120]
        if k not in seen_t:
            seen_t.add(k); uniq.append(sc)
    sources = uniq
    if os.environ.get("SANATAN_WEB", "1") != "0":
        try:
            sources += web_sources(topic)
        except Exception as e:
            print(f"  ! web sources failed: {str(e)[:100]}")
    for i, s in enumerate(sources):
        s["id"] = f"S{i}"
    return sources


def web_sources(topic: dict, how_many: int = 5) -> list[dict]:
    """Owner 3 Dec 2026: 'search the whole internet, not only Wikipedia; several websites, several sources'. Pages found by Claude's web search (find_pages), read by our own code
    (so each fact comes from real page text), different sites only; Bing's page results are the backup if the search fails."""
    import carousel
    skip = ("wikipedia.org", "youtube.", "facebook.", "instagram.", "twitter.", "x.com", "pinterest.", "quora.", "reddit.", "amazon.", "flipkart.", "wikimedia.")
    shop = re.compile(r"(?i)add to cart|your cart|free delivery|buy now|shipping|checkout|% off|order now|security service|verify you are human|access denied|captcha|enable javascript|enable cookies")
    try:
        cands = find_pages(topic)
    except Exception as e:
        if type(e).__name__ == "ClaudeLimit":
            raise
        print(f"  ! page search failed ({str(e)[:100]}): Bing results are used")
        cands = [{"url": h["url"], "site": h["site"], "kind": "other"} for h in bing_pages(f"{topic['name']} meaning Hindu tradition", 8)]
    out, seen = [], set()
    for c in cands:
        site = re.sub(r"^https?://(www\.|m\.)?([^/]+).*$", r"\2", c["url"]).lower()
        if site in seen or any(x in site for x in skip):
            continue
        seen.add(site)
        try:
            text = carousel.article_text(carousel.page_html(c["url"]), limit=3500) or ""
        except Exception:
            continue
        if len(text) < 500 or shop.search(text):
            continue
        out.append({"label": f"{c['site']}: {c['url']}", "short": c["site"][:30], "type": "web", "text": text, "url": c["url"]})
        if len(out) >= how_many:
            break
    return out


FIND = {"type": "object", "properties": {"pages": {"type": "array", "items": {"type": "object", "properties": {
    "url": {"type": "string"}, "site": {"type": "string", "description": "the website's name"},
    "kind": {"type": "string", "enum": ["scripture", "hindu_org_or_temple", "university_or_research", "news_or_magazine", "encyclopedia", "other"]}},
    "required": ["url", "site", "kind"], "additionalProperties": False}, "description": "5-8 pages from DIFFERENT websites"}},
    "required": ["pages"], "additionalProperties": False}


def find_pages(topic: dict) -> list[dict]:
    """Owner 3 Dec 2026: 'search the whole internet, take information from several websites, give several sources'. Claude's own web search finds the pages
    (Bing's page for the robot is poor for Hindi-English terms); our code then reads each page, so every fact still comes from real page text."""
    import fun
    ask = (f"Topic: {topic['name']} (Hindu / Sanatan Dharma). What it is: {topic.get('tradition') or topic.get('perception') or ''}\n"
           "Use web search (several English searches, also try the Hindi / Sanskrit name) and return 5-8 pages from DIFFERENT websites that explain the meaning, origin, "
           "scriptural basis, traditional reasons or research for this. Prefer: the original scripture text or a translation, Hindu organisations and temple trusts, "
           "universities and research papers, Indian news explainers, encyclopedias."
           + (f" Also find pages about: {topic['hint']}." if topic.get("hint") else "") + " "
           " Never shops, astrology-selling pages, videos, social media, forums or Wikipedia. Return only real URLs you saw in the results.")
    out = fun.claude_json("You find web pages for a fact-based explainer. Return only URLs that appeared in your web search results.", ask, FIND,
                          R.CONFIG.get("membership_model", "sonnet"), timeout=420, purpose="sanatan find pages", web=True)
    return [x for x in out.get("pages", []) if x["url"].startswith("http")]


def sources_text(sources: list[dict]) -> str:
    return "\n\n".join(f"[{s['id']}] {s['label']}\n{s['text']}" for s in sources)


# ---------------------------------------------------------------- writing + checking

def local_check(post: dict, sources: list[dict], kind: str) -> list[str]:
    ids = {s["id"]: s for s in sources}
    bad = []
    texts = [("hook", post.get("hook", "")), ("hook_sub", post.get("hook_sub", "")), ("question", post.get("question", "")), ("pin_comment", post.get("pin_comment", ""))] + \
            [(f"scene {i + 1}", sc["text"]) for i, sc in enumerate(post.get("scenes", []))]
    for k, t in texts:
        if FORBIDDEN.search(t):
            bad.append(f"{k}: forbidden word ({FORBIDDEN.search(t).group(0)})")
        if re.search(r"[ऀ-ॿ]", t):
            bad.append(f"{k}: Devanagari letters")
    for sc in sources:
        nm = re.sub(r"\s*\(.*?\)|^https?://|\.(com|in|org|net|co)\b.*$|^www\.", "", sc.get("short", ""), flags=re.I).strip()
        if len(nm) >= 4 and sc.get("type") != "tradition":
            for k, t in texts[:2] + texts[4:]:
                if re.search(re.escape(nm), t, re.I):
                    bad.append(f"{k}: names the source '{nm}': remove it (sources are shown at the bottom of the frame)")
    if len(post["hook"].split()) > 8:
        bad.append("hook is longer than 8 words: make it a short scroll-stopper (3-7 words)")
    scenes = post.get("scenes", [])
    if len(scenes) < 4:
        bad.append("fewer than 4 scenes: write 5-8")
    for i, sc in enumerate(scenes):
        if sc["src"] not in ids:
            bad.append(f"scene {i + 1} has no valid source id")
        if len(sc["text"].split()) > 17:
            bad.append(f"scene {i + 1} is longer than 17 words: shorten it to 12 or fewer")
    if kind == "ritual" and not any(ids.get(sc["src"], {}).get("type") in ("study", "official") for sc in scenes):
        bad.append("a ritual Reel needs at least one scene from a research abstract or an official page")
    if len(post["hashtags"]) < 3:
        bad.append("hashtags missing")
    return bad


MESSAGES = [("Apni jadon ko jaano", "Garv se nibhao"), ("Parampara ko samjho", "Aage badhao"), ("Seekho, sawaal karo", "Phir nibhao"),
            ("Apni virasat par garv karo", "Aage sunao"), ("Jaano, samjho, nibhao", "Yehi Sanatan hai")]   # owner-approved invitations, never AI-written claims


def finish_post(post: dict, topic: dict) -> dict:
    """Adds the approved message lines and the caption built ONLY from the verified lines."""
    m1, m2 = MESSAGES[sum(map(ord, topic["id"])) % len(MESSAGES)]
    post["message"], post["message2"] = m1, m2
    post["caption"] = "\n".join(sc["text"] for sc in post["scenes"])
    return post


def judged(post: dict) -> dict:
    return {k: v for k, v in post.items() if k not in ("hashtags", "keywords", "pin_comment", "photo_query", "question")}


def write_post(topic: dict, sources: list[dict]) -> dict:
    import fun
    model = R.CONFIG.get("membership_model", "sonnet")
    user = (f"Topic: {topic['name']} (kind: {topic['kind']}).\nCare notes for this topic: {topic.get('care', '')}\n\nSOURCES:\n{sources_text(sources)}\n\n"
            "Write the Reel text now." + (f"\n\nOWNER REQUIREMENT FOR THIS TOPIC: {topic['must']}" if topic.get("must") else ""))
    post = fun.claude_json(SYSTEM, user, WRITE, model, purpose="sanatan write")
    if not post.get("usable"):
        raise RuntimeError(f"no source directly covers {topic['name']}")
    OPTIONAL = ("hook_sub",)
    for attempt in range(4):
        post = finish_post(post, topic)
        problems = [f"{p}" for p in local_check(post, sources, topic["kind"])]
        verdict = fun.claude_json(JUDGE_SYSTEM, f"SOURCES:\n{sources_text(sources)}\n\nREEL TEXT (JSON):\n{json.dumps(judged(post), ensure_ascii=False)}", JUDGE,
                                  model, purpose="sanatan judge")
        flagged = [(p["field"].split(":")[0].split("/")[0].strip(), p) for p in verdict["problems"]]
        hard, dropped = [], 0
        for f, p in flagged:
            if f in OPTIONAL:
                post[f] = ""
            elif f in ("message", "message2", "hashtags", "caption"):
                continue
            else:   # a scene the sources do not back is dropped (the Reel keeps at least 4); anything else must be fixed
                key = re.sub(r"\W+", "", p["text"].lower())[:30]
                hit = [sc for sc in post["scenes"] if key and key in re.sub(r"\W+", "", sc["text"].lower())]
                if hit and len(post["scenes"]) - dropped > 4 and f.startswith(("scene", "scenes")):
                    post["scenes"].remove(hit[0]); dropped += 1
                else:
                    hard.append(f"{f}: '{p['text'][:80]}' -> {p['why']}")
        if dropped:
            print(f"  sanatan: dropped {dropped} unsupported scene(s)")
            post = finish_post(post, topic)
        problems += hard
        if not problems:
            return post
        print(f"  sanatan check round {attempt + 1}: {len(problems)} problem(s): {problems[:3]}")
        if attempt == 3:
            break
        post = fun.claude_json(SYSTEM, user + "\n\nYour first version had these problems, fix them (remove or soften the claim; do not add new facts; leave out a scene if unsure):\n- "
                               + "\n- ".join(problems), WRITE, model, purpose="sanatan write")
    raise RuntimeError(f"sanatan text not verified for {topic['name']}: {problems[:2]}")


# ---------------------------------------------------------------- picture

def openverse_images(queries: list[str]) -> list[dict]:
    """Free-licence photos from Openverse (a search engine for CC / public-domain images: Flickr, Wikimedia, museums) with the creator's credit."""
    out, seen = [], set()
    for q in queries:
        try:
            r = requests.get("https://api.openverse.org/v1/images/", headers=UA, timeout=25, params={
                "q": q, "license": "cc0,by,by-sa,pdm", "page_size": 15, "extension": "jpg", "size": "large"}).json()
        except Exception as e:
            print(f"  ! Openverse '{q}' failed: {str(e)[:80]}")
            continue
        for x in r.get("results", []):
            w, h = x.get("width") or 0, x.get("height") or 0
            if not x.get("url") or x["url"] in seen or max(w, h) < 1500 or min(w, h) < 900:
                continue
            seen.add(x["url"])
            lic = f"CC {x['license'].upper()} {x.get('license_version', '')}".strip() if x.get("license") not in ("cc0", "pdm") else x["license"].upper()
            out.append({"url": x["url"], "credit": ", ".join(p for p in ((x.get("creator") or "")[:40], lic, {"wikimedia": "Wikimedia Commons"}.get(x.get("source"), (x.get("source") or "").title())) if p),
                        "w": w, "h": h, "title": x.get("title") or ""})
    return out


def wm_url(url: str, w: int) -> str:
    """Wikimedia throttles full-size originals (HTTP 429) and refuses 1920 px thumbnails (400, tested from GitHub 2 Dec 2026): ask for the 1280 px thumbnail."""
    m = re.match(r"^(https://upload\.wikimedia\.org/wikipedia/(?:commons|en))/(?!thumb/)([0-9a-f]/[0-9a-f]{2})/([^/]+)$", url)
    if not m:   # already a thumbnail (e.g. 1080 px from Commons search): rebuild it at a standard width
        m = re.match(r"^(https://upload\.wikimedia\.org/wikipedia/(?:commons|en))/thumb/([0-9a-f]/[0-9a-f]{2})/([^/]+)/\d+px-[^/]+$", url)
    if not m:
        return url
    return f"{m.group(1)}/thumb/{m.group(2)}/{m.group(3)}/1280px-{m.group(3)}"   # 1280 works from GitHub; 1920 answers HTTP 400


def commons_api_thumb(url: str) -> str | None:
    """Ask Commons itself for a ready 1280 px thumbnail address of the file behind this upload.wikimedia.org link."""
    import urllib.parse
    m = re.search(r"/([^/]+)$", re.sub(r"/thumb/([0-9a-f]/[0-9a-f]{2})/([^/]+)/[^/]+$", r"/\1/\2/\2", url))
    name = urllib.parse.unquote(url.split("/thumb/")[1].split("/")[2]) if "/thumb/" in url else (urllib.parse.unquote(m.group(1)) if m else "")
    if not name:
        return None
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=25, params={
            "action": "query", "format": "json", "titles": "File:" + name, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 1280}).json()
        return next(iter(r["query"]["pages"].values()))["imageinfo"][0].get("thumburl")
    except Exception:
        return None


def download_image(url: str, w: int = 0, raw: bool = False) -> Image.Image | None:
    """raw=True: the address already came from Wikimedia's own API (a working thumbnail), use it as it is."""
    import time
    tried_api = raw
    target = url if raw else wm_url(url, w)
    for attempt in range(3):
        try:
            r = requests.get(target, headers=UA, timeout=25)
            if r.status_code == 200:
                return Image.open(io.BytesIO(r.content)).convert("RGB")
            if r.status_code == 429:   # asked too fast: wait and ask again
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code in (400, 404) and not tried_api and "wikimedia.org" in url:   # a built thumbnail address was refused: ask Commons for the real one
                tried_api = True
                alt = commons_api_thumb(url)
                if alt:
                    target = alt
                    continue
            return None
        except Exception:
            time.sleep(1.5)
    return None


def bing_pages(query: str, limit: int = 8) -> list[dict]:
    """Ordinary Bing WEB search (pages, not an image-search scrape): real page links + site names, for their main picture (owner 3 Dec 2026: any good photo, just name the source)."""
    import base64, html as H
    from urllib.parse import quote, urlsplit, parse_qs
    try:
        page = requests.get(f"https://www.bing.com/search?q={quote(query)}&setlang=en-IN&cc=IN", headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17 Safari/605.1.15"}, timeout=20).text
    except requests.RequestException:
        return []
    out = []
    for m in re.finditer(r'<li class="b_algo"[^>]*>.*?<h2[^>]*><a[^>]+href="([^"]+)"', page, re.S):
        u = H.unescape(m.group(1))
        if "bing.com/ck/a" in u:
            enc = parse_qs(urlsplit(u).query).get("u", [""])[0]
            try:
                u = base64.urlsafe_b64decode(enc[2:] + "=" * (-len(enc[2:]) % 4)).decode()
            except Exception:
                continue
        if u.startswith("http") and "bing.com" not in u:
            out.append({"url": u, "site": urlsplit(u).netloc.removeprefix("www.")})
        if len(out) >= limit:
            break
    return out


def bing_images(query: str, limit: int = 10) -> list[dict]:
    """Plain internet image search (owner 3 Dec 2026: 'take any picture from the internet, I check the rights before posting'): Bing Images results,
    the picture's own URL + the site it sits on. Always free=False: the Reel carries a 'check the rights' note."""
    import html as H, json as J
    from urllib.parse import quote, urlsplit
    try:
        page = requests.get(f"https://www.bing.com/images/search?q={quote(query)}&qft=+filterui:imagesize-large&form=IRFLTR&setlang=en-IN",
                            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17 Safari/605.1.15"}, timeout=20).text
    except requests.RequestException:
        return []
    out = []
    for m in re.finditer(r'class="iusc"[^>]*\sm="([^"]+)"', page):
        try:
            d = J.loads(H.unescape(m.group(1)))
        except Exception:
            continue
        u = d.get("murl", "")
        site = urlsplit(d.get("purl", "") or u).netloc.removeprefix("www.")
        if u.startswith("http") and site and not re.search(r"(?i)pinterest|shutterstock|alamy|gettyimages|istock|dreamstime|123rf|depositphotos|freepik|vecteezy|pngtree|stock\.adobe|rawpixel|pikbest|lovepik|midjourney|playground|craiyon|artstation", site):
            out.append({"url": u, "credit": site, "free": False, "w": 0, "raw": True})
        if len(out) >= limit:
            break
    return out


def wiki_page_images(title: str, n: int = 10) -> list[dict]:
    """The pictures used on a topic's Wikipedia page (paintings, sculptures, photos), 1280 px, credited from Commons' own data."""
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=UA, timeout=25, params={
            "action": "query", "format": "json", "generator": "images", "titles": title, "gimlimit": 50, "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1280, "redirects": 1}).json()
    except Exception:
        return []
    out = []
    for pg in (r.get("query", {}).get("pages", {}) or {}).values():
        ii = (pg.get("imageinfo") or [{}])[0]
        if ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 900 or ii.get("height", 0) < 600 or not ii.get("thumburl"):
            continue
        if re.search(r"(?i)logo|icon|flag|map|symbol|signature|stamp|coin", pg.get("title", "")):
            continue
        md = ii.get("extmetadata", {})
        who = re.sub(r"<[^>]+>", "", (md.get("Artist", {}) or {}).get("value", "") or "").strip()[:40]
        lic = (md.get("LicenseShortName", {}) or {}).get("value", "")
        out.append({"url": ii["thumburl"], "credit": ", ".join(x for x in (who, lic, "Wikimedia Commons") if x), "free": True, "w": 1280, "raw": False,
                    "area": ii["width"] * ii["height"]})
    out.sort(key=lambda c: -c["area"])
    return out[:n]


def web_photo_candidates(topic: dict, post: dict, sources: list[dict]) -> list[dict]:
    """Owner 3 Dec 2026: 'download any image at run time, just give the source at the bottom; I check before posting'. Besides the free-licence search:
    the lead photo of the topic's Wikipedia pages, the main image of the source pages (UN, UNESCO, ISRO ...) and the photos of news articles about the topic.
    free=False marks pictures whose licence is not known: the Reel then carries a 'check the rights' note."""
    import create_post
    import generate as g
    out = []
    for t in topic.get("wiki", [])[:2]:
        u = create_post.wikipedia_photo(t)
        if u:
            out.append({"url": u, "credit": "Wikipedia / Wikimedia Commons", "free": True, "w": 2100, "raw": False})
    for t in topic.get("wiki", [])[:3]:
        out += wiki_page_images(t, 8)
    for sc in sources:
        if sc["type"] == "official" and sc.get("url"):
            u = g.og_image(sc["url"])
            if u and u.startswith("http"):
                out.append({"url": u, "credit": sc["short"], "free": False, "w": 0, "raw": True})
    seen = set()
    for q in ([post["photo_query"]] + [topic["name"]])[:2]:
        try:
            arts = create_post.bing_articles(q, limit=8)
        except Exception:
            arts = []
        for art in arts[:6]:
            site = art["site"]
            if site in seen:
                continue
            seen.add(site)
            u = g.og_image(art["url"])
            if u and u.startswith("http"):
                out.append({"url": u, "credit": site, "free": False, "w": 0, "raw": True})
    for q in ([post["photo_query"]] + topic.get("photo", []))[:3]:
        out += bing_images(q, 8)
    names = [post["photo_query"]] + topic.get("photo", [])[:2] + [f"{topic['name']} photo"]
    for q in names[:4]:
        for hit in bing_pages(q, 6):
            if hit["site"] in seen or "wikipedia.org" in hit["site"] or any(x in hit["site"] for x in ("youtube.", "facebook.", "instagram.", "twitter.", "x.com")):
                continue
            seen.add(hit["site"])
            u = g.og_image(hit["url"])
            if u and u.startswith("http"):
                out.append({"url": u, "credit": hit["site"], "free": False, "w": 0, "raw": True})
            try:
                import carousel
                for iu in carousel.article_image_urls(hit["url"], carousel.page_html(hit["url"]), 4):
                    if iu != u and not re.search(r"(?i)logo|icon|avatar|sprite|banner|ads?[/_-]", iu):
                        out.append({"url": iu, "credit": hit["site"], "free": False, "w": 0, "raw": True})
            except Exception:
                pass
    return out


def pick_photo(topic: dict, post: dict, tmp: str, sources: list[dict] | None = None) -> tuple[Image.Image, str, bool]:
    """The STRONGEST photo (owner 2-3 Dec 2026: 'very strong photo, good quality, give the source'): free-licence candidates (Openverse, Commons) AND web photos
    (Wikipedia lead photo, source pages, news articles), >= 1100 px, sharp, then the AI picks the most striking one that really shows the thing.
    Returns (photo, credit, free_licence)."""
    import time
    if topic.get("photo_url"):   # the owner liked this exact picture (4 Dec 2026): used as it is, credited
        fixed = download_image(topic["photo_url"], 0, True)
        if fixed is not None and min(fixed.size) >= 600:
            print(f"  photo: fixed picture {fixed.size} | {topic.get('photo_credit', 'internet')}")
            return fixed, topic.get("photo_credit", "internet"), False
    queries = [post["photo_query"]] + topic.get("photo", [])
    cands = [{**c, "free": True} for c in openverse_images(queries[:3])[:8]] + [{**c, "raw": True, "free": True} for c in R.commons_images(queries[:3])[:5] if max(c["w"], c["h"]) >= 1500]
    try:
        cands += web_photo_candidates(topic, post, sources or [])
    except Exception as e:
        print(f"  ! web photo search failed: {str(e)[:100]}")
    cands.sort(key=lambda c: "wikimedia.org" in c["url"])   # sites that don't throttle first, Wikimedia (slow, 1.4 s apart) last
    photos, meta = [], []
    deadline = time.time() + 200   # hard limit for the whole download step (a throttled site must never hold the Reel for long)
    for c in cands[:40]:
        if time.time() > deadline:
            print("  photo downloads: time limit reached")
            break
        im = download_image(c["url"], c.get("w", 0), c.get("raw", False))
        if "wikimedia.org" in c["url"]:
            time.sleep(1.4)   # Wikimedia throttles quick repeats
        if im is None or max(im.size) < 1100 or min(im.size) < 650:
            continue
        sharp = R.photo_sharpness(im)
        if sharp < 28:
            continue
        photos.append(im)
        meta.append({**c, "sharp": sharp})
        if len(photos) >= 10:
            break
    if not photos:
        raise RuntimeError("no sharp photo found")
    art = ("; for this topic a respectful classical painting, temple sculpture, manuscript page or a photo of the place / ritual is fine (a well-known artwork counts as the thing itself)"
           if topic["kind"] in ("myth", "kyun") else "")
    keep = R.look_at_photos(photos, f"{topic['name']}{art}: the STRONGEST, most striking and beautiful professional-quality photo of the thing itself (the tradition, object, plant, place, "
                            "manuscript or person), sharp, well lit, a clear subject in the CENTRE of the picture, no text, no logos or watermarks anywhere (also not small ones in a corner), no collage, nothing blurry or hazy. Prefer tall or square pictures. Prefer an Indian setting; do NOT keep a "
                            "picture that is AI-generated or looks AI-made (smooth plastic skin, extra fingers, odd faces, premium stock art), any picture with bare or revealing bodies, or anything disrespectful to a deity or a sacred figure; keep only a respectful traditional artwork, a real photo or a museum / temple image. Do NOT keep a "
                            "photo of another country's ritual or a different object (for example Tibetan prayer wheels, a foreign gym, a restaurant dish)", tmp)
    if not keep:
        raise RuntimeError("the AI found no photo that fits")
    idx = next(i for i, p in enumerate(photos) if p is keep[0])
    m = meta[idx]
    print(f"  photo: {m['w'] or keep[0].width}px sharp {m['sharp']:.0f} free={m['free']} | {m['credit']} | {m['url'][:80]}")
    return keep[0], m["credit"], bool(m["free"])


# ---------------------------------------------------------------- render

def font(size: int):
    return R.font("Poppins-Bold.ttf", size)


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        c = (cur + " " + w).strip()
        if d.textlength(c, font=f) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = c
    return lines + [cur]


def backdrop(photo: Image.Image) -> Image.Image:
    """A tall photo fills the screen. A wide / square photo (news photos are 16:9) is centre-cropped to 4:5 (this also removes the corner logos news sites
    put on their pictures) and shown big at the top on a darkened blurred copy of itself."""
    W, H = R.RW, R.RH
    if photo.width / photo.height < 0.8:   # tall photo: fill the screen
        k = max(W / photo.width, H / photo.height)
        im = photo.resize((int(photo.width * k) + 1, int(photo.height * k) + 1), Image.LANCZOS)
        x0, y0 = (im.width - W) // 2, int((im.height - H) * 0.35)
        return im.crop((x0, y0, x0 + W, y0 + H))
    k = max(W / photo.width, H / photo.height)
    bg = photo.resize((int(photo.width * k) + 1, int(photo.height * k) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(46))
    bg = Image.blend(bg, Image.new("RGB", (W, H), "#000000"), 0.35)
    ch = photo.height
    cw = min(photo.width, int(ch * 0.8))   # 4:5 window
    x0 = (photo.width - cw) // 2
    win = photo.crop((x0, 0, x0 + cw, ch)).resize((W, int(W * ch / cw)), Image.LANCZOS)
    bg.paste(win, (0, 40))
    return bg


def shade(im: Image.Image, a: int, grad_from: int | None = None, ramp: int = 380) -> Image.Image:
    """a = darkness 0-255: the whole picture (grad_from=None) or a panel growing from grad_from down (faces stay visible above it)."""
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if grad_from is None:
        d.rectangle((0, 0, im.width, im.height), fill=(0, 0, 0, a))
    else:
        for y in range(grad_from, im.height):
            d.line((0, y, im.width, y), fill=(0, 0, 0, int(a * min(1, (y - grad_from) / ramp))))
    return Image.alpha_composite(im.convert("RGBA"), ov)


def block_height(spec: list, maxw: int = 920, gap: float = 1.2) -> int:
    d = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    h = 0
    for text, size, _ in spec:
        h += int(size * gap) * len(wrap(d, text, font(size), maxw)) + int(size * 0.35)
    return h


def text_block(im: Image.Image, spec: list, y: int, maxw: int = 920, gap: float = 1.2) -> int:
    d = ImageDraw.Draw(im)
    for text, size, col in spec:
        f = font(size)
        for ln in wrap(d, text, f, maxw):
            w = d.textlength(ln, font=f)
            d.text(((R.RW - w) / 2, y), ln, font=f, fill=col, stroke_width=max(4, size // 10), stroke_fill=(0, 0, 0, 255))
            y += int(size * gap)
        y += int(size * 0.35)
    return y


def bottom_block(im: Image.Image, spec: list, bottom: int = 1660, top_min: int = 760) -> None:
    """Text anchored near the bottom (above Instagram's caption area); a long text grows upward, shrinking the font if it would cover the faces."""
    scale = 1.0
    while True:
        sp = [(t, max(30, int(sz * scale)), c) for t, sz, c in spec]
        h = block_height(sp)
        if bottom - h >= top_min or scale < 0.62:
            break
        scale -= 0.06
    text_block(im, sp, max(top_min, bottom - h))


def chip(im: Image.Image, text: str) -> None:
    d = ImageDraw.Draw(im)
    f = font(34)
    w = d.textlength(text, font=f)
    d.rounded_rectangle((56, 70, 56 + w + 48, 132), radius=16, fill=(255, 140, 40, 235))
    d.text((80, 80), text, font=f, fill=(20, 10, 0, 255))


def secs_for(*texts: str, lo: float = 3.6, hi: float = 16.0) -> float:
    """Reading time from the words on the frame (owner 2 Dec 2026: 'frames pass fast'; 4 Dec 2026: 'large text passes a little fast'): 2.4 s + 0.42 s a word
    (Hinglish in big letters is read slowly; the old 9.5 s ceiling cut long lines short)."""
    words = sum(len(t.split()) for t in texts)
    return max(lo, min(hi, 2.4 + 0.42 * words))


def render_reel(photo: Image.Image, post: dict, kind: str, credit: str, source_names: str, out: str) -> list[Image.Image]:
    WH, YE, OR, GR = (255, 255, 255, 255), (255, 214, 0, 255), (255, 140, 40, 255), (200, 200, 200, 255)
    base = backdrop(photo)
    handle = R.CONFIG["handle"]
    screens = []
    s = shade(base, 240, 700, 420)   # 1 hook
    chip(s, "SANATAN VIGYAN")
    bottom_block(s, [(post["hook"].upper(), 128, WH)] + ([(post["hook_sub"], 58, YE)] if post["hook_sub"] else []), bottom=1660, top_min=900)
    screens.append((s, secs_for(post["hook"], post["hook_sub"], lo=3.6, hi=6.0)))
    CHIPS = {"shastra": "SHASTRA KEHTE HAIN", "parampara": "PARAMPARA", "kaaran": "KAARAN", "material": "DHAATU AUR BANAAVAT", "vigyan": "VIGYAN", "study": "STUDY MEIN", "matlab": "MATLAB"}
    for sc in post["scenes"]:   # one confident line per screen, like the short the owner liked (4 Dec 2026)
        s = shade(base, 235, 620, 360)
        chip(s, CHIPS.get(sc["label"], "SANATAN VIGYAN"))
        bottom_block(s, [(sc["text"], 72, YE if sc["label"] in ("vigyan", "study") else WH)], bottom=1680, top_min=760)
        screens.append((s, max(3.6, min(9.0, 2.2 + 0.34 * len(sc["text"].split())))))
    s = shade(base, 225)   # 5 question + sources
    y = text_block(s, [(post["question"], 74, WH)], 560)
    text_block(s, [(f"Follow {handle}", 54, OR)], y + 50)
    d = ImageDraw.Draw(s)
    f = R.font("Poppins-SemiBold.ttf", 26)
    small = []
    for t in (f"Sources: {source_names}", f"Photo: {credit}"):
        small += wrap(d, t, f, 940)
    y = 1860 - 40 * len(small) - 60
    for ln in small:
        w = d.textlength(ln, font=f)
        d.text(((R.RW - w) / 2, y), ln, font=f, fill=GR)
        y += 40
    screens.append((s, 3.4))
    cf = R.font("Poppins-SemiBold.ttf", 25)
    for k, (img, dur) in enumerate(screens[:-1]):   # the source at the bottom of EVERY frame (owner 3 Dec 2026)
        dd = ImageDraw.Draw(img)
        lines = wrap(dd, f"Source: {source_names}  ·  Photo: {credit}", cf, 960)[:2]   # owner 4 Dec 2026: the source credit sits at the bottom of the photo, not in the lines
        y0 = 1822 - 32 * (len(lines) - 1)
        for ln in lines:
            dd.text(((R.RW - dd.textlength(ln, font=cf)) / 2, y0), ln, font=cf, fill=(215, 215, 215, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
            y0 += 32
    enc, last = R.Encoder(out), None
    W, H = R.RW, R.RH
    for img, dur in screens:
        n = max(1, int(dur * R.FPS))
        img = img.convert("RGB")
        for i in range(n):
            z = 1.0 + 0.04 * i / max(n - 1, 1)
            cw, ch = W / z, H / z
            x0, y0 = (W - cw) / 2, (H - ch) * 0.3
            last = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
            enc.add(last)
    R.add_follow(enc, last)
    enc.close()
    return [s[0].convert("RGB") for s in screens]


# ---------------------------------------------------------------- the Reel

def make(state: dict, feed: list, today: str, tmp: str) -> None:
    import generate as g
    import proofread
    import status
    errors = []
    R.SERIES_KIND = "sanatan"   # the end card and the caption's follow line name THIS series, not 'aaj ke Bhagwan'
    topics = pick_topics(state, 3)
    if os.environ.get("SANATAN_TOPIC", "").strip() == "" and os.environ.get("SANATAN_DISCOVER", "1") != "0":
        try:
            found = discover_topic(state)
            if found:
                print(f"  sanatan: runtime topic search found: {found['name']} ({found['kind']})")
                state["sanatan_found"] = (state.get("sanatan_found", []) + [found["name"]])[-80:]
                topics = [found] + topics[:2]
        except Exception as e:
            if type(e).__name__ == "ClaudeLimit":
                raise
            print(f"  ! sanatan topic search failed ({str(e)[:100]}): the list is used")
    for topic in topics:
        try:
            status.step(f"Sanatan Vigyan: {topic['name']}: reading sources", 2)
            sources = gather(topic)
            if not sources or (topic["kind"] == "ritual" and not any(s["type"] in ("study", "official") for s in sources)):
                raise RuntimeError("no research / official source found")
            print(f"  sanatan: {topic['name']}: {len(sources)} sources: " + " | ".join(s["short"] for s in sources))
            status.step("Writing from the sources + fact-check", 3)
            post = write_post(topic, sources)
            status.step("Finding a free photo", 4)
            photo, credit, free = pick_photo(topic, post, tmp, sources)
            used = [s for s in sources if s["id"] in {sc["src"] for sc in post["scenes"]} and s.get("type") != "tradition"]
            names = ", ".join(dict.fromkeys(s["short"] for s in used))
            out = os.path.join(tmp, "sanatan.mp4")
            status.step("Making the video + proofreading", 5)

            def caption_of(d):
                p = d["post"]
                tags = " ".join(t if t.startswith("#") else f"#{t}" for t in p["hashtags"][:5])
                kw = f"\n\n({', '.join(p['keywords'][:10])})" if len(p["keywords"]) >= 3 else ""
                return (f"{p['caption'].strip()}\n\nSources: {names}\nPhoto: {credit}\n\nFollow {R.CONFIG['handle']} for daily Sanatan Vigyan\n\n{tags}{kw}")

            keep = {k: v for k, v in post.items() if k not in ("photo_query",)}
            frames, data, proof = proofread.run(
                lambda d: render_reel(photo, d["post"], topic["kind"], credit, names, out), {"post": keep}, caption_of,
                f"SOURCES (the only facts allowed):\n{sources_text(sources)}", strict=True)
            p = data["post"]
            if not free:   # not a free licence: the owner checks the rights before posting (owner 3 Dec 2026)
                proof = {**proof, "state": "check", "issues": [f"⚠️ Photo from {credit} (licence not known): check that you may use it before posting."] + list(proof.get("issues") or [])}
            R.TAGS.update({"type": "devotional", "topic": "sanatan", "sanatan": topic["id"]})
            try:
                songs = R.devotional_songs(["Hanuman rap", "Ram Siya Ram", "Mangal Rang", "Shree Hanuman Chalisa"])[:4]
            except Exception:
                songs = []
            R.save_reel(feed, state, frames[0], out, f"reel_devotion-{today}", {
                "headline": R.printable(f"Sanatan Vigyan: {p['hook']}")[:140], "tag": "🎬 REEL · 🔱 SANATAN VIGYAN",
                "caption": g.limit_hashtags(caption_of(data)), "source": names or "Wikipedia", "source_url": used[0]["url"] if used else "",
                "pin_comment": p.get("pin_comment", ""), "songs": [{k: s_[k] for k in ("title", "artist", "lang", "mood")} for s_ in songs], "proof": proof})
            state["sanatan_used"] = (state.get("sanatan_used", []) + [topic["id"]])[-60:]
            return
        except Exception as e:
            if type(e).__name__ in ("ClaudeLimit", "Unverified", "Private") and type(e).__name__ == "ClaudeLimit":
                raise
            errors.append(f"{topic['name']}: {str(e)[:160]}")
            print(f"  ! sanatan topic '{topic['name']}' failed: {str(e)[:220]}")
    raise RuntimeError("no Sanatan Vigyan topic worked: " + " || ".join(errors))
