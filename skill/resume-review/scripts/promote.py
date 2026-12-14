#!/usr/bin/env python3
"""promote.py: make a candidate-approved resume version the "final" copy. Run with python3 -I.

Usage:
  promote.py --docx <stem>-vN.docx [--pdf <stem>-vN.pdf] --final-stem <dir>/<stem>
             [--also-copy-to <dir>] --approved "<the candidate's approval, quoted>" [--dry-run]

What it does, in order (it stops at the first problem and changes nothing):
  1. Checks the approval text is present: only the candidate approves a version, after seeing the
     rendered pages. The quote is recorded.
  2. Refuses if Word has the source or a final file open (a "~$" lock file AND Word reports the
     document open). A lock file with Word not running, or the document not open, is reported as stale
     and ignored; lock files are never deleted.
  3. If --pdf is given, checks it is newer than the docx (a PDF older than its docx is stale).
  4. Before replacing <final-stem>.docx/.pdf, checks the current final is byte-identical to some
     versioned file in the same folder (<stem>-v*.docx/.pdf). If not, it is copied to
     <dir>/archive/<stem>-replaced-<UTC timestamp>.<ext> first, so nothing is ever lost.
  5. Copies the version to the final names (and to --also-copy-to, with the same archive rule), then
     verifies md5 hashes and appends a JSON line to <dir>/promotions.jsonl.
Exit codes: 0 ok, 2 bad arguments, 3 file open in Word, 4 stale PDF, 5 copy/verify failed.
"""
import argparse, datetime, hashlib, json, pathlib, shutil, subprocess, sys


def md5(p):
    return hashlib.md5(pathlib.Path(p).read_bytes()).hexdigest()


def word_lock(path):
    """Word's owner file: '~$' + name, with the first 1-2 characters of long names dropped."""
    p = pathlib.Path(path)
    for k in (0, 1, 2):
        cand = p.parent / ("~$" + p.name[k:])
        if cand.exists():
            return cand
    return None


def word_has_open(name):
    try:
        r = subprocess.run(["osascript", "-e",
                            'tell application "System Events" to (name of processes) contains "Microsoft Word"'],
                           capture_output=True, text=True, timeout=20)
        if r.stdout.strip() != "true":
            return False
        r = subprocess.run(["osascript", "-e", 'tell application "Microsoft Word" to get name of documents'],
                           capture_output=True, text=True, timeout=30)
        return name in [x.strip() for x in r.stdout.split(",")]
    except Exception:
        return None  # unknown


def check_open(path, notes):
    lock = word_lock(path)
    if not lock:
        return
    state = word_has_open(pathlib.Path(path).name)
    if state is False:
        notes.append(f"stale Word lock file ignored (Word does not have it open): {lock.name}")
        return
    sys.exit(print(f"ABORT: {path} is open in Word (lock {lock.name}). Close it in Word, then rerun.",
                   file=sys.stderr) or 3)


def safe_replace(src, dst, stem_dir, stem, notes, dry):
    dst = pathlib.Path(dst)
    if dst.exists():
        versions = {md5(v) for v in stem_dir.glob(f"{stem}-v*{dst.suffix}")}
        if md5(dst) not in versions:
            arch = stem_dir / "archive"
            ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            keep = arch / f"{dst.stem}-replaced-{ts}{dst.suffix}"
            notes.append(f"current {dst.name} matched no versioned file: archived to {keep}")
            if not dry:
                arch.mkdir(exist_ok=True)
                shutil.copy2(dst, keep)
    if not dry:
        shutil.copy2(src, dst)
        if md5(src) != md5(dst):
            sys.exit(print(f"ERROR: copy verify failed for {dst}", file=sys.stderr) or 5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", required=True)
    ap.add_argument("--pdf")
    ap.add_argument("--final-stem", required=True, help="<dir>/<stem>, without extension")
    ap.add_argument("--also-copy-to", action="append", default=[])
    ap.add_argument("--approved", required=True, help="the candidate's approval, quoted")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if len(a.approved.strip()) < 2:
        sys.exit(print("ERROR: --approved must quote the candidate's approval", file=sys.stderr) or 2)
    src = {".docx": pathlib.Path(a.docx)}
    if a.pdf:
        src[".pdf"] = pathlib.Path(a.pdf)
    for p in src.values():
        if not p.is_file():
            sys.exit(print(f"ERROR: no such file {p}", file=sys.stderr) or 2)
    final = pathlib.Path(a.final_stem)
    stem_dir, stem = final.parent, final.name
    notes = []
    for ext, p in src.items():
        check_open(p, notes)
        check_open(final.with_suffix(ext), notes)
    if a.pdf and src[".pdf"].stat().st_mtime < src[".docx"].stat().st_mtime:
        sys.exit(print("ABORT: the PDF is older than the docx (stale export). Re-export it first.",
                       file=sys.stderr) or 4)
    copies = []
    for ext, p in src.items():
        dst = final.with_suffix(ext)
        safe_replace(p, dst, stem_dir, stem, notes, a.dry_run)
        copies.append(str(dst))
        for extra in a.also_copy_to:
            d = pathlib.Path(extra) / dst.name
            if d.exists() and md5(d) != md5(p):
                vers = {md5(v) for v in stem_dir.glob(f"{stem}-v*{ext}")}
                if md5(d) not in vers:
                    keep = pathlib.Path(extra) / "archive" / f"{d.stem}-replaced-" \
                        f"{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}{ext}"
                    notes.append(f"{d} matched no versioned file: archived to {keep}")
                    if not a.dry_run:
                        keep.parent.mkdir(exist_ok=True)
                        shutil.copy2(d, keep)
            if not a.dry_run:
                shutil.copy2(p, d)
            copies.append(str(d))
    rec = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "source": {e: str(p) for e, p in src.items()}, "md5": {e: md5(p) for e, p in src.items()},
           "copies": copies, "approved": a.approved, "notes": notes, "dry_run": a.dry_run}
    if not a.dry_run:
        with open(stem_dir / "promotions.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
