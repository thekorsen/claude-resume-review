// pdf_info.swift <file.pdf> [<text-out.txt>]
// Prints JSON {pages, producer, creator, chars} and optionally writes the PDF's text layer.
import PDFKit
import Foundation
let args = CommandLine.arguments
guard args.count >= 2, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
  FileHandle.standardError.write("cannot open PDF\n".data(using: .utf8)!); exit(2)
}
let attrs = doc.documentAttributes ?? [:]
let producer = attrs[PDFDocumentAttribute.producerAttribute] as? String ?? ""
let creator = attrs[PDFDocumentAttribute.creatorAttribute] as? String ?? ""
var text = ""
for i in 0..<doc.pageCount { text += (doc.page(at: i)?.string ?? "") + "\n\u{0C}\n" }
if args.count >= 3 { try! text.write(toFile: args[2], atomically: true, encoding: .utf8) }
let out: [String: Any] = ["pages": doc.pageCount, "producer": producer, "creator": creator, "chars": text.count]
let data = try! JSONSerialization.data(withJSONObject: out, options: [.sortedKeys])
print(String(data: data, encoding: .utf8)!)
