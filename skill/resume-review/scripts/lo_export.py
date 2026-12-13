#!/usr/bin/env python3
"""lo_export.py: unattended docx -> PDF through headless LibreOffice, with Word's fonts.

Usage: python3 -I lo_export.py <in.docx> <out.pdf>
Prints JSON: {"declared_fonts": [...], "embedded_fonts": [...], "missing": [...], "substituted": bool}
Exit codes: 0 ok (check "substituted"), 7 soffice not installed, 8 conversion failed, 4 output exists.

Why a private profile: LibreOffice on macOS does not see /System/Library/Fonts/Supplemental
(where Verdana, Georgia, etc. live), so it silently substitutes a serif font and the page
runs several lines short (it showed a known 2-page Word resume as 1 page). We copy the
declared font files into a private LibreOffice profile's user/fonts folder. Never touches
the user's own LibreOffice profile or system fonts.

Calibration (2026-12-12, 5 resumes vs Word for Mac exports, Verdana): page counts matched
5/5 (including a 2-page spill); last-line position differed by 2-7 px at 1650 px page
height (< 0.3 of a text line); line wraps identical on visual check.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, zipfile

PROFILE = pathlib.Path.home() / "Library" / "Caches" / "resume-review" / "lo-profile"
FONT_DIRS = [pathlib.Path("/System/Library/Fonts/Supplemental"), pathlib.Path("/System/Library/Fonts"),
             pathlib.Path("/Library/Fonts"), pathlib.Path.home() / "Library" / "Fonts"]
GENERIC = {"symbol", "wingdings", "times new roman", "courier", "courier new"}


def soffice():
    for c in [shutil.which("soffice"), "/opt/homebrew/bin/soffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"]:
        if c and os.path.exists(c):
            return c
    return None


def declared_fonts(docx):
    """Font families actually applied to runs (document body + styles), ignoring theme placeholders."""
    z = zipfile.ZipFile(docx)
    names = set()
    for part in ("word/document.xml", "word/styles.xml"):
        try:
            xml = z.read(part).decode("utf8", "ignore")
        except KeyError:
            continue
        if part == "word/styles.xml":
            # only the document defaults matter from styles; body runs carry explicit fonts
            m = re.search(r"<w:docDefaults>.*?</w:docDefaults>", xml, re.S)
            xml = m.group(0) if m else ""
        names.update(re.findall(r'w:ascii="([^"]+)"', xml))
        names.update(re.findall(r'w:hAnsi="([^"]+)"', xml))
    return sorted(n for n in names if n.lower() not in GENERIC)


def font_files(family):
    key = family.replace(" ", "").lower()
    hits = []
    for d in FONT_DIRS:
        if d.is_dir():
            for f in d.iterdir():
                if f.suffix.lower() in (".ttf", ".otf", ".ttc") and f.stem.replace(" ", "").lower().startswith(key):
                    hits.append(f)
    return hits


def embedded_fonts(pdf):
    data = pathlib.Path(pdf).read_bytes()
    return sorted({re.sub(rb"^[A-Z]{6}\+", b"", m).decode("latin1")
                   for m in re.findall(rb"/BaseFont\s*/([A-Za-z0-9+\-,_]+)", data)})


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: lo_export.py <in.docx> <out.pdf>")
    src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    if out.exists():
        print(f"ERROR: {out} exists; refusing to overwrite", file=sys.stderr); sys.exit(4)
    exe = soffice()
    if not exe:
        print("ERROR: LibreOffice not installed (brew install --cask libreoffice)", file=sys.stderr); sys.exit(7)
    fams = declared_fonts(src)
    fontdir = PROFILE / "user" / "fonts"
    fontdir.mkdir(parents=True, exist_ok=True)
    missing = []
    for fam in fams:
        files = font_files(fam)
        if not files:
            missing.append(fam)
        for f in files:
            if not (fontdir / f.name).exists():
                shutil.copyfile(f, fontdir / f.name)
    with tempfile.TemporaryDirectory() as td:
        tmp_src = pathlib.Path(td) / "resume.docx"   # neutral name; never convert in place
        shutil.copy2(src, tmp_src)
        r = subprocess.run([exe, f"-env:UserInstallation={PROFILE.as_uri()}", "--headless", "--norestore",
                            "--convert-to", "pdf", "--outdir", td, str(tmp_src)],
                           capture_output=True, text=True, timeout=180)
        produced = pathlib.Path(td) / "resume.pdf"
        if r.returncode != 0 or not produced.exists():
            print("ERROR: LibreOffice conversion failed: " + (r.stderr or r.stdout)[-500:], file=sys.stderr); sys.exit(8)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(produced), out)
    emb = embedded_fonts(out)
    emb_keys = {e.split("-")[0].split(",")[0].replace(" ", "").lower() for e in emb}
    not_embedded = [f for f in fams if f.replace(" ", "").lower() not in emb_keys]
    print(json.dumps({"declared_fonts": fams, "embedded_fonts": emb, "missing_font_files": missing,
                      "not_embedded": not_embedded, "substituted": bool(missing or not_embedded)}))


if __name__ == "__main__":
    main()
