# M3 galaxy performance

| Measure | Where | Result |
|---|---|---|
| WebGL path runs, one draw call for 31,294 points | CI (SwiftShader) | Pass |
| Memory flat over 300 frames (< 5 MB growth) | CI | Pass |
| First load, gzip 9 | CI | 83.4 KB of 200 KB |
| three.js chunk, gzip 9 | CI | 128.0 KB of 180 KB |
| Chapter 1–2 data, gzip 9 | CI | 206.4 KB of 600 KB |
| Frame rate, desktop (≥ 55 fps) | Measured 2026-12-02: Apple M1 Ultra (Mac desktop), macOS 26.6.2, Chrome 158 headless with the GPU (ANGLE Metal), device scale 2, 5 s after the fly-in | **60.3 fps** at 1,440 px and at 375 px (the refresh cap); slowest frame 16.8 ms. A fast desktop: not a laptop or phone result |
| Frame rate, phone (≥ 30 fps) | Measured 2026-12-02 by the owner: iPhone (model not recorded), Safari, `?fps` on the `m3-closeout` preview, 2 s settle + 5 s | **60 fps** (the refresh cap); M3's last done-when item passes |

How to measure by hand: open the preview link, wait for the fly-in to end, run in the console
`let n=0,t=performance.now();(function f(){n++;performance.now()-t<5000?requestAnimationFrame(f):console.log(n/5,"fps")})()`
and record the device, browser and result here.
