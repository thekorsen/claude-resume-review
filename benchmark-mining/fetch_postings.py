#!/usr/bin/env python3
"""fetch_postings.py: snapshot public job boards for postings.py.

Usage: python3 -I fetch_postings.py <out_dir> gh:<board> ashby:<org> lever:<company> ...
Writes gh_<board>.json, ashby_<org>.json, lever_<company>.json (the file names postings.py expects).
Public, unauthenticated job-board APIs only; one plain GET per board, generic User-Agent.
"""
import json, pathlib, sys, time, urllib.request

URLS = {"gh": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
        "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
        "lever": "https://api.lever.co/v0/postings/{}?mode=json"}


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for spec in sys.argv[2:]:
        kind, name = spec.split(":", 1)
        req = urllib.request.Request(URLS[kind].format(name), headers={"User-Agent": "benchmark-mining/1.0"})
        try:
            data = json.load(urllib.request.urlopen(req, timeout=30))
        except Exception as e:  # noqa: BLE001
            print(f"skip {spec}: {e}", file=sys.stderr); continue
        (out / f"{kind}_{name}.json").write_text(json.dumps(data))
        print(f"ok {spec}")
        time.sleep(1)


if __name__ == "__main__":
    main()
