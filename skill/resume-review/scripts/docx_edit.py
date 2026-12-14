#!/usr/bin/env python3
"""docx_edit.py: apply a reviewed list of text edits to a .docx (the master file) and write a NEW .docx.
Run with python3 -I. Formatting is kept: paragraph properties, the first run's character properties,
hyperlinks, numbering and every other part of the package are left as they are.

Usage:
  docx_edit.py dump <in.docx>                         paragraphs as JSON lines (index, bullet, text)
  docx_edit.py apply <in.docx> <spec.json> <out.docx> apply the ops; refuses to overwrite <out.docx>
  docx_edit.py diff <a.docx> <b.docx>                 changed / added / removed paragraphs (JSON)

Spec: {"ops": [ {...}, ... ]}, applied in order. Every "match" is a substring of ONE paragraph's
visible text (plain text: write "&", not "&amp;"); zero or several matches is an error and nothing
is written.
  {"op": "replace_text",      "match": "<para marker>", "old": "<exact text>", "new": "<text>"}
      Replace text inside the paragraph, keeping runs and hyperlinks. "old" may span runs (the new
      text takes the formatting of the run where "old" starts). Omit "match" if "old" is unique.
  {"op": "replace_paragraph", "match": "...", "text": "<new full text>"}
      Rewrite the whole paragraph as one run (first run's formatting). Refused if the paragraph holds
      a hyperlink, unless "drop_links": true; use replace_text there.
  {"op": "delete_paragraph",  "match": "..."}
  {"op": "insert_after",      "match": "...", "text": "...", "like": "<marker of a paragraph to copy
      formatting from; default: the matched one>"}
  {"op": "move",              "match": ["...", "..."], "after": "..."}  (or "before": "...")
      Move the listed paragraphs, in the order given, next to the anchor paragraph.
Exit codes: 0 ok, 2 bad arguments or spec, 3 a match failed (nothing written), 4 output exists.
"""
import html, json, pathlib, re, sys, zipfile

P_RE = re.compile(r"<w:p(?=[ >])(?:(?!<w:p[ >]).)*?</w:p>", re.S)
T_RE = re.compile(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)")


def unesc(s):
    return html.unescape(s)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def ptext(p):
    return "".join(unesc(m.group(2)) for m in T_RE.finditer(p))


def is_bullet(p):
    return "<w:numPr>" in p


def paragraphs(doc):
    return [m.group(0) for m in P_RE.finditer(doc)]


class MatchError(Exception):
    pass


def one(doc, marker, what="match"):
    hits = [p for p in paragraphs(doc) if marker in ptext(p)]
    if len(hits) != 1:
        raise MatchError(f"{what} {marker!r}: {len(hits)} paragraphs contain it (need exactly 1)")
    return hits[0]


def first_rpr(p):
    m = re.search(r"<w:r(?: [^>]*)?>\s*(<w:rPr>.*?</w:rPr>)", p, re.S)
    return m.group(1) if m else ""


def ppr(p):
    m = re.search(r"<w:pPr>.*?</w:pPr>", p, re.S)
    return m.group(0) if m else ""


def open_tag(p):
    return p[:p.index(">") + 1]


def build_para(like, text):
    return f'{open_tag(like)}{ppr(like)}<w:r>{first_rpr(like)}<w:t xml:space="preserve">{esc(text)}</w:t></w:r></w:p>'


def replace_text(doc, op):
    old, new = op["old"], op["new"]
    p = one(doc, op.get("match") or old)
    full = ptext(p)
    if full.count(old) != 1:
        raise MatchError(f"old text {old!r} occurs {full.count(old)} times in the paragraph (need 1)")
    start = full.index(old)
    end = start + len(old)
    pieces, pos, out, last = [], 0, [], 0
    for m in T_RE.finditer(p):
        t = unesc(m.group(2))
        pieces.append((m, pos, pos + len(t), t))
        pos += len(t)
    for m, a, b, t in pieces:
        out.append(p[last:m.start()])
        if b <= start or a >= end:
            nt = t
        else:
            keep_l = t[:max(0, start - a)] if a <= start else ""
            keep_r = t[end - a:] if b >= end else ""
            nt = keep_l + (new if a <= start < b or (a == start == b) else "") + keep_r
        tag = m.group(1)
        if nt != nt.strip() and "xml:space" not in tag:
            tag = tag[:-1] + ' xml:space="preserve">'
        out.append(tag + esc(nt) + m.group(3))
        last = m.end()
    out.append(p[last:])
    newp = "".join(out)
    if ptext(newp) != full[:start] + new + full[end:]:
        raise MatchError(f"replace_text produced unexpected text for {old!r}")
    return doc.replace(p, newp, 1)


def apply_op(doc, op):
    kind = op.get("op")
    if kind == "replace_text":
        return replace_text(doc, op)
    if kind == "replace_paragraph":
        p = one(doc, op["match"])
        if "<w:hyperlink" in p and not op.get("drop_links"):
            raise MatchError(f"paragraph {op['match']!r} holds a hyperlink; use replace_text (or drop_links)")
        return doc.replace(p, build_para(p, op["text"]), 1)
    if kind == "delete_paragraph":
        return doc.replace(one(doc, op["match"]), "", 1)
    if kind == "insert_after":
        p = one(doc, op["match"])
        like = one(doc, op["like"], "like") if op.get("like") else p
        return doc.replace(p, p + build_para(like, op["text"]), 1)
    if kind == "move":
        marks = op["match"] if isinstance(op["match"], list) else [op["match"]]
        moved = [one(doc, m) for m in marks]
        for p in moved:
            doc = doc.replace(p, "", 1)
        block = "".join(moved)
        if op.get("after"):
            a = one(doc, op["after"], "after")
            return doc.replace(a, a + block, 1)
        if op.get("before"):
            a = one(doc, op["before"], "before")
            return doc.replace(a, block + a, 1)
        raise MatchError("move needs 'after' or 'before'")
    raise MatchError(f"unknown op {kind!r}")


def read_doc(path):
    with zipfile.ZipFile(path) as z:
        return z.read("word/document.xml").decode("utf-8")


def dump(path):
    for i, p in enumerate(paragraphs(read_doc(path))):
        t = ptext(p)
        if t.strip():
            print(json.dumps({"i": i, "bullet": is_bullet(p), "link": "<w:hyperlink" in p, "text": t},
                             ensure_ascii=False))


def diff(a, b):
    import difflib
    ta = [ptext(p) for p in paragraphs(read_doc(a)) if ptext(p).strip()]
    tb = [ptext(p) for p in paragraphs(read_doc(b)) if ptext(p).strip()]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ta, b=tb, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        olds, news = ta[i1:i2], tb[j1:j2]
        for k in range(max(len(olds), len(news))):
            o = olds[k] if k < len(olds) else None
            n = news[k] if k < len(news) else None
            out.append({"change": "changed" if o and n else "removed" if o else "added", "before": o, "after": n})
    print(json.dumps({"changes": out, "count": len(out)}, indent=1, ensure_ascii=False))


def apply(src, spec_path, dst):
    dst = pathlib.Path(dst)
    if dst.exists():
        sys.exit(print(f"ABORT: {dst} exists; never overwrite. Choose the next -vN name.", file=sys.stderr) or 4)
    try:
        spec = json.loads(pathlib.Path(spec_path).read_text())
        ops = spec["ops"]
    except Exception as e:
        print(f"ERROR: bad spec: {e}", file=sys.stderr)
        sys.exit(2)
    doc = read_doc(src)
    log = []
    try:
        for n, op in enumerate(ops, 1):
            before = doc
            doc = apply_op(doc, op)
            if doc == before:
                raise MatchError(f"op {n} changed nothing")
            log.append({"op": n, "kind": op["op"], "ok": True})
    except (MatchError, KeyError) as e:
        print(json.dumps({"ok": False, "failed_op": len(log) + 1, "error": str(e)}), file=sys.stderr)
        sys.exit(3)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = doc.encode("utf-8") if item.filename == "word/document.xml" else zin.read(item.filename)
            zout.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)
    print(json.dumps({"ok": True, "out": str(dst), "applied": log}))


def main():
    a = sys.argv[1:]
    if a[:1] == ["dump"] and len(a) == 2:
        dump(a[1])
    elif a[:1] == ["diff"] and len(a) == 3:
        diff(a[1], a[2])
    elif a[:1] == ["apply"] and len(a) == 4:
        apply(a[1], a[2], a[3])
    else:
        print(__doc__, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
