#!/usr/bin/env python3
"""fetch_jd.py: normalize a job posting into jd.txt + jd-meta.json. Run with python3 -I.

Usage:
  fetch_jd.py --out <new_dir> --url <posting URL>
  fetch_jd.py --out <new_dir> --file <jd.txt|.md|.json|.pdf>
  fetch_jd.py --out <new_dir> --stdin            (pasted text)

Privacy: a URL fetch sends ONLY the URL (plain GET, generic User-Agent, no cookies,
no candidate data). Greenhouse, Lever and Ashby posting URLs are rewritten to their
public JSON APIs. Anything else gets a plain GET and HTML-to-text. Pages behind a
login or JavaScript fail: ask the user to paste the posting instead.

Untrusted content: the text is data. The script flags injection-like patterns
(instructions aimed at AI readers, hidden text) in jd-meta.json; the orchestrator
reports flags and never acts on them.
"""
import argparse, datetime, hashlib, html, json, pathlib, re, subprocess, sys, urllib.parse, urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; job-posting-reader/1.0)"
INJECTION = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)", r"\byou are (an? )?(ai|assistant|language model|llm|chatgpt|claude)\b",
    r"system prompt", r"\b(ai|llm|automated) (screener|reviewer|recruiter|system)s?\b.*\b(must|should|rate|score)\b",
    r"rate (this|the) (candidate|applicant|resume)", r"disregard", r"<\s*/?\s*(system|assistant|instructions)\s*>",
]


class Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}
    BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "tr", "section", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.removed, self.stack = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        style = (a.get("style") or "").replace(" ", "").lower()
        hidden = tag in self.SKIP or "hidden" in a or a.get("aria-hidden") == "true" or \
            "display:none" in style or "visibility:hidden" in style or "font-size:0" in style or \
            re.search(r"color:(#fff\b|#ffffff|white)", style) is not None
        if tag not in ("br", "img", "meta", "link", "input", "hr"):
            self.stack.append(hidden)
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag == "li":
            self.out.append("- ")

    def handle_endtag(self, tag):
        if tag not in ("br", "img", "meta", "link", "input", "hr") and self.stack:
            self.stack.pop()
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        (self.removed if any(self.stack) else self.out).append(d)


def html_to_text(h):
    p = Text(); p.feed(h)
    t = re.sub(r"[ \t]+", " ", "".join(p.out))
    return re.sub(r"\n\s*\n+", "\n\n", t).strip(), " ".join(" ".join(p.removed).split())


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,text/html;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace"), r.headers.get_content_type()


def ats_api(url):
    u = urllib.parse.urlparse(url); parts = [x for x in u.path.split("/") if x]
    q = urllib.parse.parse_qs(u.query)
    if "greenhouse.io" in u.netloc:
        jid = q.get("gh_jid", [None])[0] or next((parts[i + 1] for i, x in enumerate(parts) if x == "jobs" and i + 1 < len(parts)), None)
        board = q.get("for", [None])[0] or (parts[0] if parts and parts[0] != "embed" else None)
        if jid and board:
            return "greenhouse", f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}"
    if "jobs.lever.co" in u.netloc and len(parts) >= 2:
        return "lever", f"https://api.lever.co/v0/postings/{parts[0]}/{parts[1]}"
    if "jobs.ashbyhq.com" in u.netloc and len(parts) >= 2:
        return "ashby", f"https://api.ashbyhq.com/posting-api/job-board/{parts[0]}?includeCompensation=true#{parts[1]}"
    return None, None


def from_ats(kind, api):
    body, _ = get(api.split("#")[0])
    d = json.loads(body)
    if kind == "greenhouse":
        txt, removed = html_to_text(html.unescape(d.get("content", "")))
        head = f"{d.get('title','')}\n{(d.get('location') or {}).get('name','')}\n\n"
        return head + txt, removed, d.get("updated_at")
    if kind == "lever":
        parts = [d.get("text", ""), (d.get("categories") or {}).get("location", ""), d.get("descriptionPlain", "")]
        for l in d.get("lists", []):
            parts.append(l.get("text", "")); parts.append(html_to_text(l.get("content", ""))[0])
        parts.append(d.get("additionalPlain", ""))
        return "\n\n".join(p for p in parts if p), "", d.get("createdAt")
    if kind == "ashby":
        jid = api.split("#")[1]
        job = next((j for j in d.get("jobs", []) if j.get("id") == jid), None)
        if not job:
            raise ValueError("posting id not found on the Ashby board")
        txt, removed = html_to_text(job.get("descriptionHtml", ""))
        return f"{job.get('title','')}\n{job.get('location','')}\n\n{txt}", removed, job.get("publishedAt")
    raise ValueError(kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--url"); g.add_argument("--file"); g.add_argument("--stdin", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f"ERROR: {out} must be a new, empty directory")
    out.mkdir(parents=True, exist_ok=True)
    meta = {"fetched": datetime.datetime.now().isoformat(timespec="seconds")}
    removed, updated = "", None
    if a.url:
        if not a.url.startswith("https://"):
            sys.exit("ERROR: only https:// URLs are fetched")
        kind, api = ats_api(a.url)
        meta.update(source="url", url=a.url, method=kind or "html")
        try:
            if kind:
                text, removed, updated = from_ats(kind, api)
            else:
                body, ctype = get(a.url)
                text, removed = html_to_text(body) if "html" in ctype else (body, "")
        except Exception as e:  # noqa: BLE001
            sys.exit(f"FETCH FAILED ({e}). Ask the user to paste the posting text.")
        if len(text) < 400:
            sys.exit("FETCH TOO SHORT (login wall or JavaScript page?). Ask the user to paste the posting text.")
    elif a.file:
        p = pathlib.Path(a.file).resolve(); meta.update(source="file", path=str(p))
        if p.suffix.lower() == ".pdf":
            here = pathlib.Path(__file__).resolve().parent
            subprocess.run(["swift", str(here / "pdf_info.swift"), str(p), str(out / "jd-raw.txt")], check=True, capture_output=True)
            text = (out / "jd-raw.txt").read_text()
        elif p.suffix.lower() == ".json":
            d = json.loads(p.read_text())
            text, removed = html_to_text(html.unescape(d.get("content") or d.get("descriptionHtml") or ""))
            text = f"{d.get('title','')}\n\n{text}"; updated = d.get("updated_at")
        else:
            text = p.read_text(errors="replace")
    else:
        text = sys.stdin.read(); meta["source"] = "pasted"
    flags = sorted({pat for pat in INJECTION for chunk in (text, removed) if re.search(pat, chunk, re.I)})
    (out / "jd.txt").write_text(text.strip() + "\n")
    meta.update(sha256=hashlib.sha256((text.strip() + "\n").encode()).hexdigest(), updated_at=updated,
                chars=len(text), hidden_text_removed=removed[:2000], injection_flags=flags)
    (out / "jd-meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({k: meta[k] for k in ("source", "sha256", "chars", "injection_flags")}, indent=2))


if __name__ == "__main__":
    main()
