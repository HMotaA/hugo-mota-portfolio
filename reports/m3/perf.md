# M3 galaxy performance

| Measure | Where | Result |
|---|---|---|
| WebGL path runs, one draw call for 31,294 points | CI (SwiftShader) | Pass |
| Memory flat over 300 frames (< 5 MB growth) | CI | Pass |
| First load, gzip 9 | CI | 83.4 KB of 200 KB |
| three.js chunk, gzip 9 | CI | 128.0 KB of 180 KB |
| Chapter 1–2 data, gzip 9 | CI | 206.4 KB of 600 KB |
| Frame rate, laptop (≥ 55 fps) | By hand | **Not measured yet** |
| Frame rate, mid-range phone (≥ 30 fps) | By hand | **Not measured yet** |

How to measure by hand: open the preview link, wait for the fly-in to end, run in the console
`let n=0,t=performance.now();(function f(){n++;performance.now()-t<5000?requestAnimationFrame(f):console.log(n/5,"fps")})()`
and record the device, browser and result here.
