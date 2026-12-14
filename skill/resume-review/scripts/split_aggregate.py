#!/usr/bin/env python3
"""split_aggregate.py: turn the aggregator's delimited reply into summary.md and report.md.
Run with python3 -I.

Usage: split_aggregate.py <aggregator reply .md> <review_dir> [--force]

The reply contains, in order: a line `=== summary.md ===`, the summary; a line
`=== report.md ===`, the report (with one line `{{MEDIAN_RUN}}`); a line `=== end ===`.
The median run is read from <review_dir>/aggregate.json (`median_run`) and its
<review_dir>/runs/<median_run>.md is substituted verbatim for `{{MEDIAN_RUN}}`.
Common leading indentation (hand-back messages are indented) is removed.
Refuses to overwrite existing files unless --force (use it only for the merge of Stage B edits).
"""
import json, pathlib, re, sys, textwrap


def section(text, start, end):
    m = re.search(rf"^[ \t]*{re.escape(start)}[ \t]*$(.*?)^[ \t]*{re.escape(end)}[ \t]*$", text, re.S | re.M)
    if not m:
        sys.exit(f"ERROR: could not find '{start}' ... '{end}'")
    return textwrap.dedent(m.group(1)).strip("\n") + "\n"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    reply, review = pathlib.Path(args[0]).read_text(encoding="utf-8"), pathlib.Path(args[1])
    summ = section(reply, "=== summary.md ===", "=== report.md ===")
    rep = section(reply, "=== report.md ===", "=== end ===")
    agg = json.loads((review / "aggregate.json").read_text())
    median = review / "runs" / f"{agg['median_run']}.md"
    if rep.count("{{MEDIAN_RUN}}") != 1:
        sys.exit("ERROR: report must contain exactly one {{MEDIAN_RUN}} line")
    rep = rep.replace("{{MEDIAN_RUN}}", median.read_text(encoding="utf-8").rstrip())
    for name, body in (("summary.md", summ), ("report.md", rep)):
        p = review / name
        if p.exists() and "--force" not in sys.argv:
            sys.exit(f"ERROR: {p} exists (use --force only to rewrite deliberately)")
        p.write_text(body, encoding="utf-8")
        print(p, len(body), "chars")
    print("median run:", agg["median_run"])


if __name__ == "__main__":
    main()
