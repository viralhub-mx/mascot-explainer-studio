// ocr_vision.swift — offline OCR with Apple Vision (macOS), used by qa_extra.py G15 (numbers on screen while they animate).
// Usage: ocr_vision <img1> [img2 ...]   -> one JSON line per image: {"file": "...", "lines": [{"text": "...", "conf": 0.9, "box": [x,y,w,h]}]}
// Accurate mode, no language correction (numbers must be read as drawn). Box = normalized, origin bottom-left.
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
    var lines: [[String: Any]] = []
    if let img = NSImage(contentsOfFile: path), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.usesLanguageCorrection = false
        req.recognitionLanguages = ["vi-VT", "en-US"]
        let h = VNImageRequestHandler(cgImage: cg, options: [:])
        try? h.perform([req])
        for o in req.results ?? [] {
            if let c = o.topCandidates(1).first {
                let b = o.boundingBox
                lines.append(["text": c.string, "conf": c.confidence, "box": [b.origin.x, b.origin.y, b.size.width, b.size.height]])
            }
        }
    }
    let d = try! JSONSerialization.data(withJSONObject: ["file": path, "lines": lines])
    print(String(data: d, encoding: .utf8)!)
    fflush(stdout)
}
