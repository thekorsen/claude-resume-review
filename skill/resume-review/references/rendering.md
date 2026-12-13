# Rendering tiers and input handling

Rendering happens in the intake phase only, serially, through `scripts/render.py`. It calls `lo_export.py` (default) or `word_pdf.sh` (`--engine word`), plus `pdf_pages.swift`, `pdf_info.swift`, `ink_bottom.swift` and `textutil`. Agents never render.

**Default engine: headless LibreOffice (tier L).** It runs unattended, with no dialogs. Use Word (`--engine word`, tier W) only as an optional final check before submitting.
- `lo_export.py` copies the fonts the docx declares into a private LibreOffice profile at `~/Library/Caches/resume-review/lo-profile`. This is needed because LibreOffice on macOS cannot see `/System/Library/Fonts/Supplemental`, and without it Verdana silently became a serif font, so a known 2-page resume rendered as 1 page.
- **Calibration (2026-12-12):** five resumes, Word for Mac exports as ground truth. Page counts matched 5/5, including a 2-page spill. The last line landed within 2–7 px of Word at 150 dpi (under 0.05 in, less than a third of a line), and line wraps were identical on visual check.
- **Guards:**
  - **FONT SUBSTITUTION:** a declared font is not embedded in the PDF. The render drops to tier X.
  - **NEAR PAGE EDGE:** less than 0.25 in is free on the last page. Confirm with `--engine word`.
- `manifest.json` records `fit` (free space on the last page) and `fonts`.
- Recalibrate after a LibreOffice major upgrade or a new resume template. Render known Word PDFs in both engines and compare page counts and `ink_bottom.swift` output.

| Input | What counts as layout truth | ATS text | Tier |
|---|---|---|---|
| .docx only | calibrated LibreOffice export (default), or Word's own export with `--engine word` | `textutil -convert txt` of the docx | **L** (or **W**) |
| .pdf only (the file that will be submitted) | the PDF itself, copied unmodified | PDF text layer | **P** |
| .docx + .pdf | the PDF | the docx text | **P**, plus checks: the docx is also rendered (same engine); **page-count mismatch** or **text agreement < 97%** is a warning in the summary |
| .pdf that will NOT be submitted (user says the docx goes in) | render the docx (W) instead if available; otherwise X | | **X** |
| docx, LibreOffice with font substitution (and no Word) | none trustworthy | textutil | **X** |
| nothing renders | none | whatever text exists | **T** |

**Wording to use.**
- Tier X: "HUMAN READ: NOT ASSESSED (layout). Professional appearance, page count, cap 3 (spill) and cap 4 (style break) not assessed. Provisional: not valid for length or layout edits."
- Tier T: "HUMAN READ: NOT ASSESSED. Coverage only. Incomplete: not valid for edit decisions."
- Never use Quick Look (`qlmanage`) for layout: it once hid a two-page spill. A LibreOffice render that is missing the document's fonts is tier X, labelled "pagination unreliable".

**Producer metadata.** Word for Mac exports through the macOS print system, so its PDFs carry a Producer like "macOS … Quartz PDFContext" and no Creator. Producer therefore does not prove the file came from Word; tier P rests on the user's statement that this PDF is what will be submitted.

**Word safety (bundled `word_pdf.sh`).**
- If a document with the same name is open in Word with **unsaved edits**, the export aborts (exit 3) and nothing is touched. Tell the user to save or close it. Never work around this by closing their document.
- If the document is open and saved, Word renders a private temporary copy, so the user's window is never closed.
- It refuses to write over any existing PDF (exit 4), renders to a temp file and moves it into place only on success, and serializes exports with a lock.
- The finished PDF always goes to the review folder, never next to the user's file. While exporting, a private copy (`_render-src-*.docx`) and a temporary PDF (`_render-out-*.pdf`) sit briefly beside the source, because sandboxed Word can only open and write where it already has access; both are deleted on exit, success or failure.
- Word acts only on the private copy, found by its unique name, never on whatever document is active. If Word cannot open it (exit 5, "a Word dialog may be waiting for input"), ask the user to check Word for an open dialog (often a folder-access prompt) and retry; do not script around it.

**Word sandbox.** Word may prompt once for access to a new folder. Render inside the role folder (the review folder lives there), not in a temp directory.

**Known tier-L artifact.** LibreOffice does not draw the thin grey paragraph bottom borders (`w:pBdr/w:bottom`) under section headings that Word draws. Everything else matched in calibration. Scorers are told (in `render-info.json` and the resume-scorer agent) not to count their absence as a defect. Use `--engine word` if rule lines matter to the decision.
