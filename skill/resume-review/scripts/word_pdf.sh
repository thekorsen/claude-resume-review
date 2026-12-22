#!/bin/zsh
# word_pdf.sh <file.docx> <out.pdf>
#
# Exports a .docx to PDF through Microsoft Word itself (AppleScript), the only
# renderer whose pagination matches what the candidate sees in Word.
#
# Safety (bundled copy for the resume-review skill):
#  - Aborts if a document with the same name is open in Word with UNSAVED edits
#    (the file on disk would not be what the candidate is looking at, and we never
#    discard their work). A saved open copy is left open and untouched: Word opens
#    a private copy of the file instead, so nothing the candidate has open is closed.
#  - Never overwrites an existing PDF: aborts if <out.pdf> already exists, so a PDF
#    the user supplied (or exported themselves) can never be replaced.
#  - Renders to a temporary file (beside the source, where Word has access) and moves it to <out.pdf> only
#    after a successful export, so a failed export leaves nothing half-written.
#  - Exports are serialized with a lock: Word cannot be driven in parallel.
# Exit codes: 0 ok, 2 usage, 3 unsaved edits open in Word, 4 output exists,
#             5 Word export failed, 6 lock timeout, 7 Word did not open the copy (dialog waiting).
set -u
if [[ $# -ne 2 ]]; then print -u2 "usage: word_pdf.sh <file.docx> <out.pdf>"; exit 2; fi
SRC="${1:A}"; OUT="${2:A}"; NAME="${SRC:t}"
[[ -f "$SRC" ]] || { print -u2 "ERROR: no such file: $SRC"; exit 2; }
[[ "${SRC:e:l}" == "docx" ]] || { print -u2 "ERROR: not a .docx: $SRC"; exit 2; }
if [[ -e "$OUT" ]]; then
  print -u2 "ABORT: $OUT already exists. Refusing to overwrite an existing PDF; choose a new output path."
  exit 4
fi
OUTDIR="${OUT:h}"; mkdir -p "$OUTDIR" || exit 2

# --- serialize Word exports -------------------------------------------------
LOCK="${TMPDIR:-/tmp}/resume-review-word-export.lock"
for i in {1..300}; do
  if mkdir "$LOCK" 2>/dev/null; then break; fi
  # stale lock (holder gone)?
  if [[ -f "$LOCK/pid" ]] && ! kill -0 "$(cat "$LOCK/pid" 2>/dev/null)" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  (( i == 300 )) && { print -u2 "ABORT: another Word export is still running (lock $LOCK)."; exit 6; }
  sleep 1
done
print $$ > "$LOCK/pid"
# The private copy and the temporary PDF sit next to the SOURCE: sandboxed Word can only
# open/write where it has been granted access (the folder the candidate already uses), and
# silently fails elsewhere. Not dot-files: Word will not open hidden files. Both are
# removed on exit; the finished PDF is moved (by the shell, not Word) to <out.pdf>.
SRCDIR="${SRC:h}"
TMPSRC="$SRCDIR/_render-src-$$-${RANDOM}.docx"
TMPOUT="$SRCDIR/_render-out-$$-${RANDOM}.pdf"
cleanup() { rm -f "$TMPSRC" "$TMPOUT" "${ERRF:-}"; rm -rf "$LOCK"; }
trap cleanup EXIT INT TERM

# Word opens a uniquely named private copy, so it never reuses (or closes) a window
# the candidate has open.
cp "$SRC" "$TMPSRC" || exit 2

ERRF="$SRCDIR/_render-err-$$-${RANDOM}.txt"
osascript - "$NAME" "$TMPSRC" "$TMPOUT" "${TMPSRC:t}" 2>"$ERRF" <<'EOF'
on run argv
  set srcName to item 1 of argv
  set tmpSrc to item 2 of argv
  set tmpOut to item 3 of argv
  with timeout of 300 seconds
    tell application "Microsoft Word"
      repeat with doc in (get documents)
        if name of doc is srcName then
          if saved of doc is false then error "ABORT_UNSAVED: " & srcName & " is open in Word with unsaved edits. Save or close it, then rerun." number 1001
        end if
      end repeat
      set tmpName to item 4 of argv
      open file name (POSIX file tmpSrc as text) with read only
      -- Act only on the private copy, identified by its unique name; never on a document the
      -- candidate has open (Word's open does not reliably return the document).
      set d to missing value
      repeat with i from 1 to 20
        repeat with doc in (get documents)
          if name of doc is tmpName then set d to contents of doc
        end repeat
        if d is not missing value then exit repeat
        delay 0.5
      end repeat
      if d is missing value then error "Word did not open the private copy " & tmpName & " (a Word dialog may be waiting for input, e.g. a folder-access prompt)" number 1002
      save as d file name tmpOut file format format PDF
      try
        close d saving no
      on error
        return "WARN_CLOSE: exported, but Word could not close its private copy " & tmpName & "; close it in Word without saving."
      end try
    end tell
  end timeout
end run
EOF
rc=$?
if [[ $rc -ne 0 ]]; then
  # Classify by the error osascript actually raised; never guess from Word's state afterwards.
  ERRTXT="$(cat "$ERRF" 2>/dev/null)"
  [[ -n "$ERRTXT" ]] && print -u2 "$ERRTXT"
  if [[ "$ERRTXT" == *ABORT_UNSAVED* ]]; then
    print -u2 "ABORT: $NAME is open in Word with unsaved edits (nothing was rendered or changed)."
    exit 3
  fi
  if [[ "$ERRTXT" == *"did not open the private copy"* ]]; then
    print -u2 "ERROR: Word did not open its private copy. A Word dialog is probably waiting (folder access, recovery, sign-in). Check Word, then rerun. No PDF was written."
    exit 7
  fi
  print -u2 "ERROR: Word export failed (rc=$rc). No PDF was written; existing files are untouched."
  exit 5
fi
[[ -s "$TMPOUT" ]] || { print -u2 "ERROR: Word produced an empty PDF. Nothing written."; exit 5; }
# final move: refuse if something appeared at OUT meanwhile
if [[ -e "$OUT" ]]; then print -u2 "ABORT: $OUT appeared during export; not overwriting."; exit 4; fi
mv -n "$TMPOUT" "$OUT" || exit 5
print "wrote: $OUT"
