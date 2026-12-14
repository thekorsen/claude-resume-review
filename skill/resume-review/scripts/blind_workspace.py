#!/usr/bin/env python3
"""blind_workspace.py: build the allow-listed, neutrally named workspaces that the
isolated agents read from. Run with python3 -I. Workspaces live under
<project>/.review-ws/<review id>/ and are the ONLY place isolation_guard.py lets
role-context-author, resume-scorer and blind-judge read.

Subcommands
  open    --id <review-id>                      create the review root, mark it ACTIVE
  author  --jd <jd.txt> [--lens <name|none>]   -> author/ (jd.txt, lens.md, role-context-template.md)
  scorers --render <review_dir> --role-context <file> [--lens <name|none>]
          [--reference-bank <dir>] --n 3 [--start 1] [--tag a]
                                               -> run-<tag><k>/ (candidate.pdf, pages/, candidate.txt,
                                                  role-context.md, rubric.md, benchmarks.md, lens.md,
                                                  reference-bank/ if given)
  judges  --pdf-x <file> --pdf-y <file> --jd <jd.txt> --n 3 --key-out <file outside .review-ws>
                                               -> judge-1..2n/ (posting.txt, A.pdf, B.pdf); order
                                                  randomized, both orders n times; key written only
                                                  to --key-out
  verify  --expect run-1,run-2,run-3          check guard.log: each named workspace was read by exactly
                                               one agent, through the hook (proves isolation was live)
  close                                        delete the active review's workspaces, clear ACTIVE

Nothing outside this allow-list is ever copied: no file names, version labels, constraints,
prior reviews, career inventory or answer keys. Every workspace gets a MANIFEST.json of
sha256 hashes (kept for the review manifest; agents do not need to read it).
"""
import argparse, hashlib, json, pathlib, random, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
PROJECT = HERE.parents[3]
ROOT = PROJECT / ".review-ws"
REF = SKILL / "references"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def active():
    try:
        rid = (ROOT / "ACTIVE").read_text().strip()
    except FileNotFoundError:
        sys.exit("ERROR: no active review; run `open` first")
    return ROOT / rid


def lens_file(name):
    if not name or name == "none":
        return None
    f = REF / "lenses" / f"{name}.md"
    if not f.is_file():
        sys.exit(f"ERROR: no released lens {name!r} in {f.parent}")
    return f


def put(ws, files):
    ws.mkdir(parents=True, exist_ok=False)
    man = {}
    for dest, src in files.items():
        d = ws / dest
        d.parent.mkdir(parents=True, exist_ok=True)
        if pathlib.Path(src).is_dir():
            shutil.copytree(src, d)
            for f in sorted(d.rglob("*")):
                if f.is_file():
                    man[str(f.relative_to(ws))] = sha(f)
        else:
            shutil.copy2(src, d)
            man[dest] = sha(d)
    (ws / "MANIFEST.json").write_text(json.dumps(man, indent=2))
    return man


def cmd_open(a):
    ROOT.mkdir(exist_ok=True)
    if (ROOT / "ACTIVE").exists() and not a.force:
        sys.exit(f"ERROR: review {(ROOT / 'ACTIVE').read_text().strip()} is still active; close it or pass --force")
    if "/" in a.id or a.id.startswith("."):
        sys.exit("ERROR: bad id")
    (ROOT / a.id).mkdir(exist_ok=False)
    (ROOT / "ACTIVE").write_text(a.id)
    print(ROOT / a.id)


def cmd_author(a):
    files = {"jd.txt": a.jd, "role-context-template.md": REF / "role-context-template.md"}
    lf = lens_file(a.lens)
    if lf:
        files["lens.md"] = lf
    ws = active() / "author"
    put(ws, files)
    print(ws)


def cmd_scorers(a):
    r = pathlib.Path(a.render).resolve()
    base = {"candidate.pdf": r / "review.pdf", "candidate.txt": r / "ats-text.txt",
            "role-context.md": a.role_context, "rubric.md": REF / "reviewer-rubric.md",
            "benchmarks.md": REF / "claim-benchmarks.md"}
    for png in sorted((r / "pages").glob("page-*.png")):
        base[f"pages/{png.name}"] = png
    lf = lens_file(a.lens)
    if lf:
        base["lens.md"] = lf
    man = r / "manifest.json"
    if man.is_file():  # render facts only: tier, warnings, fit, font substitution; no paths or names
        mj = json.loads(man.read_text())
        info = {"tier": mj.get("tier"), "pages": (mj.get("review_pdf") or {}).get("pages"),
                "renderer": "LibreOffice (calibrated against Word, release patch R5)" if mj.get("tier") == "L"
                            else mj.get("layout_source"),
                "font_substitution": (mj.get("fonts") or {}).get("substituted"),
                "free_space_last_page_in": (mj.get("fit") or {}).get("free_space_last_page_in"),
                "warnings": mj.get("warnings", []),
                "known_artifacts": mj.get("known_artifacts", []),
                # sha256 of what the scorer reads, so reports can quote them (scorers have Read only).
                "hashes": {k: sha(v) for k, v in base.items()
                           if k in ("candidate.pdf", "rubric.md", "role-context.md", "lens.md", "benchmarks.md")
                           and pathlib.Path(v).is_file()}}
        info_path = active() / "_render-info.json"
        info_path.parent.mkdir(parents=True, exist_ok=True)
        info_path.write_text(json.dumps(info, indent=2))
        base["render-info.json"] = info_path
    if a.reference_bank:
        rb = pathlib.Path(a.reference_bank).resolve()
        if not (rb / "README.md").is_file():
            sys.exit("ERROR: a reference bank needs a README.md (source, license, date, filters, n)")
        base["reference-bank"] = rb
    out = []
    for k in range(a.start, a.start + a.n):
        ws = active() / f"run-{a.tag}{k}"
        put(ws, base)
        out.append(str(ws))
    print("\n".join(out))


def cmd_judges(a):
    key_out = pathlib.Path(a.key_out).resolve()
    if ROOT in key_out.parents:
        sys.exit("ERROR: the judge key must not be written inside .review-ws")
    rng = random.SystemRandom()
    orders = ["xy"] * a.n + ["yx"] * a.n
    rng.shuffle(orders)
    key = {}
    for i, o in enumerate(orders, 1):
        first, second = (a.pdf_x, a.pdf_y) if o == "xy" else (a.pdf_y, a.pdf_x)
        put(active() / f"judge-{i}", {"posting.txt": a.jd, "A.pdf": first, "B.pdf": second})
        key[f"judge-{i}"] = {"A": "X" if o == "xy" else "Y", "B": "Y" if o == "xy" else "X"}
    key_out.write_text(json.dumps({"X": str(a.pdf_x), "Y": str(a.pdf_y), "judges": key}, indent=2))
    print("\n".join(str(active() / f"judge-{i}") for i in range(1, len(orders) + 1)))


def cmd_verify(a):
    rid = active().name
    seen, denied = {}, []
    try:
        lines = (ROOT / "guard.log").read_text().splitlines()
    except FileNotFoundError:
        lines = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if r.get("review") != rid:
            continue
        if r.get("decision") == "allow" and r.get("workspace"):
            seen.setdefault(r["workspace"], set()).add(r.get("agent_id", ""))
        elif r.get("decision") == "deny":
            denied.append({k: r.get(k) for k in ("role", "tool", "path", "reason")})
    res = {}
    for w in [x for x in a.expect.split(",") if x]:
        ids = seen.get(w, set())
        res[w] = "guarded" if len(ids) == 1 else ("NOT GUARDED (no hooked reads)" if not ids else f"SHARED by {len(ids)} agents")
    ok = all(v == "guarded" for v in res.values())
    print(json.dumps({"review": rid, "ok": ok, "workspaces": res, "denied_attempts": denied}, indent=2))
    sys.exit(0 if ok else 1)


def cmd_close(a):
    try:
        rid = (ROOT / "ACTIVE").read_text().strip()
    except FileNotFoundError:
        print("nothing active"); return
    if rid and "/" not in rid and not rid.startswith("."):
        shutil.rmtree(ROOT / rid, ignore_errors=True)
    (ROOT / "ACTIVE").unlink()
    print(f"closed {rid}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("open"); p.add_argument("--id", required=True); p.add_argument("--force", action="store_true")
    p = sp.add_parser("author"); p.add_argument("--jd", required=True); p.add_argument("--lens")
    p = sp.add_parser("scorers"); p.add_argument("--render", required=True); p.add_argument("--role-context", required=True)
    p.add_argument("--lens"); p.add_argument("--reference-bank"); p.add_argument("--n", type=int, default=3)
    p.add_argument("--start", type=int, default=1); p.add_argument("--tag", default="")
    p = sp.add_parser("judges"); p.add_argument("--pdf-x", required=True); p.add_argument("--pdf-y", required=True)
    p.add_argument("--jd", required=True); p.add_argument("--n", type=int, default=3); p.add_argument("--key-out", required=True)
    p = sp.add_parser("verify"); p.add_argument("--expect", required=True)
    sp.add_parser("close")
    a = ap.parse_args()
    {"open": cmd_open, "author": cmd_author, "scorers": cmd_scorers, "judges": cmd_judges, "verify": cmd_verify, "close": cmd_close}[a.cmd](a)


if __name__ == "__main__":
    main()
