#!/usr/bin/env python3
"""test_preflight.py: build a FICTIONAL resume docx with planted mechanical defects and check
that preflight.py finds each one (docx-only checks; layout checks need a renderer).
Run with python3 -I. Exit 0 = all planted defects found and no unexpected errors."""
import json, pathlib, subprocess, sys, tempfile, zipfile

HERE = pathlib.Path(__file__).resolve().parent
PRE = HERE.parent / "scripts" / "preflight.py"
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' \
     'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def para(text, bullet=False, link=None):
    num = '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' if bullet else ''
    run = f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'
    if link:
        run += f'<w:hyperlink r:id="{link[0]}"><w:r><w:t>{link[1]}</w:t></w:r></w:hyperlink>'
    return f'<w:p><w:pPr>{num}</w:pPr>{run}</w:p>'


def build(path):
    body = "".join([
        para("JORDAN EXAMPLE"),
        para("Springfield, ST | (555) 010-0000 | jordan@example.com"),
        para("Acme Widgets | Solutions Engineer | Jan 2023 - Present"),
        para("Built cost effective dashboards for 40 widget customers.", True),
        para("Demoed prototypes to buyers and negotiate pricing; wrote the onboarding guide.", True),
        para("Ran 12 workshops for partner teams.", True),
        para("Leads a 5-person support pod; and owns the escalation runbook.", True),
        para("Shipped a tool: inventory sync: ", True, ("rId7", "widget-sync")),
        para("Published a demo app. Repo: ", True, ("rId8", "demo-app")),
        para("Globex | Analyst | 03/2020 - Dec 2022"),
        para("Analyzed  churn for 3 regions", True),
        para("Built weekly churn reports.", True),
    ])
    doc = f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}' \
          '<w:sectPr><w:pgMar w:top="720" w:bottom="720" w:left="720" w:right="720"/></w:sectPr></w:body></w:document>'
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId7" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="widget-sync" TargetMode="External"/>'
            '<Relationship Id="rId8" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="http://example.org/jordan/demo-app" TargetMode="External"/>'
            '</Relationships>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", rels)
        z.writestr("word/settings.xml", f'<w:settings {NS}><w:embedTrueTypeFonts/></w:settings>')
        z.writestr("word/fonts/font1.odttf", b"\0" * 1_200_000)


EXPECT = [  # (severity, check, substring of detail or quote)
    ("error", "links", "widget-sync"),
    ("warn", "links", "http, not https"),
    ("warn", "file", "MB (over"),
    ("warn", "file", "fonts are embedded"),
    ("warn", "copyedit", "cost effective"),
    ("warn", "copyedit", "negotiate (present)"),
    ("warn", "copyedit", "2 colons"),
    ("warn", "copyedit", "ends without a period"),
    ("warn", "copyedit", "mixed date formats"),
    ("info", "copyedit", "double space"),
    ("warn", "copyedit", "conjunction right after a semicolon"),
    ("warn", "copyedit", "opens in third person"),
]


def main():
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td)
        build(d / "fixture.docx")
        r = subprocess.run([sys.executable, "-I", str(PRE), "--docx", str(d / "fixture.docx"), "--out", str(d / "pf")],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        rep = json.loads((d / "pf" / "preflight.json").read_text())
    F = rep["findings"]
    missing = [e for e in EXPECT if not any(f["severity"] == e[0] and f["check"] == e[1] and
                                            (e[2] in f["detail"] or e[2] in f["quote"]) for f in F)]
    extra = [f for f in F if f["severity"] == "error" and "widget-sync" not in f["detail"]]
    # The "Repo: demo-app" bullet must NOT be flagged for its missing period.
    repo_flagged = any("period" in f["detail"] and "demo-app" in f["quote"] for f in F)
    # Only the planted third-person bullet may get the opening-voice warning.
    voice_extra = [f for f in F if "third person" in f["detail"] and not f["quote"].startswith("Leads")]
    print(json.dumps({"findings": len(F), "missing": missing, "unexpected_errors": extra,
                      "repo_label_wrongly_flagged": repo_flagged, "voice_false_positives": voice_extra}, indent=1))
    sys.exit(1 if missing or extra or repo_flagged or voice_extra else 0)


if __name__ == "__main__":
    main()
