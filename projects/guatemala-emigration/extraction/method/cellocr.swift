import Foundation
import Vision
import AppKit
// usage: cellocr <png> then lines "id x0 y0 x1 y1" (normalized, top-left) on stdin -> "id\ttext"
let img = NSImage(contentsOfFile: CommandLine.arguments[1])!
let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil)!
let W = Double(cg.width), H = Double(cg.height)
while let line = readLine() {
  let p = line.split(separator: " ")
  let id = String(p[0]); let v = p[1...].map { Double($0)! }
  let r = CGRect(x: v[0]*W, y: v[1]*H, width: (v[2]-v[0])*W, height: (v[3]-v[1])*H).integral
  guard let crop = cg.cropping(to: r) else { print("\(id)\t"); continue }
  let req = VNRecognizeTextRequest(); req.recognitionLevel = .accurate; req.usesLanguageCorrection = false
  try? VNImageRequestHandler(cgImage: crop, options: [:]).perform([req])
  let t = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
  print("\(id)\t\(t)")
}
