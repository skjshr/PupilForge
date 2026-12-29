# What was measured

## 3D expressway in 0.2

Run `pupilforge --backend hip --city clear benchmark --count 512`. On an RX 9070 XT under Windows, the first three frames in a resident renderer took 237 ms. Repeating the same preview took a median 95 ms. Ranking 512 candidates from a prepared lighting basis took 11.7 ms. The complete operation including preparation, validation on other frames, full-size review and producing the comparison took 3.13 s. Geometry construction, shader compilation and host latency are excluded.

A separate test on frame 58 at 1080 × 1920 with 16 shutter samples compared returning every sample to the CPU against accumulating on the GPU. Each path was warmed once and measured three times in alternating order. Median trace and readback time fell from 433 ms to 281 ms. The two outputs matched bit for bit in RGB and depth in this run. The GPU returned 31.64 MiB in one transfer instead of 506.25 MiB in sixteen. These figures measure host transfer, not disk wear.

Streaming all 72 frames to a single H.264 MP4, including sensor processing, encoding, decode verification and hashing, took 65.9 s. No intermediate frames were saved. These timings compare two paths in PupilForge on the same hardware. There is no matched Blender or Unreal benchmark.

## Earlier dashcam study

Run `pupilforge --backend cpu benchmark --count 512` and repeat with `--backend hip` on a supported GPU. The bundled dashcam footage is the input. Engine startup, plate decode, HIP compilation, model latency, JPEG transport and MP4 export are excluded. Cold here means a new engine with no frame data cached. Warm timings show medians of three repeats. Optimization follows those previews in the same worker.

| Stage | Ryzen 9 5900X | Radeon RX 9070 XT |
| --- | ---: | ---: |
| First three-frame preview | 451 ms | 135 ms |
| Warm three-frame preview | 179 ms | 23.7 ms |
| Candidate scoring and selection | 39.4 ms | 9.4 ms |
| Whole optimization including validation and sheet | 6.14 s | 2.14 s |

Single Windows run, Python 3.12.9, NumPy 2.2.3, OpenCV 4.12. CPU and HIP use different image models. System load, driver and thermal state affect these numbers.

HIP also compares 64 settings on frame 12, scoring every preview pixel with identical settings. Median retrace took 33.47 ms. Reading the prepared basis took 1.19 ms. Maximum absolute difference of band mean luminance was 0.000029 on a 0–255 scale. Basis construction is excluded from that paired measurement. This is a single hot operation. There is no Blender or Unreal comparison here.

The search uses frames 1, 12 and 21, refines a seeded sample and reranks up to 49 candidates at increased sampling density. CPU uses approximate luma samples and HIP uses every pixel for reranking. Up to four finalists including the baseline are rendered on frames 5–7 and 16–18. Per-band clipping, minimum edge retention and extra interframe change bound the choice. One additional 1080 × 1920 check can veto it. A checked take can still have visual artifacts outside the sampled frames.
