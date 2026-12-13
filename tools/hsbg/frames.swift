// Extract one JPEG frame every N seconds from a (huge) screen recording without ffmpeg.
// Uses AVFoundation, which ships with macOS, so nothing needs installing.
//
//   swift tools/hsbg/frames.swift <video.mov> <out_dir> [every_sec=30] [max_width=1600]
//
// Frames are named f_<seconds>.jpg so the timestamp is in the filename.
import AVFoundation
import AppKit

let args = CommandLine.arguments
guard args.count >= 3 else {
    print("usage: frames.swift <video> <out_dir> [every_sec] [max_width]"); exit(1)
}
let url = URL(fileURLWithPath: args[1])
let outDir = URL(fileURLWithPath: args[2])
let every = args.count > 3 ? Double(args[3])! : 30
let maxW = args.count > 4 ? CGFloat(Double(args[4])!) : 1600
try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)

let asset = AVURLAsset(url: url)
let duration = CMTimeGetSeconds(asset.duration)
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.maximumSize = CGSize(width: maxW, height: maxW)
gen.requestedTimeToleranceBefore = CMTime(seconds: 2, preferredTimescale: 600)
gen.requestedTimeToleranceAfter = CMTime(seconds: 2, preferredTimescale: 600)

var t = 0.0
var n = 0
while t < duration {
    let name = outDir.appendingPathComponent(String(format: "f_%05d.jpg", Int(t)))
    if !FileManager.default.fileExists(atPath: name.path) {
        do {
            let img = try gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil)
            let rep = NSBitmapImageRep(cgImage: img)
            if let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.7]) {
                try data.write(to: name); n += 1
            }
        } catch { print("t=\(Int(t)) failed: \(error.localizedDescription)") }
    }
    t += every
}
print("duration \(Int(duration))s, wrote \(n) frames to \(outDir.path)")
