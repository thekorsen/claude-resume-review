#!/usr/bin/env python3
"""save_handback.py: save a subagent's final report verbatim, without reading its transcript
into the orchestrator's context. Run with python3 -I.

Usage: save_handback.py <agent task output .jsonl> <dst.md> [--require-json]

Finds the LAST `SubagentHandback` tool call in the agent's JSONL transcript and writes its
report text (the longest string argument) to <dst.md>. If no handback exists, falls back to
the agent's last assistant text message. Refuses to overwrite an existing <dst.md>.
--require-json exits 2 unless the text ends with a ```json block (scorer runs).
Prints: <dst> <chars> chars; json block | NO JSON
"""
import json, pathlib, re, sys


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    src, dst = pathlib.Path(args[0]), pathlib.Path(args[1])
    if dst.exists():
        sys.exit(f"ERROR: {dst} exists; never overwrite a saved report")
    handback, last_text = None, None
    for line in src.open(encoding="utf-8", errors="replace"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        msg = o.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list) or msg.get("role") not in (None, "assistant"):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use" and c.get("name") == "SubagentHandback":
                inp = c.get("input") or {}
                strs = [v for v in inp.values() if isinstance(v, str)]
                handback = max(strs, key=len) if strs else json.dumps(inp)
            elif c.get("type") == "text" and c.get("text", "").strip():
                last_text = c["text"]
    text = handback or last_text
    if not text:
        sys.exit("ERROR: no handback or assistant text found")
    has_json = bool(re.search(r"```json\s*\{.*\}\s*```\s*$", text.strip(), re.S))
    if "--require-json" in sys.argv and not has_json:
        sys.exit(2)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text.rstrip() + "\n", encoding="utf-8")
    print(dst, len(text), "chars;", "json block" if has_json else "NO JSON",
          "" if handback else "(from last assistant text, no handback)")


if __name__ == "__main__":
    main()
