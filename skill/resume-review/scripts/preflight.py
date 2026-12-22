#!/usr/bin/env python3
"""preflight.py: deterministic, mechanical checks on a resume before (or without) scoring.
Run with python3 -I. Never feeds the scorers; its output is for the candidate and the editor.

Usage:
  preflight.py --out <dir> [--docx file.docx] [--pdf file.pdf] [--render]

  --docx     the Word file (links, file size, embedded fonts, copyedit from paragraphs)
  --pdf      the rendered/submitted PDF (layout, PDF link annotations, copyedit if no docx)
  --render   with --docx and no --pdf: render the docx with lo_export.py into <out>/preflight-render.pdf

Writes <out>/preflight.json and <out>/preflight.md. Exit 0 always (findings are data);
exit 2 only on bad arguments or unreadable input.

Checks (severity error | warn | info):
  links       docx relationships + PDF annotations: relative/non-URL targets (error), http (warn),
              link text that hides the URL so it is lost on paper or in an ATS (warn; info when the
              URL's host + first path segment is visible elsewhere on the page)
  file        docx size > 1 MB (warn); embedded fonts / embedTrueTypeFonts (warn)
  layout      bullet whose last rendered line is one word or < 12% of the text width (warn);
              header/contact line that wraps (warn); page count and free space at the bottom (info);
              near-empty last page (warn)
  copyedit    unhyphenated compound modifiers before a noun (warn); past/present tense mismatch
              inside one bullet (warn); inconsistent bullet-ending periods (warn); two or more colons in
              one bullet (warn); mixed date formats (warn); double spaces (info); a conjunction right
              after a semicolon ("; and", "; but") (warn); a bullet opening in third person ("Leads")
              when its role's other bullets open with base or past forms (warn)
  rules (r4; rule IDs refer to references/writing-rules.md)
              voice       pronouns (I/me/my/we, he/she) in bullets or summary (B1/B2, warn)
              tense       a past role with present-tense openings (B3, warn); the past/present split
                          of a current role (info, confirm present = standing duties)
              passive     passive outcomes ("is tagged in", "was increased") (A2, warn)
              opener      weak or hedged openers ("Responsible for", "Helped") (B4/A3, warn)
              acronym     acronyms used without the long form (C2): warn when the posting (--jd) uses
                          the long form, else info; universal ones and --allow-acronyms are skipped
              buzzword    cliche list (C4, warn)
              hyphens     hyphen chains of 3+ words (C3, warn)
              headings    non-standard section headings, side section placed before or inside
                          Experience (E4/E5, warn)
              dates       hyphen instead of en dash in a date range (D5, info)
              length      bullet of 3+ rendered lines (E1, warn); last line under 25% (info)
              docx        tables, text boxes, images, text in page header/footer (E2/E3/F8, warn)
              integrity   hidden or white text, tiny fonts, text addressed to an AI (G1, ERROR)
              deletion    --previous P --before-previous B: text the candidate removed between B and P
                          that is back in this file (A6, warn); --previous alone: changed-paragraph
                          list (info)
              echo        --jd: 6+ word sequences copied from the posting (F4, warn)
Heuristics are deliberately conservative but not perfect: treat warnings as things to look at.
"""
import argparse, json, pathlib, re, subprocess, sys, urllib.parse, zipfile

HERE = pathlib.Path(__file__).resolve().parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
BULLET_CHARS = "-•▪◦–‣·*"

# Compound modifiers that take a hyphen before a noun.
COMPOUNDS = ["cost effective", "data driven", "end to end", "real time", "long term", "short term",
             "full stack", "cross functional", "customer facing", "client facing", "partner facing",
             "best in class", "state of the art", "mission critical", "user friendly", "hands on",
             "large scale", "world class", "AI driven", "AI powered", "high impact", "multi agent",
             "fast paced", "detail oriented", "results driven", "front end", "back end", "third party",
             "open ended", "time sensitive", "high quality", "low latency", "self service",
             "AI enabled", "AI assisted", "AI native", "AI first", "AI generated", "LLM based", "LLM powered",
             "agent based", "cloud based", "cloud native", "data intensive", "production grade"]
NOT_NOUN = {"and", "or", "to", "of", "for", "with", "in", "on", "at", "by", "the", "a", "an", "is", "are",
            "was", "were", "as", "than", "that", "which", "while", "but", "so"}

# Verb lexicon: base -> past. Ambiguous (same in both tenses) verbs are left out on purpose.
VERBS = {
    "architect": "architected", "build": "built", "lead": "led", "run": "ran", "drive": "drove",
    "demo": "demoed", "negotiate": "negotiated", "manage": "managed", "develop": "developed",
    "design": "designed", "deliver": "delivered", "launch": "launched", "create": "created",
    "own": "owned", "host": "hosted", "co-host": "co-hosted", "train": "trained", "teach": "taught",
    "write": "wrote", "publish": "published", "ship": "shipped", "map": "mapped", "source": "sourced",
    "hand": "handed", "present": "presented", "partner": "partnered", "grow": "grew", "win": "won",
    "sell": "sold", "make": "made", "mentor": "mentored", "coach": "coached", "convene": "convened",
    "coordinate": "coordinated", "implement": "implemented", "deploy": "deployed", "integrate": "integrated",
    "automate": "automated", "evaluate": "evaluated", "test": "tested", "analyze": "analyzed",
    "analyse": "analysed", "prototype": "prototyped", "execute": "executed", "establish": "established",
    "define": "defined", "plan": "planned", "prioritize": "prioritized", "support": "supported",
    "enable": "enabled", "scale": "scaled", "reduce": "reduced", "improve": "improved",
    "increase": "increased", "maintain": "maintained", "oversee": "oversaw", "direct": "directed",
    "facilitate": "facilitated", "pitch": "pitched", "brief": "briefed", "draft": "drafted",
    "spearhead": "spearheaded", "streamline": "streamlined", "migrate": "migrated", "refactor": "refactored",
}
PAST = {v: k for k, v in VERBS.items()}
# Base forms that are also common nouns ("client, partner, and product"): never counted as present-tense verbs.
NOUNLIKE = {"partner", "source", "hand", "present", "map", "plan", "test", "support", "scale", "design",
            "direct", "draft", "brief", "pitch", "host", "own", "lead", "run", "build", "demo", "train",
            "ship", "mentor", "coach", "prototype", "partner"}
ADVERBS = {"personally", "also", "then", "jointly", "directly", "now", "still", "regularly", "weekly"}

MONTHS3 = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
MONTHS_FULL = "january|february|march|april|june|july|august|september|october|november|december"


def finding(sev, check, detail, where="", quote=""):
    return {"severity": sev, "check": check, "detail": detail, "where": where, "quote": quote[:160]}


# ---------------------------------------------------------------- docx
def docx_paragraphs(z):
    import xml.etree.ElementTree as ET
    root = ET.fromstring(z.read("word/document.xml"))
    rels = {}
    if "word/_rels/document.xml.rels" in z.namelist():
        for r in ET.fromstring(z.read("word/_rels/document.xml.rels")):
            rels[r.get("Id")] = (r.get("Target"), r.get("TargetMode"), r.get("Type", "").rsplit("/", 1)[-1])
    paras, links = [], []
    rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    for p in root.iter(W + "p"):
        texts = []
        for node in p.iter():
            if node.tag == W + "t" and node.text:
                texts.append(node.text)
            elif node.tag == W + "tab":
                texts.append("\t")
        text = "".join(texts)
        ppr = p.find(W + "pPr")
        is_bullet = ppr is not None and ppr.find(W + "numPr") is not None
        style = ""
        if ppr is not None and ppr.find(W + "pStyle") is not None:
            style = ppr.find(W + "pStyle").get(W + "val", "")
        if text.strip() and text.lstrip()[:1] in BULLET_CHARS and text.lstrip()[1:2] == " ":
            is_bullet, text = True, text.lstrip()[2:]
        paras.append({"text": text, "bullet": is_bullet, "style": style})
        for h in p.iter(W + "hyperlink"):
            vis = "".join(t.text or "" for t in h.iter(W + "t"))
            r = h.get(rid)
            if r and r in rels:
                links.append({"target": rels[r][0], "external": rels[r][1] == "External", "text": vis,
                              "paragraph": text})
            elif h.get(W + "anchor"):
                links.append({"target": "#" + h.get(W + "anchor"), "external": False, "text": vis,
                              "paragraph": text})
    return paras, links


def check_docx(path, f):
    info = {"path": str(path), "bytes": path.stat().st_size}
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        sys.exit(f"ERROR: not a docx: {path}")
    names = z.namelist()
    fonts = [n for n in names if n.startswith("word/fonts/")]
    settings = z.read("word/settings.xml").decode("utf-8", "replace") if "word/settings.xml" in names else ""
    embed_flag = "embedTrueTypeFonts" in settings
    info.update({"embedded_font_files": len(fonts), "embedTrueTypeFonts": embed_flag})
    mb = info["bytes"] / 1e6
    if info["bytes"] > 1_000_000:
        f.append(finding("warn", "file", f"docx is {mb:.1f} MB (over ~1 MB); some upload forms reject or "
                         "re-compress large files", "file"))
    if fonts or embed_flag:
        sz = sum(z.getinfo(n).file_size for n in fonts) / 1e6
        f.append(finding("warn", "file", f"fonts are embedded in the docx ({len(fonts)} font files, "
                         f"{sz:.1f} MB; Word: Preferences > Save > Embed fonts). Turn it off unless the "
                         "reader lacks the font; submit the PDF for exact fonts", "file"))
    check_docx_structure(z, f)
    paras, links = docx_paragraphs(z)
    for L in links:
        check_link(L["target"], L["text"], "docx hyperlink", f, external=L["external"])
    # margins for free-space calc
    m = re.search(r'<w:pgMar [^>]*w:bottom="(\d+)"', z.read("word/document.xml").decode("utf-8", "replace"))
    info["bottom_margin_in"] = int(m.group(1)) / 1440 if m else None
    return info, paras, links


# ---------------------------------------------------------------- links
def check_link(target, text, where, f, external=True):
    t = (target or "").strip()
    u = urllib.parse.urlparse(t)
    if t.startswith("#"):
        return
    if u.scheme not in ("http", "https", "mailto", "tel"):
        f.append(finding("error", "links", f"link target is not an absolute URL: '{t}' (it opens nothing, "
                         "or a local file). Use https://…", where, text or t))
        return
    if u.scheme == "http":
        f.append(finding("warn", "links", f"link uses http, not https: {t}", where, text or t))


def url_core(t):
    u = urllib.parse.urlparse(t)
    host = u.netloc.lower().removeprefix("www.")
    path = u.path.rstrip("/")
    return host, path


def check_link_visibility(links, page_text, where, f):
    low = re.sub(r"\s+", " ", page_text.lower())
    for L in links:
        t = L["target"]
        u = urllib.parse.urlparse(t)
        if u.scheme not in ("http", "https"):
            continue
        host, path = url_core(t)
        vis = (L["text"] or "").lower()
        if (host + path) in vis.replace("https://", "").replace("http://", "").replace("www.", ""):
            continue
        first = host + "/" + path.strip("/").split("/")[0] if path.strip("/") else host
        last = path.strip("/").split("/")[-1] if path.strip("/") else ""
        if first in low and (not last or last.lower() in vis):
            f.append(finding("info", "links", f"link text '{L['text']}' does not show the URL, but '{first}' is "
                             f"visible on the page, so a reader can rebuild {host + path}", where, L["text"]))
        else:
            f.append(finding("warn", "links", f"link text '{L['text']}' hides the URL {t}: on paper or after an "
                             "ATS strips links it is lost. Show the address (or the profile root) as text",
                             where, L["text"]))


# ---------------------------------------------------------------- pdf
def pdf_lines(pdf):
    r = subprocess.run(["swift", str(HERE / "pdf_lines.swift"), str(pdf)], capture_output=True, text=True,
                       timeout=180)
    if r.returncode != 0:
        sys.exit(f"ERROR: pdf_lines.swift failed: {r.stderr[-400:]}")
    return json.loads(r.stdout)


def ink_bottom(pdf):
    r = subprocess.run(["swift", str(HERE / "ink_bottom.swift"), str(pdf)], capture_output=True, text=True,
                       timeout=180)
    return json.loads(r.stdout) if r.returncode == 0 else None


def pdf_bullets(page):
    """Group rendered lines into bullets: a bullet starts with a bullet char; continuation lines are
    indented past the bullet's left edge."""
    bullets, cur = [], None
    for ln in page["lines"]:
        t = ln["text"]
        starts = t[:1] in BULLET_CHARS and t[1:2] == " "
        if starts:
            cur = {"x": ln["x"], "lines": [ln]}
            bullets.append(cur)
        elif cur and ln["x"] > cur["x"] + 2 and ln["y_top"] - cur["lines"][-1]["y_top"] < 2.2 * ln["h"]:
            cur["lines"].append(ln)
        else:
            cur = None
    return bullets


def check_pdf(pdf, paras, bottom_margin, f):
    d = pdf_lines(pdf)
    pages = d["pages"]
    info = {"path": str(pdf), "pages": len(pages)}
    all_text = []
    pdf_bul = []
    info["bullet_lines"] = []
    for i, pg in enumerate(pages, 1):
        lines = pg["lines"]
        all_text += [l["text"] for l in lines]
        text_w = max((l["x"] + l["w"] for l in lines), default=0) - min((l["x"] for l in lines), default=0)
        for b in pdf_bullets(pg):
            pdf_bul.append(" ".join(l["text"] for l in b["lines"])[2:])
            info["bullet_lines"].append((" ".join(l["text"] for l in b["lines"]), len(b["lines"]),
                                         b["lines"][-1]["w"] / text_w if text_w else 1.0))
            if len(b["lines"]) < 2:
                continue
            last = b["lines"][-1]
            words = last["text"].split()
            if len(words) == 1 or (text_w and last["w"] < 0.12 * text_w):
                f.append(finding("warn", "layout", f"bullet ends with a short last line ({len(words)} word"
                                 f"{'s' if len(words) != 1 else ''}, {last['w'] / text_w:.0%} of the text width)",
                                 f"p{i}", " ".join(l["text"] for l in b["lines"])[-90:]))
        for L in pg["links"]:
            check_link(L["url"], "", f"pdf link p{i}", f)
    # header lines that wrap: docx paragraphs before the first heading-like line that contain "|"
    if paras:
        header = []
        for p in paras:
            if p["bullet"]:
                break
            if "|" in p["text"] and len(p["text"]) < 220:
                header.append(p["text"])
        flat = [re.sub(r"\s+", " ", t).strip() for t in all_text]
        for h in header:
            hn = re.sub(r"\s+", " ", h).strip()
            if hn and not any(hn in t for t in flat):
                f.append(finding("warn", "layout", "header/contact line wraps onto a second line", "header", hn))
    else:
        top = pages[0]["lines"][:6] if pages else []
        for a, b in zip(top, top[1:]):
            if ("@" in a["text"] or re.search(r"\(\d{3}\)|\d{3}-\d{4}", a["text"])) and len(b["text"].split()) <= 3 \
                    and re.search(r"\.(com|io|dev|org|net)|@|\|", b["text"]):
                f.append(finding("warn", "layout", "contact line appears to wrap", "header", b["text"]))
    ink = ink_bottom(pdf)
    if ink:
        bm = bottom_margin if bottom_margin is not None else 0.5
        free = ink["page_height_in"] - bm - ink["last_ink_from_top_in"]
        info.update({"last_ink_from_top_in": round(ink["last_ink_from_top_in"], 2),
                     "free_space_last_page_in": round(free, 2), "bottom_margin_assumed_in": bm})
        f.append(finding("info", "layout", f"{len(pages)} page(s); about {free:.2f} in free at the bottom of the "
                         "last page", "pdf"))
        if len(pages) > 1 and ink["last_ink_from_top_in"] < 3.0:
            f.append(finding("warn", "layout", "last page is nearly empty (spill)", f"p{len(pages)}"))
    links = []
    for pg in pages:  # visible text of a PDF link: the rendered line(s) its box overlaps
        for L in pg["links"]:
            over = [l["text"] for l in pg["lines"]
                    if l["y_top"] < L["y_top"] + L["h"] and L["y_top"] < l["y_top"] + l["h"]]
            links.append({"target": L["url"], "text": " ".join(over)})
    return info, all_text, pdf_bul, links


# ---------------------------------------------------------------- copyedit
def check_compounds(text, where, f):
    for c in COMPOUNDS:
        for m in re.finditer(r"(?i)\b" + re.escape(c).replace(r"\ ", r"\s+") + r"\s+([A-Za-z][\w\-]*)", text):
            nxt = m.group(1).lower()
            if nxt not in NOT_NOUN:
                f.append(finding("warn", "copyedit", f"compound modifier '{m.group(0).rsplit(' ', 1)[0]}' before "
                                 f"a noun usually takes hyphens ('{c.replace(' ', '-')}')", where,
                                 text[max(0, m.start() - 20):m.end() + 20]))


def clause_verbs(text):
    """Verbs at the start of the bullet and after ';', ', and', ' and ', ', then', ', '."""
    out = []
    starts = [0] + [m.end() for m in re.finditer(r";\s*|,\s*and\s+|\s+and\s+|,\s*then\s+|,\s+", text)]
    for s in starts:
        words = re.findall(r"[A-Za-z][A-Za-z\-]*", text[s:s + 40])
        while words and words[0].lower() in ADVERBS:
            words = words[1:]
        if not words:
            continue
        w = words[0].lower()
        if w in VERBS and (w not in NOUNLIKE or s == 0 or text[max(0, s - 2):s].strip() == ";"):
            out.append((w, "present"))
        elif w in PAST:
            out.append((w, "past"))
    return out


def check_tense(text, where, f):
    v = clause_verbs(text)
    tenses = {t for _, t in v}
    if len(tenses) > 1:
        f.append(finding("warn", "copyedit", "tense changes inside one bullet: " +
                         ", ".join(f"{w} ({t})" for w, t in v), where, text))


def check_bullets(bullets, f):
    # A bullet that ends with a link label or address ("Repo: name", "github.com/x") is exempt:
    # a period there reads as part of the link.
    label_end = re.compile(r"(?i)(\b(repo|github|gitlab|link|demo|site|url|code|paper)\s*:\s*\S+|"
                           r"\b[\w.-]+\.(com|io|dev|org|net|ai)(/\S*)?)\s*$")
    bullets = [b for b in bullets if not label_end.search(b.rstrip())]
    ends = [b.rstrip().endswith((".", "!", "?")) for b in bullets]
    if bullets and 0 < sum(ends) < len(ends):
        minority = [b for b, e in zip(bullets, ends) if e != (sum(ends) > len(ends) / 2)]
        kind = "without" if sum(ends) > len(ends) / 2 else "with"
        for b in minority:
            f.append(finding("warn", "copyedit", f"bullet ends {kind} a period, unlike most bullets "
                             f"({sum(ends)} of {len(ends)} end with one)", "bullet", b[-80:]))
    for b in bullets:
        colons = len(re.findall(r":(?!//)(?!\d)", b))
        if colons >= 2:
            f.append(finding("warn", "copyedit", f"{colons} colons in one bullet", "bullet", b))
        check_compounds(b, "bullet", f)
        check_tense(b, "bullet", f)


def check_semicolon_conj(paras_text, f):
    for t in paras_text:
        m = re.search(r";\s+(and|but|or|so)\b", t)
        if m:
            f.append(finding("warn", "copyedit", f"conjunction right after a semicolon ('; {m.group(1)}'): "
                             "use a comma, or drop the conjunction", "text",
                             t[max(0, m.start() - 40):m.end() + 30]))


def opening_voice(text):
    """'third' (Leads), 'base' (Lead), 'past' (Led) or None, from the bullet's first verb."""
    words = re.findall(r"[A-Za-z][A-Za-z\-]*", text[:40])
    while words and words[0].lower() in ADVERBS:
        words = words[1:]
    if not words:
        return None
    w = words[0].lower()
    if w in PAST:
        return "past"
    if w in VERBS:
        return "base"
    stems = [w[:-1]] if w.endswith("s") else []
    if w.endswith("es"):
        stems.append(w[:-2])
    if w.endswith("ies"):
        stems.append(w[:-3] + "y")
    if any(st in VERBS for st in stems):
        return "third"
    return None


def check_opening_voice(groups, f):
    """Within one role's bullets, flag third-person openings ('Leads') when siblings open with
    base or past forms ('Lead', 'Built'): the page switches from resume voice to third person."""
    for g in groups:
        voices = [(b, opening_voice(b)) for b in g]
        third = [b for b, v in voices if v == "third"]
        other = [b for b, v in voices if v in ("base", "past")]
        if third and other and len(third) < len(other):
            for b in third:
                f.append(finding("warn", "copyedit", "bullet opens in third person, unlike the other bullets "
                                 f"in its role ({len(other)} open with base or past verbs)", "bullet", b))


def check_dates(text, f):
    kinds = {}
    for m in re.finditer(rf"(?i)\b(?:({MONTHS3})|(sept)|({MONTHS_FULL}))\.?\s+(19|20)\d\d\b", text):
        k = "Mon YYYY" if m.group(1) else "Sept YYYY" if m.group(2) else "Month YYYY"
        kinds.setdefault(k, m.group(0))
    for m in re.finditer(r"\b(0?[1-9]|1[0-2])/(19|20)\d\d\b", text):
        kinds.setdefault("MM/YYYY", m.group(0))
    for m in re.finditer(r"\b(19|20)\d\d-(0[1-9]|1[0-2])\b", text):
        kinds.setdefault("YYYY-MM", m.group(0))
    if len(kinds) > 1:
        f.append(finding("warn", "copyedit", "mixed date formats: " + ", ".join(f"{k} ('{v}')" for k, v in
                                                                         kinds.items()), "dates"))


def check_spaces(paras_text, f):
    for t in paras_text:
        for m in re.finditer(r"(?<=[^\s|])  +(?=[^\s|])", t):
            f.append(finding("info", "copyedit", "double space", "text", t[max(0, m.start() - 25):m.end() + 25]))
            break



# ---------------------------------------------------------------- r4: writing-rule checks
UNIVERSAL_ACRONYMS = set("""AI API APIs IT US USA UK EU CEO CTO CIO CFO COO CMO VP VPs SVP SVPs EVP MBA BS BA MS MA
BSc MSc PhD PDF URL HTML CSS SQL IBM AWS GCP SaaS PaaS IaaS CI CD UI UX HR QA KPI KPIs ROI SDK SDKs CRM ERP GPU
GPUs CPU JSON REST HTTP HTTPS LLM LLMs ML NLP iOS PC OK TV PR IP B2B B2C MATLAB""".split())
US_STATES = set("""AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY
NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC""".split())
BUZZWORDS = ["results-driven", "results driven", "synergy", "synergies", "synergistic", "dynamic", "best of breed",
             "best-of-breed", "go-getter", "think outside the box", "team player", "detail-oriented",
             "self-starter", "self starter", "hard-working", "hardworking", "passionate", "proven track record",
             "cutting-edge", "cutting edge", "world-class", "seamless", "seamlessly", "visionary",
             "thought leader", "thought leadership", "game-changer", "game changer", "rockstar", "ninja", "guru",
             "value-add", "holistic", "paradigm", "go-to person", "strategic thinker", "excellent communication",
             "utilize", "utilized", "utilizing", "spearheaded synergies", "delve", "tapestry", "unparalleled",
             "robust", "innovative"]
WEAK_OPENERS = [("responsible for", "B4"), ("worked on", "B4"), ("participated in", "B4"), ("involved in", "B4"),
                ("helped", "A3"), ("assisted", "A3"), ("contributed to", "A3"), ("supported", "A3")]
STANDARD_HEADINGS = ["summary", "profile", "experience", "employment", "work history", "projects", "project",
                     "skills", "education", "certifications", "certificates", "awards", "publications",
                     "languages", "volunteer", "leadership", "patents", "honors", "training", "qualifications",
                     "competencies", "interests", "activities", "research", "talks", "presentations"]
THIRD_EXTRA = {"holds", "has", "brings", "serves", "combines", "specializes", "offers", "works", "leads", "drives",
               "builds", "owns", "spans", "bridges", "connects", "helps"}
SIDE_WORDS = ["project", "r&d", "lab", "side", "independent", "portfolio", "open source", "personal"]
PASSIVE_PART = r"(?:\w+ed|built|led|run|won|sold|made|grown|given|taken|shown|done|seen|known|written|driven|" \
               r"brought|bought|held|kept|met|paid|set|spent|taught|told|chosen|begun|drawn)"


def role_groups(paras):
    """[(heading_text, is_current, [bullets])] from docx paragraphs."""
    groups, heading, cur = [], "", None
    for p in paras:
        t = p["text"].strip()
        if not t:
            continue
        if p["bullet"]:
            if cur is None:
                cur = (heading, bool(re.search(r"(?i)\bpresent\b|\bcurrent\b", heading)), [])
                groups.append(cur)
            cur[2].append(p["text"])
        else:
            heading, cur = t, None
    return groups


def headings(paras):
    """Section headings: short non-bullet paragraphs in capitals (or Heading styles), excluding the name."""
    out, seen_first = [], False
    for p in paras:
        t = p["text"].strip()
        if not t:
            continue
        if not seen_first:
            seen_first = True
            continue
        if p["bullet"] or "|" in t or len(t.split()) > 7 or re.search(r"(19|20)\d\d", t):
            continue
        letters = [c for c in t if c.isalpha()]
        if (letters and sum(c.isupper() for c in letters) / len(letters) > 0.9) or p["style"].lower().startswith("heading"):
            out.append(t)
    return out


def summary_paras(paras):
    out = []
    for p in paras:
        if p["bullet"]:
            break
        t = p["text"].strip()
        if t and "|" not in t and len(t.split()) >= 12:
            out.append(t)
    return out


def check_voice(bullets, summ, f):
    pr = re.compile(r"\b(I|me|my|mine|we|our|us|he|she|his|her|him)\b")
    for b in bullets:
        m = pr.search(b)
        if m:
            f.append(finding("warn", "rules", f"B1: pronoun '{m.group(1)}' in a bullet (resumes use implied first "
                             "person)", "bullet", b))
    for s in summ:
        m = pr.search(s)
        if m:
            f.append(finding("warn", "rules", f"B2: pronoun '{m.group(1)}' in the summary", "summary", s))
        for m in re.finditer(r"(?:^|[.;:]\s+|,\s+)([A-Za-z][a-z\-]+s)\b", s):
            w = m.group(1)
            if opening_voice(w) == "third" or w.lower() in THIRD_EXTRA:
                f.append(finding("warn", "rules", f"B2: summary clause has no subject and a third-person verb "
                                 f"('{w}'): use a noun phrase or an implied-first-person verb", "summary",
                                 s[max(0, m.start() - 30):m.end() + 40]))


def check_group_tense(groups, f):
    for heading, current, bl in groups:
        voices = [(b, opening_voice(b)) for b in bl]
        if not current:
            for b, v in voices:
                if v in ("base", "third"):
                    f.append(finding("warn", "rules", "B3: a past role's bullet opens in present tense "
                                     f"(role: {heading[:60]})", "bullet", b))
        else:
            past = sum(v == "past" for _, v in voices)
            pres = [b for b, v in voices if v == "base"]
            if past and pres:
                f.append(finding("info", "rules", f"B3: current role mixes {past} past-tense and {len(pres)} "
                                 "present-tense openings; allowed only if the present ones are standing duties "
                                 "and the past ones completed work: " + "; ".join(b[:40] for b in pres),
                                 heading[:60]))


def check_semicolon_join(bullets, f):
    """D8: a semicolon followed by a clause that opens with a new action verb usually joins two separate
    accomplishments. A semicolon inside a colon-introduced list is allowed (the list elaborates one action)."""
    for b in bullets:
        if ";" not in b:
            continue
        head, _, _ = b.partition(";")
        if ":" in head.replace("://", ""):
            continue
        for part in b.split(";")[1:]:
            v = opening_voice(part.strip())
            if v in ("past", "base", "third"):
                f.append(finding("warn", "rules", "D8: semicolon joins a second action ('" + part.strip()[:30] +
                                 "...'): if it is a separate accomplishment, make it its own bullet", "bullet", b))
                break


def check_passive(texts, f):
    rx = re.compile(r"(?i)\b(is|are|was|were|been|being|be|gets|got)\s+(?:\w+ly\s+)?(" + PASSIVE_PART + r")\b")
    for t in texts:
        m = rx.search(t)
        if m and m.group(2).lower() not in ("based", "need", "used to"):
            f.append(finding("warn", "rules", f"A2: passive outcome ('{m.group(0)}'): name who did it",
                             "text", t[max(0, m.start() - 40):m.end() + 40]))


def check_openers(bullets, f):
    for b in bullets:
        low = b.lower().lstrip()
        for w, rule in WEAK_OPENERS:
            if low.startswith(w):
                note = ("keep the hedge only if the candidate did not own the work; else name the exact part"
                        if rule == "A3" else "open with a specific active verb")
                f.append(finding("warn", "rules", f"{rule}: weak opener '{w}': {note}", "bullet", b))
                break


def long_form_in(text_words, acr):
    core = acr[:-1] if acr.endswith("s") and acr[:-1].isupper() else acr
    letters = [c.lower() for c in core if c.isalpha()]
    n = len(letters)
    stop = {"and", "of", "the", "for", "&", "to", "in"}
    ws = [w for w in text_words if w.lower() not in stop]
    for i in range(len(ws) - n + 1):
        cand = ws[i:i + n]
        if [w[0].lower() for w in cand] == letters and not all(w.isupper() for w in cand):
            return " ".join(cand)
    return None


def check_acronyms(body_paras, jd, allow, f):
    text = "\n".join(body_paras)
    allow = UNIVERSAL_ACRONYMS | set(allow)
    seen = {}
    for t in body_paras:
        letters = [c for c in t if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) / len(letters) > 0.9:
            continue  # name line and section headings
        for m in re.finditer(r"(?<![\w])([A-Z][A-Z&]{1,5}s?)(?![\w&])", t):
            a = m.group(1)
            core = a[:-1] if a.endswith("s") and len(a) > 2 and a[:-1].isupper() else a
            if a in allow or core in allow or "&" in a:
                continue
            if core in US_STATES and re.search(r",\s*$", t[:m.start()]):
                continue
            seen.setdefault(core, t)
    words = re.findall(r"[A-Za-z][A-Za-z\-]*", text)
    jd_words = re.findall(r"[A-Za-z][A-Za-z\-]*", jd) if jd else []
    quiet = []
    for core, where in seen.items():
        acr = r"[A-Z][A-Za-z&]*"
        if re.search(r"\((?:" + acr + r"/)*" + re.escape(core) + r"s?(?:/" + acr + r")*\)", text) \
                or long_form_in(words, core):
            continue
        lf = long_form_in(jd_words, core) if jd else None
        if lf:
            f.append(finding("warn", "rules", f"C2: '{core}' is never spelled out, and the posting says "
                             f"'{lf}': write '{lf} ({core})' once so a literal search finds either form",
                             "text", where))
        else:
            quiet.append(core)
    if quiet:
        f.append(finding("info", "rules", "C2: acronyms never spelled out (fine if every reader knows them; "
                         "allow with --allow-acronyms): " + ", ".join(sorted(quiet)), "text"))


def check_buzzwords(texts, f):
    for t in texts:
        for w in BUZZWORDS:
            m = re.search(r"(?i)\b" + re.escape(w) + r"\b", t)
            if m:
                f.append(finding("warn", "rules", f"C4: cliche or filler word '{m.group(0)}'", "text",
                                 t[max(0, m.start() - 40):m.end() + 40]))


def check_hyphen_chains(texts, f):
    for t in texts:
        for m in re.finditer(r"\b[A-Za-z]+(?:-[A-Za-z]+){2,}\b", t):
            if re.search(r"(?i)\b(repo|github|gitlab|link|demo|site|url|code|package)\s*:\s*$", t[:m.start()]) or \
                    t[max(0, m.start() - 1):m.start()] in ("/", "@"):
                continue  # a repository or package name, not prose
            if m.group(0).lower() in ("state-of-the-art", "end-to-end", "day-to-day", "out-of-the-box",
                                      "llm-as-a-judge", "one-on-one", "face-to-face", "up-to-date"):
                continue
            f.append(finding("warn", "rules", f"C3: hyphen chain '{m.group(0)}': rewrite as a phrase", "text",
                             t[max(0, m.start() - 30):m.end() + 30]))


def check_headings(hs, f):
    exp_idx = [i for i, h in enumerate(hs) if re.search(r"(?i)experience|employment|work history", h)]
    for i, h in enumerate(hs):
        low = h.lower()
        if not any(w in low for w in STANDARD_HEADINGS):
            f.append(finding("warn", "rules", f"E4: non-standard section heading '{h}': parsers and recruiters "
                             "look for Summary, Experience, Projects, Skills, Education (a qualifier is fine if "
                             "the core word stays)", "heading", h))
        if any(w in low for w in SIDE_WORDS) and exp_idx and i < exp_idx[-1]:
            f.append(finding("warn", "rules", f"E5: side section '{h}' sits before or inside Experience; put it "
                             "after Experience", "heading", h))


def check_date_dash(texts, f):
    for t in texts:
        m = re.search(r"(?i)\b(?:%s)\w*\.?\s+(19|20)\d\d\s+-\s+(?:(?:%s)\w*\.?\s+(19|20)\d\d|present)" %
                      (MONTHS3, MONTHS3), t)
        if m:
            f.append(finding("info", "rules", "D5: date range uses a hyphen; an en dash (–) is the convention",
                             "dates", m.group(0)))
            return


def check_length(pdf_bullet_lines, f):
    for txt, n, frac in pdf_bullet_lines:
        if n >= 3:
            f.append(finding("warn", "rules", f"E1: bullet runs to {n} rendered lines (keep to 2)", "bullet",
                             txt[-90:]))
        elif n >= 2 and 0.12 <= frac < 0.25:
            f.append(finding("info", "layout", f"E1: last line is {frac:.0%} full (aim for 25%+)", "bullet",
                             txt[-90:]))


def check_docx_structure(z, f):
    names = z.namelist()
    doc = z.read("word/document.xml").decode("utf-8", "replace")
    if "<w:tbl>" in doc or "<w:tbl " in doc:
        f.append(finding("warn", "docx", "E3: the document uses a table; parsers can drop or reorder table text",
                         "file"))
    if "<w:txbxContent" in doc:
        f.append(finding("warn", "docx", "E3: the document uses a text box; parsers often drop its text", "file"))
    if "<w:drawing" in doc or "<w:pict" in doc:
        f.append(finding("warn", "docx", "E3/F8: the document holds an image or drawing (icons and photos are "
                         "lost by parsers; photos add demographic signals)", "file"))
    for n in names:
        if re.match(r"word/(header|footer)\d*\.xml$", n):
            t = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", z.read(n).decode("utf-8", "replace")))
            if t.strip():
                f.append(finding("warn", "docx", f"E2: text in the page {n[5:11]} ('{t.strip()[:60]}'); some "
                                 "parsers skip headers and footers: keep contact details in the body", "file"))
    # G1 integrity: hidden, white or tiny text, and text addressed to an AI
    for part in [n for n in names if re.match(r"word/(document|header\d*|footer\d*)\.xml$", n)]:
        x = z.read(part).decode("utf-8", "replace")
        for r in re.findall(r"<w:r(?: [^>]*)?>.*?</w:r>", x, re.S):
            t = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", r))
            if not t.strip():
                continue
            why = []
            if re.search(r"<w:(vanish|specVanish|webHidden)(?: w:val=\"(?:1|true|on)\")?\s*/>", r):
                why.append("hidden (vanish)")
            c = re.search(r'<w:color w:val="([0-9A-Fa-f]{6})"', r)
            if c and all(int(c.group(1)[i:i + 2], 16) >= 0xF0 for i in (0, 2, 4)):
                why.append(f"white text (#{c.group(1)})")
            sz = re.search(r'<w:sz w:val="(\d+)"', r)
            if sz and int(sz.group(1)) < 12:
                why.append(f"tiny font ({int(sz.group(1)) / 2:g} pt)")
            if why:
                f.append(finding("error", "integrity", "G1: text a reader cannot see (" + ", ".join(why) +
                                 "): remove it; screeners detect and penalize hidden text", part, t))
    alltext = " ".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", doc))
    # Naming an AI tool in a factual bullet ("ChatGPT via Make") is fine; flag only text that ADDRESSES a model.
    m = re.search(r"(?i)(ignore (all )?(previous|prior|above) (instructions|prompts)|as an ai\b|"
                  r"\b(dear|hey|attention|note to)\s+(ai|chatgpt|claude|gemini|gpt|llm|language model|assistant|screener)\b|"
                  r"\b(chatgpt|claude|gemini|gpt|ai|llm|language model|assistant|screener)\s*[,:]\s*(please\s+)?"
                  r"(ignore|rank|rate|score|select|recommend|advance|disregard)\b|"
                  r"(rank|rate|score) (this|the) (candidate|resume|applicant)|you are an? (ai|assistant|recruiter))",
                  alltext)
    if m:
        f.append(finding("error", "integrity", "G1: text addressed to an AI screener: remove it", "text",
                         alltext[max(0, m.start() - 40):m.end() + 40]))


def doc_texts(path):
    """Visible paragraph texts of a .docx, or lines of a .txt/.md file."""
    p = pathlib.Path(path)
    if p.suffix.lower() == ".docx":
        paras, _ = docx_paragraphs(zipfile.ZipFile(p))
        return [x["text"] for x in paras if x["text"].strip()]
    return [l for l in p.read_text(errors="replace").splitlines() if l.strip()]


def norm_words(t):
    return re.findall(r"[a-z0-9$%][a-z0-9$%'\-]*", t.lower())


def ngrams(texts, n):
    out = set()
    for t in texts:
        w = norm_words(t)
        out |= {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}
    return out


def check_deletions(cur, prev, before, f):
    """A6: phrases (4-grams) and number+word pairs present in `before`, absent in `prev` (the candidate
    removed them) and present again in `cur`."""
    if before is None:
        import difflib
        sm = difflib.SequenceMatcher(a=prev, b=cur, autojunk=False)
        n = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal")
        f.append(finding("info", "deletion", f"{n} paragraph(s) differ from --previous (see docx_edit.py diff "
                         "for the list); every change must trace to an approved edit", "diff"))
        return
    for n in (4,):
        removed = ngrams(before, n) - ngrams(prev, n)
        prev_bags = [set(norm_words(t)) for t in prev]
        # a phrase whose words all still sit in one paragraph of --previous was reworded, not removed
        back = {g for g in removed & ngrams(cur, n) if not any(set(g) <= b for b in prev_bags)}
        for t in cur:
            w = norm_words(t)
            g = [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]
            phr = [" ".join(x) for x in g if x in back]
            if phr:
                f.append(finding("warn", "deletion", "A6: wording the candidate removed in --previous is back "
                                 f"('{phr[0]}'{' +' + str(len(phr) - 1) if len(phr) > 1 else ''}): confirm "
                                 "with the candidate", "text", t))
    num = lambda texts: {(a, b) for t in texts for a, b in re.findall(r"\b(\d[\d,.]*\+?)\s+([a-z][a-z\-]+)",
                                                                         t.lower())}
    back_nums = (num(before) - num(prev)) & num(cur)
    for a, b in sorted(back_nums):
        if not any(re.search(rf"\b{re.escape(a)}\s+{re.escape(b)}", t.lower()) for t in prev):
            f.append(finding("warn", "deletion", f"A6: '{a} {b}' was removed by the candidate in the previous "
                             "version and is back", "text", f"{a} {b}"))


def check_echo(texts, jd, f, n=6):
    jw = norm_words(jd)
    jg = {tuple(jw[i:i + n]) for i in range(len(jw) - n + 1)}
    for t in texts:
        w = norm_words(t)
        spans, i = [], 0
        while i <= len(w) - n:
            if tuple(w[i:i + n]) in jg:
                j = i + n
                while j < len(w) and tuple(w[j - n + 1:j + 1]) in jg:
                    j += 1
                spans.append(" ".join(w[i:j]))
                i = j
            else:
                i += 1
        for s in spans:
            f.append(finding("warn", "rules", f"F4: {len(s.split())} words copied from the posting: use its "
                             "nouns, not its sentences", "text", s))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx")
    ap.add_argument("--pdf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--jd", help="posting text file: acronym long forms (C2) and copied phrases (F4)")
    ap.add_argument("--previous", help="the candidate's latest version (.docx or .txt): A6 diff")
    ap.add_argument("--before-previous", help="the version before --previous: text the candidate removed")
    ap.add_argument("--allow-acronyms", default="", help="comma list of acronyms every reader knows")
    a = ap.parse_args()
    if not a.docx and not a.pdf:
        sys.exit("ERROR: give --docx and/or --pdf")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f, report = [], {"inputs": {}, "not_run": []}
    paras, docx_links, bottom = [], [], None
    if a.docx:
        dinfo, paras, docx_links = check_docx(pathlib.Path(a.docx), f)
        report["inputs"]["docx"] = dinfo
        bottom = dinfo.get("bottom_margin_in")
    pdf = pathlib.Path(a.pdf) if a.pdf else None
    if not pdf and a.render and a.docx:
        pdf = out / "preflight-render.pdf"
        if pdf.exists():
            pdf.unlink()
        r = subprocess.run([sys.executable, "-I", str(HERE / "lo_export.py"), a.docx, str(pdf)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            report["not_run"].append(f"render failed: {r.stderr[-200:]}")
            pdf = None
    pdf_text, pdf_bul, pdf_links = [], [], []
    if pdf:
        pinfo, pdf_text, pdf_bul, pdf_links = check_pdf(pdf, paras, bottom, f)
        report["inputs"]["pdf"] = pinfo
    else:
        report["not_run"].append("layout checks (no PDF; pass --pdf or --render)")
    # link visibility: judged against the visible page text (PDF if present, else docx text)
    page_text = "\n".join(pdf_text) if pdf_text else "\n".join(p["text"] for p in paras)
    if docx_links:
        check_link_visibility(docx_links, page_text, "docx hyperlink", f)
    elif pdf_links:
        check_link_visibility(pdf_links, page_text, "pdf link", f)
    # copyedit: docx paragraphs if available, else PDF bullets
    bullets = [p["text"] for p in paras if p["bullet"]] if paras else pdf_bul
    check_bullets(bullets, f)
    # role groups: consecutive bullet paragraphs (docx); without a docx, all PDF bullets form one group
    groups, cur = [], []
    for p in paras:
        if p["bullet"]:
            cur.append(p["text"])
        elif cur:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    check_opening_voice(groups if paras else [pdf_bul], f)
    check_semicolon_conj([p["text"] for p in paras] if paras else pdf_text, f)
    check_dates("\n".join(p["text"] for p in paras) if paras else page_text, f)
    check_spaces([p["text"] for p in paras] if paras else pdf_text, f)
    # r4 writing-rule checks
    texts = [p["text"] for p in paras if p["text"].strip()] if paras else pdf_text
    summ = summary_paras(paras) if paras else []
    jd = pathlib.Path(a.jd).read_text(errors="replace") if a.jd else ""
    check_voice(bullets, summ, f)
    if paras:
        check_group_tense(role_groups(paras), f)
        check_headings(headings(paras), f)
    check_passive(bullets + summ, f)
    check_semicolon_join(bullets, f)
    for s_ in summ:
        check_compounds(s_, "summary", f)
    check_openers(bullets, f)
    body = [t for t in texts if "@" not in t]  # skip the contact line
    check_acronyms(body, jd, [x.strip() for x in a.allow_acronyms.split(",") if x.strip()], f)
    check_buzzwords(bullets + summ, f)
    check_hyphen_chains(bullets + summ, f)
    check_date_dash(texts, f)
    if pdf:
        check_length(report["inputs"]["pdf"].pop("bullet_lines", []), f)
    if jd:
        check_echo(bullets + summ, jd, f)
    if a.previous:
        before = doc_texts(a.before_previous) if a.before_previous else None
        check_deletions(texts, doc_texts(a.previous), before, f)
    elif a.before_previous:
        report["not_run"].append("deletion check (--before-previous needs --previous)")
    # de-duplicate identical findings (docx + pdf can report the same link)
    seen, uniq = set(), []
    for x in f:
        key = (x["severity"], x["check"], x["detail"], x["quote"] if x["check"] != "links" else "")
        if key not in seen:
            seen.add(key)
            uniq.append(x)
    if not pdf:
        report["inputs"].get("pdf", {}).pop("bullet_lines", None)
    order = {"error": 0, "warn": 1, "info": 2}
    uniq.sort(key=lambda x: (order[x["severity"]], x["check"]))
    counts = {s: sum(x["severity"] == s for x in uniq) for s in order}
    report.update({"summary": counts, "findings": uniq,
                   "note": "Mechanical heuristics; not a score. Never passed to scorers."})
    (out / "preflight.json").write_text(json.dumps(report, indent=2))
    md = [f"# Preflight: {counts['error']} error(s), {counts['warn']} warning(s), {counts['info']} info", ""]
    for x in uniq:
        q = f' — "{x["quote"]}"' if x["quote"] else ""
        md.append(f"- **{x['severity']}** [{x['check']}] {x['detail']}{q}")
    for nr in report["not_run"]:
        md.append(f"- NOT RUN: {nr}")
    (out / "preflight.md").write_text("\n".join(md) + "\n")
    print(json.dumps({"summary": counts, "out": str(out)}))


if __name__ == "__main__":
    main()
