# Context isolation (why and how)

**Why.** A scorer that has seen the candidate's constraints, earlier reviews, the career inventory, version labels or an answer key no longer predicts how a stranger reads the page (context poisoning). The design keeps three agents blind: `role-context-author` (posting only, never the resume), `resume-scorer` (one blinded resume + employer-side files) and `blind-judge` (posting + A.pdf/B.pdf only).

**Layers.**
1. **Allow-listed workspaces.** `blind_workspace.py` copies only the allowed files, under neutral names, into `<project>/.review-ws/<review-id>/{author,run-K,judge-K}/`, and marks the review ACTIVE.
2. **Tools.** The three agents have `tools: Read` only and `omitClaudeMd: true`.
3. **Hard block (the hook).** Their frontmatter carries an agent-scoped `PreToolUse` hook (`scripts/isolation_guard.py <role>`, matcher `*`). It denies every non-Read tool and any Read whose real path (symlinks and `..` resolved) is outside that agent's role workspace in the ACTIVE review. The first allowed read binds the agent to one workspace; it cannot read a sibling's. Failures deny.
4. **Proof it fired.** Every decision goes to `.review-ws/guard.log`. After the isolated agents finish, `blind_workspace.py verify --expect author,run-1,…` must report every workspace as `guarded`. Project-level agent hooks are skipped (with only a logged error) until the workspace trust dialog has been accepted; a run with no guarded reads is **discarded and rerun**, never reported.
5. **Cleanup.** `blind_workspace.py close` deletes the workspaces and clears ACTIVE at the end of every review (also after a failure).

**Known residual risks.** The hook guards tool calls, not what the harness injects into a subagent's context. Claude Code may inject a short auto-memory index into subagents; keep candidate-specific constraints out of memory index lines where possible. The aggregator, editor and enrichment agents are not isolated (they need the review folder or source material) and are instructed what not to read.
