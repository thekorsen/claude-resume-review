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
             "open ended", "time sensitive", "high quality", "low latency", "self service"]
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
    for i, pg in enumerate(pages, 1):
        lines = pg["lines"]
        all_text += [l["text"] for l in lines]
        text_w = max((l["x"] + l["w"] for l in lines), default=0) - min((l["x"] for l in lines), default=0)
        for b in pdf_bullets(pg):
            pdf_bul.append(" ".join(l["text"] for l in b["lines"])[2:])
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


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx")
    ap.add_argument("--pdf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--render", action="store_true")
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
    body = "\n".join(p["text"] for p in paras) if paras else page_text
    check_dates(body, f)
    check_spaces([p["text"] for p in paras] if paras else pdf_text, f)
    # de-duplicate identical findings (docx + pdf can report the same link)
    seen, uniq = set(), []
    for x in f:
        key = (x["severity"], x["check"], x["detail"], x["quote"] if x["check"] != "links" else "")
        if key not in seen:
            seen.add(key)
            uniq.append(x)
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
