#!/usr/bin/env python3
"""render.py: turn the candidate's resume into the review's frozen inputs.

Usage (run with python3 -I; run serially, never from inside an agent):
  render.py --out <review_dir> [--docx X.docx] [--pdf X.pdf] [--submitted pdf|docx]

Writes into <review_dir> (must be new or empty):
  review.pdf           the PDF the layout is judged from (a COPY; the user's PDF is never modified)
  pages/page-N.png     one image per page (1275x1650)
  ats-text.txt         text for the ATS parse (docx: textutil; pdf only: PDF text layer)
  pdf-text.txt         the reviewed PDF's text layer
  manifest.json        hashes, tier, producer, page count, warnings, known_artifacts (tier L)

Rules (see references/rendering.md):
  docx only  -> LibreOffice export with the docx's own fonts (tier L, default, unattended),
                or Word export with --engine word (tier W). Text from textutil.
  pdf only   -> the PDF is the submitted truth for layout (tier P).
  both       -> PDF for layout, docx for ATS text; the docx is ALSO rendered through
                Word so page counts can be compared; any page-count or text mismatch
                is a warning in manifest.json.
Exit codes: 0 ok, 3 Word refused (unsaved edits open), 4/5/6 Word export errors, 7 LibreOffice missing, 8 LibreOffice failed, 2 usage.
"""
import argparse, difflib, hashlib, json, os, pathlib, re, shutil, subprocess, sys, datetime

HERE = pathlib.Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def pdf_info(pdf, text_out=None):
    cmd = ["swift", str(HERE / "pdf_info.swift"), str(pdf)] + ([str(text_out)] if text_out else [])
    return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)


def pages(pdf, outdir):
    outdir.mkdir(exist_ok=True)
    subprocess.run(["swift", str(HERE / "pdf_pages.swift"), str(pdf), str(outdir)], check=True, capture_output=True)
    return sorted(str(p) for p in outdir.glob("page-*.png"))


def word_export(docx, out_pdf):
    r = subprocess.run(["zsh", str(HERE / "word_pdf.sh"), str(docx), str(out_pdf)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        sys.exit(r.returncode if r.returncode in (3, 4, 5, 6) else 5)
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip().startswith("WARN")]


def lo_export(docx, out_pdf):
    r = subprocess.run([sys.executable, "-I", str(HERE / "lo_export.py"), str(docx), str(out_pdf)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        sys.exit(r.returncode if r.returncode in (4, 7, 8) else 8)
    fonts = json.loads(r.stdout.strip().splitlines()[-1])
    warns = []
    if fonts["substituted"]:
        warns.append("FONT SUBSTITUTION: LibreOffice could not use " + ", ".join(fonts["missing_font_files"] + fonts["not_embedded"])
                     + ". Pagination is unreliable: tier X unless rendered with --engine word.")
    return fonts, warns


def export(docx, out_pdf, engine):
    """Returns (tier, warnings, fonts-or-None)."""
    if engine == "word":
        return "W", word_export(docx, out_pdf), None
    fonts, warns = lo_export(docx, out_pdf)
    return ("X" if fonts["substituted"] else "L"), warns, fonts


def bottom_margin_in(docx):
    import zipfile
    x = zipfile.ZipFile(docx).read("word/document.xml").decode("utf8", "ignore")
    m = re.findall(r'<w:pgMar[^>]*w:bottom="(\d+)"', x)
    return int(m[-1]) / 1440.0 if m else 1.0


def has_para_borders(docx):
    import zipfile
    return "<w:pBdr" in zipfile.ZipFile(docx).read("word/document.xml").decode("utf8", "ignore")


def fit_check(pdf, docx):
    """How much room is left on the last page. LibreOffice vs Word calibration: <= 0.05 in."""
    ink = json.loads(subprocess.run(["swift", str(HERE / "ink_bottom.swift"), str(pdf)], check=True,
                                    capture_output=True, text=True).stdout)
    free = ink["page_height_in"] - bottom_margin_in(docx) - ink["last_ink_from_top_in"]
    return {"pages": ink["pages"], "free_space_last_page_in": round(free, 2), "approx_free_lines": round(free / 0.2, 1)}


def docx_text(docx, out_txt):
    subprocess.run(["textutil", "-convert", "txt", "-output", str(out_txt), str(docx)], check=True, capture_output=True)


def words(t):
    return re.findall(r"[A-Za-z0-9%$+.#/-]+", t.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--docx")
    ap.add_argument("--pdf")
    ap.add_argument("--submitted", choices=["pdf", "docx"], help="which file the candidate will submit")
    ap.add_argument("--engine", choices=["lo", "word"], default="lo",
                    help="docx renderer: lo = headless LibreOffice (default, unattended); word = Microsoft Word (final check)")
    a = ap.parse_args()
    if not (a.docx or a.pdf):
        ap.error("give --docx and/or --pdf")
    out = pathlib.Path(a.out).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f"ERROR: {out} is not empty; every review gets a new folder")
    out.mkdir(parents=True, exist_ok=True)
    docx = pathlib.Path(a.docx).resolve() if a.docx else None
    pdf = pathlib.Path(a.pdf).resolve() if a.pdf else None
    for p in (docx, pdf):
        if p and not p.is_file():
            sys.exit(f"ERROR: no such file {p}")
    warnings, review_pdf = [], out / "review.pdf"
    m = {"date": datetime.datetime.now().isoformat(timespec="seconds"),
         "inputs": {}, "warnings": warnings}

    if docx:
        m["inputs"]["docx"] = {"path": str(docx), "sha256": sha(docx)}
        docx_text(docx, out / "ats-text.txt")
        m["ats_text_source"] = "docx (textutil)"
    if pdf:
        m["inputs"]["pdf"] = {"path": str(pdf), "sha256": sha(pdf)}
        shutil.copy2(pdf, review_pdf)  # copy; never touch the user's file
        m["layout_source"] = "supplied pdf"
        submitted = a.submitted or "pdf"
        m["tier"] = "P" if submitted == "pdf" else "X"
        if submitted != "pdf":
            warnings.append("The supplied PDF is not the file that will be submitted: layout findings are unverified (tier X).")
        if docx:  # both: render the docx too, to compare
            _, w2, _ = export(docx, out / "docx-render.pdf", a.engine)
            warnings.extend(w2)
            di = pdf_info(out / "docx-render.pdf", out / "docx-render-text.txt")
            m["docx_render"] = {"pages": di["pages"], "sha256": sha(out / "docx-render.pdf")}
    else:
        tier, w2, fonts = export(docx, review_pdf, a.engine)
        warnings.extend(w2)
        m["layout_source"] = ("Word export of the docx" if a.engine == "word"
                              else "LibreOffice export of the docx (calibrated against Word)")
        m["tier"] = tier
        if fonts:
            m["fonts"] = fonts
        if tier == "L" and has_para_borders(docx):
            m["known_artifacts"] = ["Tier L does not draw paragraph bottom borders (w:pBdr), such as thin rules "
                                    "under section headings, that Word draws. Their absence is a renderer artifact, "
                                    "not a defect; use --engine word if rule lines matter."]
        fc = fit_check(review_pdf, docx)
        m["fit"] = fc
        if a.engine == "lo" and fc["pages"] >= 1 and fc["free_space_last_page_in"] < 0.25:
            warnings.append(f"NEAR PAGE EDGE: only {fc['free_space_last_page_in']} in free on the last page. Within "
                            "LibreOffice-vs-Word tolerance; confirm the page count with --engine word before submitting.")

    info = pdf_info(review_pdf, out / "pdf-text.txt")
    m["review_pdf"] = {"sha256": sha(review_pdf), "pages": info["pages"],
                       "producer": info["producer"], "creator": info["creator"]}
    m["pages"] = [os.path.relpath(p, out) for p in pages(review_pdf, out / "pages")]
    if not docx:
        shutil.copy2(out / "pdf-text.txt", out / "ats-text.txt")
        m["ats_text_source"] = "pdf text layer"

    if docx and pdf:
        if m["docx_render"]["pages"] != info["pages"]:
            warnings.append(f"PAGE COUNT MISMATCH: supplied PDF has {info['pages']} page(s), "
                            f"the docx renders as {m['docx_render']['pages']}. They are not the same document state.")
    if docx:
        # text agreement between the docx (ATS text) and the PDF the reader sees
        a_w, b_w = words((out / "ats-text.txt").read_text(errors="ignore")), words((out / "pdf-text.txt").read_text(errors="ignore"))
        ratio = difflib.SequenceMatcher(None, a_w, b_w, autojunk=False).ratio()
        only_docx = sorted(set(a_w) - set(b_w))[:40]
        only_pdf = sorted(set(b_w) - set(a_w))[:40]
        m["text_agreement"] = {"ratio": round(ratio, 4), "only_in_docx": only_docx, "only_in_pdf": only_pdf}
        if pdf and ratio < 0.97:
            warnings.append(f"TEXT MISMATCH: docx text and supplied PDF text agree only {ratio:.1%}. "
                            "Check that both are the same version. Words only in docx: " + ", ".join(only_docx[:12]))
        if only_docx and ratio >= 0.97:
            warnings.append("Words present in the docx text but not in the PDF text layer (possible hidden text "
                            "or extraction noise): " + ", ".join(only_docx[:12]))
    (out / "manifest.json").write_text(json.dumps(m, indent=2))
    print(json.dumps({"tier": m["tier"], "pages": info["pages"], "producer": info["producer"],
                      "warnings": warnings}, indent=2))


if __name__ == "__main__":
    main()
