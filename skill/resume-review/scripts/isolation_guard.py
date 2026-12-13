#!/usr/bin/env python3
"""isolation_guard.py: PreToolUse hook that confines isolated review agents to their
own blinded workspace. Fail-closed.

Wired in the frontmatter `hooks:` of role-context-author, resume-scorer and blind-judge
(agent-scoped: it runs only while that agent is active):
    isolation_guard.py <role>          (role = author | scorer | judge)
Optional project-wide variant (not installed by default): `isolation_guard.py --detect`
in .claude/settings.json acts only when the hook input's agent_type is one of the three
isolated agents, and allows every other caller untouched.

Policy for an isolated agent:
  - Only the Read tool is allowed. Any other tool is denied.
  - Read must resolve (realpath: no `..`, no symlink escapes) inside
        <project>/.review-ws/<ACTIVE review id>/<role prefix>*/
    where the prefix is author | run- | judge-.
  - Sticky binding: the first allowed Read by an agent_id claims that one workspace
    directory (e.g. run-2). From then on the agent may read only inside it, and no
    other agent may claim it. So scorers for two versions in compare mode cannot
    read each other's inputs, and judges cannot read scorer workspaces.
  - No ACTIVE review, malformed input, or any internal error -> deny.
Every decision is appended to <project>/.review-ws/guard.log. `blind_workspace.py verify`
uses that log to prove the hook actually fired for every isolated run (frontmatter
hooks are skipped, with only a logged error, if the workspace trust dialog was never
accepted; an unguarded run is discarded).
"""
import fcntl, json, os, pathlib, sys, datetime

HERE = pathlib.Path(__file__).resolve()
PROJECT = HERE.parents[4]  # scripts -> resume-review -> skills -> .claude -> project
WS_ROOT = PROJECT / ".review-ws"
AGENT_ROLE = {"role-context-author": "author", "resume-scorer": "scorer", "blind-judge": "judge"}
PREFIX = {"author": "author", "scorer": "run-", "judge": "judge-"}
DETECT = len(sys.argv) > 1 and sys.argv[1] == "--detect"


def log(rec):
    try:
        WS_ROOT.mkdir(exist_ok=True)
        with open(WS_ROOT / "guard.log", "a") as f:
            f.write(json.dumps(rec) + "\n")
    except Exception:  # noqa: BLE001
        pass


def decide(kind, reason, rec):
    rec.update(decision=kind, reason=reason, time=datetime.datetime.now().isoformat(timespec="seconds"))
    log(rec)
    if kind == "deny":
        msg = "resume-review isolation: " + reason
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": msg}}))
        sys.stderr.write(msg + "\n")
        sys.exit(2)
    sys.exit(0)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        data = None
    if not isinstance(data, dict):
        if DETECT:
            sys.exit(0)  # cannot tell who is calling; the agent-scoped hook still guards
        decide("deny", "unreadable hook input", {})
    agent_type = data.get("agent_type") or ""
    if DETECT:
        role = AGENT_ROLE.get(agent_type)
        if not role:
            sys.exit(0)  # not an isolated agent: not our business
    else:
        role = sys.argv[1] if len(sys.argv) > 1 else ""
        if role not in PREFIX:
            decide("deny", f"unknown role {role!r}", {})
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    agent_id = data.get("agent_id") or ""
    rec = {"via": "backstop" if DETECT else "frontmatter", "role": role, "agent_type": agent_type,
           "agent_id": agent_id, "tool": tool,
           "path": ti.get("file_path") or ti.get("path") or ti.get("url") or str(ti.get("command", ""))[:200]}
    try:
        rec["review"] = (WS_ROOT / "ACTIVE").read_text().strip()
    except Exception:  # noqa: BLE001
        pass
    if tool == "SubagentHandback": decide("allow", "report hand-back to the caller (output only, no file access)", rec)
    if tool != "Read":
        decide("deny", f"{tool} is not allowed for isolated reviewers; use Read on your workspace files only", rec)
    raw = ti.get("file_path") or ""
    if not raw or not os.path.isabs(raw):
        decide("deny", "Read needs an absolute path inside your workspace", rec)
    try:
        active = (WS_ROOT / "ACTIVE").read_text().strip()
    except Exception:  # noqa: BLE001
        decide("deny", "no active review workspace", rec)
    if not active or "/" in active or active.startswith("."):
        decide("deny", "invalid active review id", rec)
    rec["review"] = active
    review = (WS_ROOT / active).resolve()
    target = pathlib.Path(os.path.realpath(raw))
    try:
        rel = target.relative_to(review)
    except ValueError:
        decide("deny", f"{raw} is outside your blinded workspace", rec)
    if not rel.parts or not rel.parts[0].startswith(PREFIX[role]):
        decide("deny", f"{raw} is not in a {PREFIX[role]}* workspace", rec)
    ws_dir = rel.parts[0]
    rec["workspace"] = ws_dir
    if not agent_id:
        decide("allow", "in role workspace (no agent_id; binding skipped)", rec)
    bind = review / ".bindings.json"
    with open(review / ".bindings.lock", "a+") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        b = json.loads(bind.read_text()) if bind.exists() else {}
        mine = b.get(agent_id)
        if mine is None:
            if ws_dir in b.values():
                decide("deny", f"{ws_dir} belongs to another reviewer", rec)
            b[agent_id] = ws_dir
            bind.write_text(json.dumps(b))
        elif mine != ws_dir:
            decide("deny", f"you are bound to {mine}; {ws_dir} is another reviewer's workspace", rec)
    decide("allow", "in own workspace", rec)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        if DETECT:
            sys.stderr.write(f"isolation_guard (detect) error: {e}\n")
            sys.exit(0)
        decide("deny", f"guard error: {e}", {})
