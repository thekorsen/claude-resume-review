#!/usr/bin/env python3
"""ledger.py: Goodhart monitor (rubric §11.10, §12). Run with python3 -I.

  ledger.py add <ledger.csv> --review <review_dir> --mode full|compare|enrichment
            [--judge "<verdict>"] [--candidate "<approved|rejected|pending>"]
  ledger.py set-candidate <ledger.csv> --review <review_dir> --verdict "<text>"
  ledger.py check <ledger.csv>

`check` prints STOP warnings when (a) Coverage rose in two consecutive rows while Human
Read was flat or falling (within its noise floor), (b) the latest Coverage exceeds the
Human Read by more than 15, or (c) Coverage rose across versions while the candidate's
verdict got worse. The skill stops suggesting Coverage-aimed edits when any fires.
"""
import argparse, csv, json, pathlib, sys, datetime

FIELDS = ["date", "review", "resume_pdf_sha8", "mode", "n_runs", "human_read_median", "human_read_range",
          "coverage_median", "coverage_range", "forced_call", "final_band", "blind_judge", "candidate_verdict"]
HR_FLOOR = 8.0


def rows(p):
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def write(p, rs):
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rs)


def add(a):
    rd = pathlib.Path(a.review)
    agg = json.loads((rd / "aggregate.json").read_text()) if (rd / "aggregate.json").exists() else {}
    mf = rd / "render" / "manifest.json"
    if not mf.exists():
        mf = rd / "manifest.json"
    man = json.loads(mf.read_text()) if mf.exists() else {}
    p = pathlib.Path(a.ledger)
    p.parent.mkdir(parents=True, exist_ok=True)
    rs = rows(p)
    hr, cov = agg.get("human_read", {}), agg.get("coverage", {})
    rs.append({
        "date": datetime.date.today().isoformat(), "review": rd.name,
        "resume_pdf_sha8": man.get("review_pdf", {}).get("sha256", "")[:8], "mode": a.mode,
        "n_runs": agg.get("n_runs", ""), "human_read_median": hr.get("median", ""),
        "human_read_range": f"{hr.get('min','')}-{hr.get('max','')}" if hr else "",
        "coverage_median": cov.get("median", ""),
        "coverage_range": f"{cov.get('min','')}-{cov.get('max','')}" if cov else "",
        "forced_call": agg.get("forced_call", {}).get("majority", ""),
        "final_band": agg.get("final_band", {}).get("median", ""),
        "blind_judge": a.judge or "", "candidate_verdict": a.candidate or "pending"})
    write(p, rs)
    check(argparse.Namespace(ledger=a.ledger))


def set_candidate(a):
    p = pathlib.Path(a.ledger)
    rs = rows(p)
    hit = [r for r in rs if r["review"] == pathlib.Path(a.review).name]
    if not hit:
        sys.exit("no such review in ledger")
    hit[-1]["candidate_verdict"] = a.verdict
    write(p, rs)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def check(a):
    rs = [r for r in rows(pathlib.Path(a.ledger)) if r["mode"] == "full" and num(r["coverage_median"]) is not None]
    warn = []
    if len(rs) >= 3:
        c = [num(r["coverage_median"]) for r in rs[-3:]]
        h = [num(r["human_read_median"]) for r in rs[-3:]]
        if c[0] < c[1] < c[2] and h[2] <= h[0] + HR_FLOOR / 2:
            warn.append("STOP: Coverage rose two rounds running while Human Read was flat or falling: edits are fitting the rubric (§12.4).")
    if rs:
        last = rs[-1]
        if num(last["coverage_median"]) - num(last["human_read_median"]) > 15:
            warn.append("STOP Coverage edits: Coverage exceeds Human Read by more than 15 (gap alarm §12.5).")
    judged = [r for r in rs if r["candidate_verdict"] not in ("", "pending")]
    if len(judged) >= 2 and num(judged[-1]["coverage_median"]) > num(judged[0]["coverage_median"]) \
            and judged[-1]["candidate_verdict"].lower().startswith("reject") and judged[0]["candidate_verdict"].lower().startswith("approv"):
        warn.append("STOP: Coverage rose while the candidate's verdict fell. Revise the rubric, not the resume (§11.10).")
    print("\n".join(warn) if warn else "ledger check: no Goodhart warnings")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("add"); p.add_argument("ledger"); p.add_argument("--review", required=True)
    p.add_argument("--mode", required=True); p.add_argument("--judge"); p.add_argument("--candidate")
    p = sp.add_parser("set-candidate"); p.add_argument("ledger"); p.add_argument("--review", required=True); p.add_argument("--verdict", required=True)
    p = sp.add_parser("check"); p.add_argument("ledger")
    a = ap.parse_args()
    {"add": add, "set-candidate": set_candidate, "check": check}[a.cmd](a)


if __name__ == "__main__":
    main()
