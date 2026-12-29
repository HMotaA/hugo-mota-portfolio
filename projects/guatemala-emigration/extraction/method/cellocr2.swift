import Foundation
import Vision
import AppKit
// usage: cellocr2 <png>; stdin "id x0 y0 x1 y1" -> "id\tink\ttext". Crop is upscaled 3x on white padding.
let img = NSImage(contentsOfFile: CommandLine.arguments[1])!
let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil)!
let W = Double(cg.width), H = Double(cg.height)
let gray = CGColorSpaceCreateDeviceGray()
while let line = readLine() {
  let p = line.split(separator: " ")
  let id = String(p[0]); let v = p[1...].map { Double($0)! }
  let r = CGRect(x: v[0]*W, y: v[1]*H, width: (v[2]-v[0])*W, height: (v[3]-v[1])*H).integral
  guard let crop = cg.cropping(to: r) else { print("\(id)\t0\t"); continue }
  let s = 3, pad = 40
  let w = crop.width*s + 2*pad, h = crop.height*s + 2*pad
  let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w, space: gray, bitmapInfo: 0)!
  ctx.setFillColor(gray: 1, alpha: 1); ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
  ctx.interpolationQuality = .high
  ctx.draw(crop, in: CGRect(x: pad, y: pad, width: crop.width*s, height: crop.height*s))
  var dark = 0
  let buf = ctx.data!.bindMemory(to: UInt8.self, capacity: w*h)
  for i in 0..<(w*h) where buf[i] < 110 { dark += 1 }
  let big = ctx.makeImage()!
  let req = VNRecognizeTextRequest(); req.recognitionLevel = .accurate; req.usesLanguageCorrection = false
  try? VNImageRequestHandler(cgImage: big, options: [:]).perform([req])
  let t = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
  print("\(id)\t\(dark)\t\(t)")
}
