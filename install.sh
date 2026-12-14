#!/usr/bin/env bash
# install.sh: install the resume-review skill and its agents into a project's .claude/ folder.
#
# Usage: ./install.sh /path/to/your/project [--force]
#
# Copies skill/resume-review -> <project>/.claude/skills/resume-review
#        agents/*.md         -> <project>/.claude/agents/
# and replaces the {{PROJECT_DIR}} placeholder with the project's absolute path. (Some agent
# prompts need literal absolute paths because Claude Code permission rules do not expand
# shell variables.) Nothing is downloaded and nothing outside <project>/.claude is changed,
# except that `.review-ws/` is appended to <project>/.gitignore if that file exists.
set -euo pipefail

usage() { echo "usage: $0 /path/to/project [--force]" >&2; exit 2; }
[ $# -ge 1 ] || usage
FORCE=0
[ "${2:-}" = "--force" ] && FORCE=1
[ -d "$1" ] || { echo "error: $1 is not a directory" >&2; exit 2; }

SRC="$(cd "$(dirname "$0")" && pwd -P)"
PROJ="$(cd "$1" && pwd -P)"
case "$PROJ" in *'#'*|*'&'*|*'\'*) echo "error: project path contains # & or \\ (unsupported)" >&2; exit 2;; esac
SKILL_DST="$PROJ/.claude/skills/resume-review"
AGENTS_DST="$PROJ/.claude/agents"
AGENTS="review-intake role-context-author resume-scorer review-aggregator resume-editor resume-writer blind-judge enrichment-reviewer"

if [ $FORCE -eq 0 ]; then
  [ -e "$SKILL_DST" ] && { echo "error: $SKILL_DST exists (use --force to replace it)" >&2; exit 1; }
  for a in $AGENTS; do
    [ -e "$AGENTS_DST/$a.md" ] && { echo "error: $AGENTS_DST/$a.md exists (use --force)" >&2; exit 1; }
  done
fi

mkdir -p "$PROJ/.claude/skills" "$AGENTS_DST"
rm -rf "$SKILL_DST"
cp -R "$SRC/skill/resume-review" "$SKILL_DST"
find "$SKILL_DST" -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null || true
for a in $AGENTS; do cp "$SRC/agents/$a.md" "$AGENTS_DST/$a.md"; done

# Fill the placeholder in every installed text file that carries it.
grep -rl '{{PROJECT_DIR}}' "$SKILL_DST" "$AGENTS_DST" 2>/dev/null | while IFS= read -r f; do
  sed -i.bak "s#{{PROJECT_DIR}}#$PROJ#g" "$f" && rm -f "$f.bak"
done
chmod +x "$SKILL_DST"/scripts/*.py "$SKILL_DST"/scripts/*.sh

if [ -f "$PROJ/.gitignore" ] && ! grep -qx '.review-ws/' "$PROJ/.gitignore"; then
  printf '\n# resume-review blinded workspaces\n.review-ws/\n' >> "$PROJ/.gitignore"
fi

echo "Installed resume-review into $PROJ/.claude"
echo
echo "Prerequisites check:"
for t in python3 swift textutil; do
  command -v "$t" >/dev/null && echo "  ok      $t" || echo "  MISSING $t"
done
if command -v soffice >/dev/null || [ -x /Applications/LibreOffice.app/Contents/MacOS/soffice ]; then
  echo "  ok      LibreOffice (soffice)"
else
  echo "  MISSING LibreOffice (brew install --cask libreoffice); .docx renders will fail"
fi
cat <<EOF

Next:
  1. Open Claude Code in $PROJ and accept the workspace trust dialog
     (agent-scoped isolation hooks do not run until you do; unguarded runs are discarded).
  2. Optional: pre-approve the skill's scripts in $PROJ/.claude/settings.json, e.g.
       "permissions": { "allow": [
         "Bash(python3 -I $SKILL_DST/scripts/*)",
         "Bash(zsh $SKILL_DST/scripts/word_pdf.sh *)" ] }
  3. Ask: "review resume.docx against https://<job-board>/<posting>"
EOF
