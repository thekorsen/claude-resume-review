#!/usr/bin/env python3
"""aggregate.py: combine N scorer runs into medians, ranges, consensus findings and
the escalation decision. Run with python3 -I.

Usage: aggregate.py <runs_dir> [--hr-floor 8] [--cov-floor 1.5] [--out aggregate.json]

Each <runs_dir>/run-*.md is one scorer's full report ending with the fenced ```json
summary block defined in .claude/agents/resume-scorer.md. The LAST json block wins.

Defects. Scorers record controlled codes (DEFECT_CODES below). A free-text
`other:<label>` is a fallback; this script normalizes it to a code only when exactly
one conservative keyword rule matches (otherwise it stays as written). Every mapping
is listed in `normalized_labels` so the aggregator can audit it. Consensus = a code
recorded by at least 2 of 3 runs, or a majority of N.

Recurring mentions. A cheap phrase scan of each run's prose (not its JSON) for a few
codes. If at least 3 runs mention an element that did not reach defect consensus,
it is listed in `recurring_mentions`; the aggregator checks the quotes and reports it
as a finding ("recurring mention"), even if runs called it mild.

Escalate (add 2 runs, to N=5) only when N == 3 and either:
  - the forced calls split across Yes-side {Strong Yes, Yes} and No-side {No, Definitely Not}, or
  - the plausible range of scores could change the FINAL band. The range is the union of
    the run range and median ± floor, for Human Read and Coverage. The Human Read upper end
    is clipped to 60 when a consensus cap applies (a capped score cannot rise above 60).
    The final band (rubric 5.10: lower of the Human Read and Coverage bands, at most
    Possible if the majority forced call is No-side) is computed at the low and high ends;
    escalate only if they differ. Being merely "near" an edge is not enough.
Noise floors: Coverage 1.5 measured (dev set, 2026-12-12); Human Read 8 is a placeholder
until an A/A run measures it.
"""
import argparse, json, pathlib, re, statistics, sys
from collections import Counter

HR_EDGES = [50, 65, 80]          # Human Read band limits (rubric 5.10)
COV_EDGES = [40, 55, 70, 85]     # Coverage bands (rubric 5.7)
CAP_CEILING = 60                 # every Human Read cap sets 60
YES = {"strong yes", "yes"}
NO = {"no", "definitely not"}
BANDS = ["Unlikely / mismatch", "Long shot", "Possible / borderline", "Competitive", "Strong: interview likely"]

# Controlled vocabulary (kept in step with .claude/agents/resume-scorer.md).
DEFECT_CODES = [
    "hidden_current_role", "oversized_project", "page_spill", "style_break", "working_role_as_title",
    "mirrored_title", "vague_earlier_roles", "older_roles_disproportionate", "concurrent_roles_no_cue",
    "small_number_core_claim", "hiding_pattern", "hedged_core_job", "posting_shaped", "parse_risk",
    "hidden_text", "typo", "thin_current_role", "unattributed_outcome_claim", "date_format_inconsistency",
    "single_item_section", "posting_echo", "location_gate_unknown",
]

# Conservative normalizer for `other:` labels: (code, [regexes that must ALL match]).
# A label is mapped only if exactly one code matches.
NORMALIZE = [
    ("concurrent_roles_no_cue", [r"concurrent", r"cue|ambigu|present|heading"]),
    ("thin_current_role", [r"\bthin\b|no scope|without scope", r"role"]),
    ("unattributed_outcome_claim", [r"unattribut|attribution|credited with"]),
    ("date_format_inconsistency", [r"\bdates?\b", r"format|inconsisten|mixed"]),
    ("single_item_section", [r"\b(one|single|1)[ -]?(item|bullet|entry)\b", r"section"]),
    ("posting_echo", [r"\bechoe?s?\b"]),
    ("location_gate_unknown", [r"location"]),
    ("small_number_core_claim", [r"\bsmall\b", r"number|count|figure"]),
    ("hedged_core_job", [r"\bhedg"]),
    ("page_spill", [r"\bspill"]),
    ("typo", [r"\btypo"]),
]

# Prose phrases for the recurring-mention scan (specific on purpose; noisy codes omitted).
MENTIONS = {
    "single_item_section": r"(one|single)[- ](item|bullet|entry)\b[^.\n|]{0,40}section|section[^.\n|]{0,25}"
                           r"(holds|has|with|containing) (a single|one|only one) (item|bullet|entry)|"
                           r"own section, 1 bullet|single-item",
    "date_format_inconsistency": r"date[- ]format|inconsistent date|dates? (are |is )?inconsistent",
    "posting_echo": r"echo(es|ing)? (the )?(posting|jd|job description)|posting echo",
    "unattributed_outcome_claim": r"unattribut",
}


def last_json(text):
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not blocks:
        return None
    try:
        return json.loads(blocks[-1])
    except json.JSONDecodeError:
        return None


def prose(text):
    return re.sub(r"```json\s*\{.*?\}\s*```", "", text, flags=re.S)


def normalize(label):
    """Return a controlled code for a defect entry, or the entry unchanged."""
    s = str(label).strip()
    low = s.lower()
    if low in DEFECT_CODES:
        return low
    if not low.startswith("other:"):
        return s
    text = re.sub(r"[_\-]+", " ", low[6:])
    hits = [code for code, pats in NORMALIZE if all(re.search(p, text) for p in pats)]
    return hits[0] if len(hits) == 1 else s


def band_index(name):
    n = (name or "").lower()
    for i, b in enumerate(BANDS):
        if b.lower().split(":")[0].split(" /")[0] in n:
            return i
    return None


def hr_band(v):
    return 4 if v >= 80 else 3 if v >= 65 else 2 if v >= 50 else 1


def cov_band(v):
    return sum(v >= e for e in COV_EDGES)


def final_band(hr, cov, no_call):
    return min(hr_band(hr), cov_band(cov), 2 if no_call else 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs_dir")
    ap.add_argument("--hr-floor", type=float, default=8)
    ap.add_argument("--cov-floor", type=float, default=1.5)
    ap.add_argument("--out")
    a = ap.parse_args()
    runs, texts, bad = {}, {}, []
    for f in sorted(pathlib.Path(a.runs_dir).glob("run-*.md")):
        t = f.read_text()
        j = last_json(t)
        if j:
            runs[f.stem], texts[f.stem] = j, t
        else:
            bad.append(f.name)
    if not runs:
        sys.exit("ERROR: no parsable run summaries")
    n = len(runs)
    hr = [r["human_read"] for r in runs.values()]
    cov = [r["coverage"] for r in runs.values()]
    calls = [str(r.get("forced_call", "")).strip() for r in runs.values()]
    bands = [band_index(r.get("final_band")) for r in runs.values()]

    normalized, defects, defect_runs = {}, Counter(), {}
    for k, r in runs.items():
        codes = set()
        for d in r.get("defects", []):
            c = normalize(d)
            if c != str(d).strip():
                normalized[str(d)] = c
            codes.add(c)
        for c in codes:
            defects[c] += 1
            defect_runs.setdefault(c, []).append(k)
    caps = Counter(c for r in runs.values() for c in set(str(x) for x in r.get("human_read_caps", [])))
    need = 2 if n <= 3 else (n // 2 + 1)
    consensus = sorted(d for d, c in defects.items() if c >= need)

    mention_need = min(3, n)
    recurring = {}
    for code, pat in MENTIONS.items():
        hit = [k for k, t in texts.items() if re.search(pat, prose(t), re.I)]
        if len(hit) >= mention_need and code not in consensus:
            recurring[code] = {"runs": hit, "recorded_as_defect_by": defect_runs.get(code, [])}

    med_hr, med_cov = statistics.median(hr), statistics.median(cov)
    yes_side = sum(c.lower() in YES for c in calls)
    no_side = sum(c.lower() in NO for c in calls)
    split = 0 < yes_side < n
    consensus_caps = sorted(c for c, k in caps.items() if k >= need)
    hr_lo = min(min(hr), med_hr - a.hr_floor)
    hr_hi = max(max(hr), med_hr + a.hr_floor)
    if consensus_caps:
        hr_hi = min(hr_hi, CAP_CEILING)
    cov_lo = min(min(cov), med_cov - a.cov_floor)
    cov_hi = max(max(cov), med_cov + a.cov_floor)
    no_majority = no_side > n / 2
    band_lo = final_band(hr_lo, cov_lo, no_majority)
    band_hi = final_band(hr_hi, cov_hi, no_majority)
    straddle = band_lo != band_hi
    reasons = ([f"forced calls split {calls}"] if split else []) + (
        [f"final band could be {BANDS[band_lo]} or {BANDS[band_hi]}: Human Read {hr_lo:.1f}–{hr_hi:.1f}"
         f"{' (capped at 60)' if consensus_caps else ''}, Coverage {cov_lo:.1f}–{cov_hi:.1f} "
         f"(run range ∪ median ± floor)"] if straddle else [])

    call_majority = Counter(calls).most_common(1)[0][0]
    known = [b for b in bands if b is not None]
    out = {
        "n_runs": n, "unparsed_runs": bad,
        "human_read": {"median": med_hr, "min": min(hr), "max": max(hr), "runs": hr},
        "coverage": {"median": med_cov, "min": min(cov), "max": max(cov), "runs": cov},
        "forced_call": {"majority": call_majority, "runs": calls, "split_yes_no": split},
        "final_band": {"median": BANDS[int(statistics.median_low(known))] if known else None,
                       "runs": [r.get("final_band") for r in runs.values()]},
        "consensus_defects": consensus,
        "single_run_defects": sorted(d for d, c in defects.items() if c < need),
        "recurring_mentions": recurring,
        "consensus_caps": consensus_caps,
        "defect_counts": dict(defects), "defect_runs": defect_runs, "cap_counts": dict(caps),
        "normalized_labels": normalized,
        "unmapped_other_labels": sorted(d for d in defects if d.lower().startswith("other:")),
        "gap": round(med_cov - med_hr, 1),
        "gap_flag": abs(med_cov - med_hr) > 15,
        "rubric_optimization_signature": (med_cov - med_hr) > 15,
        "band_range": {"low": BANDS[band_lo], "high": BANDS[band_hi],
                       "human_read": [round(hr_lo, 1), round(hr_hi, 1)],
                       "coverage": [round(cov_lo, 1), round(cov_hi, 1)]},
        "escalate": n == 3 and bool(reasons),
        "escalate_reasons": reasons,
        "median_run": min(runs, key=lambda k: (abs(runs[k]["human_read"] - med_hr), k)),
        "noise_floors": {"human_read": a.hr_floor, "coverage": a.cov_floor,
                         "human_read_floor_status": "placeholder (not yet measured)"},
    }
    s = json.dumps(out, indent=2)
    if a.out:
        pathlib.Path(a.out).write_text(s)
    print(s)


if __name__ == "__main__":
    main()
