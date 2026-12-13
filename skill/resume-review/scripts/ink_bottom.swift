// ink_bottom.swift: report where content ends on the LAST page of a PDF.
// Usage: swift ink_bottom.swift <file.pdf>
// Prints JSON: {"pages": N, "page_height_in": H, "last_ink_from_top_in": Y}
import Foundation
import PDFKit
import AppKit

let args = CommandLine.arguments
guard args.count == 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])), doc.pageCount > 0,
      let page = doc.page(at: doc.pageCount - 1) else {
    FileHandle.standardError.write("usage: ink_bottom.swift <file.pdf>\n".data(using: .utf8)!); exit(2)
}
let box = page.bounds(for: .mediaBox)
let scale: CGFloat = 150.0 / 72.0
let w = Int(box.width * scale), h = Int(box.height * scale)
let cs = CGColorSpaceCreateDeviceGray()
guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                          space: cs, bitmapInfo: CGImageAlphaInfo.none.rawValue) else { exit(3) }
ctx.setFillColor(gray: 1, alpha: 1); ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
ctx.scaleBy(x: scale, y: scale)
page.draw(with: .mediaBox, to: ctx)
let buf = ctx.data!.bindMemory(to: UInt8.self, capacity: w * h)
// CGContext memory row 0 is the TOP of the image.
var lastRow = 0
for row in 0..<h {
    var x = 0
    while x < w { if buf[row * w + x] < 200 { lastRow = row; break }; x += 2 }
}
let out: [String: Any] = ["pages": doc.pageCount, "page_height_in": Double(box.height) / 72.0,
                          "last_ink_from_top_in": Double(lastRow) / 150.0]
print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
