// pdf_lines.swift: text lines with geometry, and link annotations, for preflight.py.
// Usage: swift pdf_lines.swift <file.pdf>
// Prints JSON: {"pages":[{"width":W,"height":H,"lines":[{"text":..,"x":..,"y_top":..,"w":..,"h":..}],
//               "links":[{"url":..,"x":..,"y_top":..,"w":..,"h":..}]}]}  (points; y measured from the top)
import Foundation
import PDFKit

let args = CommandLine.arguments
guard args.count == 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
    FileHandle.standardError.write("usage: pdf_lines.swift <file.pdf>\n".data(using: .utf8)!); exit(2)
}
var pages: [[String: Any]] = []
for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { continue }
    let box = page.bounds(for: .mediaBox)
    var lines: [[String: Any]] = []
    if let sel = page.selection(for: box) {
        for l in sel.selectionsByLine() {
            let s = (l.string ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
            if s.isEmpty { continue }
            let b = l.bounds(for: page)
            lines.append(["text": s, "x": Double(b.minX), "y_top": Double(box.height - b.maxY),
                          "w": Double(b.width), "h": Double(b.height)])
        }
    }
    var links: [[String: Any]] = []
    for a in page.annotations {
        var url: String? = a.url?.absoluteString
        if url == nil, let act = a.action as? PDFActionURL { url = act.url?.absoluteString }
        if url == nil, let act = a.action { url = "action:" + String(describing: type(of: act)) }
        guard let u = url else { continue }
        let b = a.bounds
        links.append(["url": u, "x": Double(b.minX), "y_top": Double(box.height - b.maxY),
                      "w": Double(b.width), "h": Double(b.height)])
    }
    pages.append(["width": Double(box.width), "height": Double(box.height), "lines": lines, "links": links])
}
print(String(data: try! JSONSerialization.data(withJSONObject: ["pages": pages]), encoding: .utf8)!)
