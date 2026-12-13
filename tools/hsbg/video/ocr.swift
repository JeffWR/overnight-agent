// Video analysis, stage 1: read every on-screen word of a Battlegrounds recording.
//
// Samples the video every N seconds at full resolution, runs Apple's Vision text recognizer
// (ships with macOS, no installs) and writes one JSON line per sample:
//   {"t": seconds, "w": width, "h": height, "text": [{"s": "Turn 4", "c": 0.98, "x":..,"y":..,"bw":..,"bh":..}]}
// Boxes are normalised 0-1 with origin at the TOP-left. Stage 2 (timeline.py) turns this into
// games, turns, health, combat odds and results.
//
//   swift tools/hsbg/video/ocr.swift <video> <out.jsonl> [every_sec=5] [start_sec=0] [end_sec]
// Re-running appends only samples after the last one already in out.jsonl (resumable).
import AVFoundation
import Vision
import Foundation
import ImageIO

let a = CommandLine.arguments
guard a.count >= 3 else { print("usage: ocr.swift <video> <out.jsonl> [every] [start] [end]"); exit(1) }
let url = URL(fileURLWithPath: a[1])
let outURL = URL(fileURLWithPath: a[2])
let every = a.count > 3 ? Double(a[3])! : 5
var start = a.count > 4 ? Double(a[4])! : 0

// resume
if let old = try? String(contentsOf: outURL, encoding: .utf8) {
    for line in old.split(separator: "\n").reversed() {
        if let d = line.data(using: .utf8),
           let o = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
           let t = o["t"] as? Double { start = max(start, t + every); break }
    }
} else { FileManager.default.createFile(atPath: outURL.path, contents: nil) }

func ocr(_ img: CGImage) -> [[String: Any]] {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    try? VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    var items: [[String: Any]] = []
    for obs in req.results ?? [] {
        guard let c = obs.topCandidates(1).first else { continue }
        let b = obs.boundingBox
        items.append(["s": c.string, "c": Double(c.confidence),
                      "x": Double(b.minX), "y": Double(1 - b.maxY), "bw": Double(b.width), "bh": Double(b.height)])
    }
    return items
}

// Folder mode: OCR already-extracted frames named f_<seconds>.jpg (fast, no video decoding).
var isDir: ObjCBool = false
if FileManager.default.fileExists(atPath: url.path, isDirectory: &isDir), isDir.boolValue {
    let fh = try FileHandle(forWritingTo: outURL); fh.seekToEndOfFile()
    let files = try FileManager.default.contentsOfDirectory(atPath: url.path).filter { $0.hasSuffix(".jpg") }.sorted()
    var n = 0
    for f in files {
        let t = Double(f.replacingOccurrences(of: "f_", with: "").replacingOccurrences(of: ".jpg", with: "")) ?? 0
        if t < start { continue }
        autoreleasepool {
            guard let src = CGImageSourceCreateWithURL(url.appendingPathComponent(f) as CFURL, nil),
                  let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { return }
            let rec: [String: Any] = ["t": t, "w": img.width, "h": img.height, "text": ocr(img)]
            if let d = try? JSONSerialization.data(withJSONObject: rec) { fh.write(d); fh.write("\n".data(using: .utf8)!) }
            n += 1
        }
    }
    fh.closeFile(); print("ocr: \(n) frames from folder -> \(outURL.path)"); exit(0)
}

let asset = AVURLAsset(url: url)
let duration = CMTimeGetSeconds(asset.duration)
let end = a.count > 5 ? min(Double(a[5])!, duration) : duration
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = CMTime(seconds: 1, preferredTimescale: 600)
gen.requestedTimeToleranceAfter = CMTime(seconds: 1, preferredTimescale: 600)
let fh = try FileHandle(forWritingTo: outURL)
fh.seekToEndOfFile()

var t = start
var n = 0
while t < end {
    autoreleasepool {
        guard let img = try? gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { return }
        let rec: [String: Any] = ["t": t, "w": img.width, "h": img.height, "text": ocr(img)]
        if let d = try? JSONSerialization.data(withJSONObject: rec) {
            fh.write(d); fh.write("\n".data(using: .utf8)!)
        }
        n += 1
    }
    t += every
}
fh.closeFile()
print("ocr: \(n) samples, \(Int(start))s-\(Int(end))s of \(Int(duration))s -> \(outURL.path)")
