# What was measured

## City35 · sliding a motion preview

One resident RX 9070 XT on Windows, HIP, 612,562 triangles, 12 tiles at 180 × 320, two samples per pixel. All numbers are median milliseconds for six requests per cell. The timer surrounds `tasks.result`, including the sensor, JPEG and Base64. It excludes startup and transport. The CPU and GPU were also running tests. Use the numbers to estimate the cost of repeating work on this setup.

| Operation | Clear, previous | Clear, reuse | Wet, previous | Wet, reuse |
| --- | ---: | ---: | ---: | ---: |
| Step one frame | 278 | 109 | 623 | 136 |
| Change exposure | 255 | 88 | 672 | 78 |

The control used the [previous preview routine](https://github.com/skjshr/PupilForge/blob/44de015853316d49cf992d6ed76630a6a250b2a1/pupilforge/engine.py) with the same [City35 scene and shaders](city.md#city35--water-in-the-wheel-tracks) in the same process. For each glass setting, first request frames 166–177 with [the boulevard settings](city.md#city24--wet-pavement-and-car-reflections). Alternate the start between frames 167 and 166 six times, resetting EV to +0.025 on each step. After every step regrade the same 12 frames at −0.19 EV. Run the control sequence first and the new implementation second, clearing the history before each sequence. All 24 JPEG payloads matched byte for byte.

Only one new view needs tracing per step, and changing EV or bloom density reuses the stored lighting. [Motion previews](agents.md#check-motion) keep the last 12 lit views in memory. The optimization does not reduce the work for a first look or an MP4 export. No measurement of physical SSD writes or comparison with a different renderer was made.

## City34 · exporting only the braking interval

One warm HIP export on Windows with an RX 9070 XT took **1.015 s** for frames 169–192 of the [clear boulevard](city.md#city34--braking-and-the-mirror-check). The 360 × 640 MP4 was 1,086,740 bytes. The run used 5 samples per pixel and the [boulevard look](city.md#city24--wet-pavement-and-car-reflections). Timing includes FFmpeg, decoding for verification and hashing. It excludes scene loading, compilation and the preceding preview. This is one local observation. Full-resolution exports use a different workload.

The [interval switch](agents.md#render-a-short-interval) skips 168 frames. Each selected frame still uses the regular renderer and its absolute scene time. In a separate check on the City33 scene, the last 24 RGB frames streamed from a full 192-frame run matched all 24 from an isolated interval byte for byte on HIP, both with clear glass and with rain. That check hashed frames in RAM before encoding. Independent H.264 encodes can have different pixels.

## City32 · replacing the wheel and hand

One resident HIP session on Windows with an RX 9070 XT alternated the [City31](https://github.com/skjshr/PupilForge/tree/327179b4727c8d936f0e8a9ec7eafb69eb9b3e61) and [City32](https://github.com/skjshr/PupilForge/tree/f5daf956e0a86ebd5fa7965fccf30df130f6214d) steering assemblies four times each. Each [replacement](agents.md#replace-the-wheel-and-hand-in-python) rebuilt the relaxed and braced meshes and transferred the new model. The test rendered frames 165, 184 and 192 through clear glass using the [boulevard settings](city.md#city24--wet-pavement-and-car-reflections). All four returns restored the offsets, revision and RGB bytes of all three frames.

| Eight alternating updates | Median |
| --- | ---: |
| Build and replace both poses | 520 ms |
| Three 360 × 640 previews, together | 223 ms |
| Elapsed time for an update and the three views | 743 ms |

Totals ranged from 637 to 1,331 ms under local load, including concurrent tests. This measures Python calls in a warm process. It excludes startup, compilation, file encoding, model inference and client transport. No frame sequence is required.

## City30 · replacing the district

In one warm Windows HIP session on an RX 9070 XT, the right side of the street alternated between the City29 and City30 builders three times each. Every call to [replace_buildings](agents.md#replace-the-buildings-in-python) rebuilt all static city blocks and their sign lights. The rest of the City30 scene stayed loaded. The source packed 598,236 triangles with the earlier district and 601,096 after restoration.

| Six alternating updates | Median |
| --- | ---: |
| Rebuild, pack and upload the district | 1,387 ms |
| Render the next three 360 × 640 previews together | 163 ms |
| Paired elapsed time including both operations | 1,540 ms |

The totals ranged from 1,368 to 1,741 ms. The clear-glass sheet used frames 86, 98 and 177. Each return restored the offsets, revision and RGB sheet byte for byte. This measures the resident Python API under local load, excluding startup, disk I/O, image encoding, client transport and model inference. The comparison stayed in memory. It does not measure a complete 1080 × 1920 export.

## City26 · replacing a vehicle

An RX 9070 XT on Windows alternated the City25 and City26 taxi builders five times in one warm HIP boulevard session. Each of the ten changes ran the builder, repacked the body and axles, replaced their device ranges and rendered frames 157 and 186 through `Engine.preview` at fast quality (360 × 640 each). The City26 street and lamp rig remained loaded. Each return to the original taxi restored the original offsets, revision and RGB sheet byte for byte.

| Local Python operation | Median |
|---|---:|
| Replace the taxi | 167.7 ms |
| Two subsequent frames and the contact sheet | 99.3 ms |
| Entire change and preview, measured together | 266.4 ms |

Full iterations ranged from 232.6 to 303.6 ms. The total uses paired times. This excludes the initial city build, program compilation, image encoding, file I/O, client transport and model inference. The previews stayed in memory. A full 1080 × 1920 movie uses a different sample budget.

For a similar experiment, use the [vehicle builder example](agents.md#replace-a-traffic-model-in-python) and time both calls with `time.perf_counter()`. The measured pair used the [previous taxi](https://github.com/skjshr/PupilForge/blob/61d25e0f7938b62ece4ebf0647c59e1ab5c5a800/pupilforge/taxi.py) and its City26 replacement. The example instead makes a small change to the installed taxi. For the camera controls, see [the boulevard settings](city.md#city24--wet-pavement-and-car-reflections).

## City24 · revising wet pavement

The interactive task here is to adjust the road in a clear-glass shot, then check the result at three times. An RX 9070 XT on Windows rendered frames 24, 98 and 185 at 1080 × 1920, with 16 samples per pixel. Both paths used the same compiled program. Each measurement covers the local preview call, including tracing, transfer, the camera response and assembly of the contact sheet. It excludes startup, compression, file I/O and MCP transport.

| Three-frame sheet | Median of seven requests |
|---|---:|
| Full scene traced again | 1179 ms |
| Reuse pixels where all samples missed the pavement | 675 ms |

One initial sheet took 1244 ms with the scene and program already loaded. The seven subsequent requests alternated which path ran first. They changed `road`, `pavement`, both controls together, or requested the `mirror` road pass. The ordinary full-image cache was cleared between calls to isolate the GPU reuse. Every output byte matched its full-trace counterpart. A separate HIP test compares the linear colour and depth planes before the camera response. Recompiling a shader can still change floating-point rounding across versions.

These results apply to repeated edits of the same views. A fresh view must trace all samples. A moving sequence also traces the full scene. This optimization uses up to 100.9 MiB of extra device memory and no frame files.

In City25 previews before the last taxi spray adjustment (revision `bd72e93b08e7d4f5`), the same seven comparisons took a median 1201 ms for a full trace and 670 ms for road reuse. Every pair of sheets matched byte for byte. The first three views took 1273 ms on a resident worker. This measures only the repeat edit described above.

## City23 in 0.21

On the Windows RX 9070 XT system below, the 1080 × 1920 clear clip took 114.01 s to trace, develop, encode, decode for validation and hash. The previous development take City22 took 141.81 s at the same resolution and 32 scene samples per pixel. Both were single runs with concurrent local testing, excluding engine startup. The two takes have different art and lighting. No image sequence was written.

To isolate one change, the following experiment switched only the BVH leaf test in two warm HIP programs. Both used the City23 geometry including the hand poses, before the final lighting and artwork pass. For each group, the programs alternated which one ran first. After one warmup, the median of five sums of `Motorway.render` wall times is shown. The sums include camera setup, trace and readback, excluding image development, encoding and comparison. The float32 colour and range outputs had matching hashes for every pair.

| Frames | Resolution | Samples | Read a flag at every node | Compare index with first leaf |
| --- | --- | ---: | ---: | ---: |
| 24, 62, 97, 166, 192 | 360 × 640 | 5 | 109.2 ms | 87.0 ms |
| 22, 63, 113, 180 | 1080 × 1920 | 16 | 1490.7 ms | 1182.2 ms |

The heap uses a complete binary tree. Slot zero now records the first leaf so the shader can choose a child without a dependent load of the parent flag. When testing custom shaders or a CPU library, keep the geometry packer and traversal from the same version. This is an internal optimization on one GPU. It does not measure another renderer.

## Commercial district in 0.20

City21 has 521,380 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 13.99 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 187.44 ms |
| Repeat those frames with cached lighting, median of three | 14.77 ms |
| Rank 512 settings with prepared lighting | 11.88 ms |
| Optimize including preparation and validation | 1.30 s |
| First clay preview of frames 24, 98 and 192 including compilation | 3.66 s |
| First full-resolution crop, frame 185 | 593.42 ms |
| Pan over the same frame, median of 11 | 0.23 ms |
| Pan and change exposure, median of 11 | 14.29 ms |
| Clear glass, 192 frames including encoding and verification | 70.50 s |
| Wet glass and wipers, 192 frames including encoding and verification | 78.19 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search with default material settings. The crop tests use the release settings. The [City21 commands](https://github.com/skjshr/PupilForge/blob/v0.20.0/docs/city.md#commercial-district--city21) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. The CPU wheel build overlapped the clear export. No other GPU tests were launched during either export. These are wall times for one run, with different scenery from the previous version. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.71 ms | 0.71 ms |
| Pan and change the grade | 41.56 ms | 39.77 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Motion preview with GPU and CPU overlap

For the [12-frame preview](agents.md#check-motion), the HIP caller traces the next view while a single host worker develops the last one. On wet glass, the HIP caller also runs the windshield stage. The host handles the atmosphere, preparation for that stage and final image development. A single pending result per stage bounds the queue.

| 12 new views per request | Sequential | Overlapped |
| --- | ---: | ---: |
| Clear glass | 172.99 ms | 111.64 ms |
| Wet glass | 295.69 ms | 247.43 ms |

The controls are the release settings. Request `quality="motion"` with `[f+i for f in range(82,130,4)]` for each `i` from 0 to 4. The values are medians for those five calls. Each tile is 180 × 320 at two samples per pixel. Both paths used the same resident HIP renderer, alternating which path ran first. The sequential control rendered the individual frames through the original preview loop. Each pair of assembled RGB sheets matched byte for byte. These times include tracing, sensor processing and assembly in memory. JPEG compression and transport are excluded. Choosing a full-resolution crop still triggers a separate trace on the first request.

## Commercial district in 0.19

City20 has 506,684 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 10.64 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 181.47 ms |
| Repeat those frames with cached lighting, median of three | 13.36 ms |
| Rank 512 settings with prepared lighting | 10.18 ms |
| Optimize including preparation and validation | 1.17 s |
| First clay preview of frames 24, 98 and 192 including compilation | 2.46 s |
| First full-resolution crop, frame 185 | 571.90 ms |
| Pan over the same frame, median of 11 | 0.09 ms |
| Pan and change exposure, median of 11 | 12.92 ms |
| Clear glass, 192 frames including encoding and verification | 73.80 s |
| Wet glass and wipers, 192 frames including encoding and verification | 109.10 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search with default material settings. The crop tests use the release settings. The [City20 commands](https://github.com/skjshr/PupilForge/blob/v0.19.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Integration tests overlapped the clear export. A second HIP worker rendered the three off-axis checks during the wet export. Times under load do not isolate the effect of the smaller HIP work groups. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.91 ms | 0.64 ms |
| Pan and change the grade | 44.39 ms | 40.24 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Checking motion across twelve frames

Use [motion preview](agents.md#check-motion) for framing. In one resident HIP worker, request the release settings and shift a 12-frame selection by one frame on each call. For offset `i` from 0 to 4, use `[f+i for f in range(82,130,4)]`. The table gives medians of those five calls, including the trace, sensor processing and sheet assembly in RAM. Each tile is 180 × 320, two samples per pixel. JPEG compression and client transport are excluded.

| 12 new views per request | Clear glass | Wet glass |
| --- | ---: | ---: |
| Motion preview | 192.81 ms | 293.89 ms |

For a separate scheduling experiment, the previous city shader traced frames 24, 98 and 185 at 1080 × 1920 with 16 samples per pixel. The median total trace time over three trials fell from 1282.0 ms to 1150.2 ms using 8 × 4 work groups instead of 16 × 8. RGB and distance agreed bit for bit on this device. These measurements exclude post-processing and encoding. The new shot has different geometry and shading. The complete clear export took longer than the previous release on this run.

## Commercial district in 0.18

City19 has 500,854 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 12.40 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 189.22 ms |
| Repeat those frames with cached lighting, median of three | 18.04 ms |
| Rank 512 settings with prepared lighting | 11.72 ms |
| Optimize including preparation and validation | 1.31 s |
| First clay preview of frames 24, 98 and 192 including compilation | 2.26 s |
| First full-resolution crop, frame 185 | 589.56 ms |
| Pan over the same frame, median of 11 | 0.12 ms |
| Pan and change exposure, median of 11 | 13.21 ms |
| Clear glass, 192 frames including encoding and verification | 71.77 s |
| Wet glass and wipers, 192 frames including encoding and verification | 76.39 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search with default material settings. The crop tests use the release settings. The [City19 commands](https://github.com/skjshr/PupilForge/blob/v0.18.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included integration tests during export. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.69 ms | 1.41 ms |
| Pan and change the grade | 40.96 ms | 41.09 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Material changes without recompilation

Start one clear boulevard engine and hold frames 63, 98 and 185 at 360 × 640 with the release settings. Change one material at a time to 0.21, restoring the others to their release values each time. Preview the comparison against the held row. Four individual calls took 171 ms for pavement, 156 ms for glazing, 167 ms for cabin and 153 ms for clearcoat. They traced new rays with the resident program. Restoring the original values reproduced the original RGB bytes. These are single observations inside `Engine.preview`, excluding transport and JPEG encoding.

### Sharing a full-size street view between two grades

At the final check of an optimization, a candidate and its baseline have the same time, road, lens and materials. They share one trace and the atmospheric pass. Wet glass still gets two independent windshield evaluations. If the search retains the baseline before reaching this check, there is no second full-size image to save.

| Two images of frame 185 at 1080 × 1920 | Separate traces | Shared trace |
| --- | ---: | ---: |
| Clear glass | 1194 ms | 641 ms |
| Wet glass | 1539 ms | 886 ms |

We compared two calls to `Engine.render` with `search._city_pair` in the order A B B A A B, taking the median of three trials per method and glass setting. The first image used the release values. The second used EV 0.165, density 0.96, film 0.77, sparkle 1.17 and reflection 0.68. Each pair matched the independently rendered images byte for byte. The [optional HIP test](../tests/test_city.py) exercises this path on two further grades. Timings cover the full-size pair alone, excluding candidate selection.

## Commercial district in 0.17

City18 has 494,834 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 15.25 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 220.00 ms |
| Repeat those frames with cached lighting, median of three | 15.51 ms |
| Rank 512 settings with prepared lighting | 11.25 ms |
| Optimize including preparation and validation | 2.26 s |
| First clay preview of frames 24, 98 and 192 including compilation | 3.47 s |
| First full-resolution crop, frame 185 | 655.80 ms |
| Pan over the same frame, median of 11 | 0.09 ms |
| Pan and change exposure, median of 11 | 13.63 ms |
| Clear glass, 192 frames including encoding and verification | 73.07 s |
| Wet glass and wipers, 192 frames including encoding and verification | 78.85 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City18 commands](https://github.com/skjshr/PupilForge/blob/v0.17.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included integration tests during export. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.97 ms | 0.82 ms |
| Pan and change the grade | 43.01 ms | 44.99 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Recompiling the lighting shader

One experiment kept `shadeSimple` out of line on the HIP device. On a 490,766-triangle development scene, compiling the lighting shader in alternating order (A B B A A B) took 10.56, 11.18 and 9.76 seconds for the original, and 8.50, 7.86 and 6.88 seconds for the new variant. The median fell by about 26%.

There was a small cost when the shader was already loaded. On a 495,026-triangle intermediate scene, six trials per variant at 16 samples per pixel on frames 24, 63, 98 and 176 gave medians of 1.384 and 1.409 seconds per group. The depth and developed RGB bytes matched. The maximum difference in linear colour was 1.2 × 10⁻⁷. These are local development comparisons. The table above measures the shipped scene.

## Commercial district in 0.16

City17 has 490,766 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 14.88 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 192.72 ms |
| Repeat those frames with cached lighting, median of three | 15.90 ms |
| Rank 512 settings with prepared lighting | 10.52 ms |
| Optimize including preparation and validation | 1.77 s |
| First clay preview of frames 24, 98 and 192 including compilation | 2.70 s |
| First full-resolution crop, frame 185 | 600.45 ms |
| Pan over the same frame, median of 11 | 0.11 ms |
| Pan and change exposure, median of 11 | 12.93 ms |
| Clear glass, 192 frames including encoding and verification | 66.97 s |
| Wet glass and wipers, 192 frames including encoding and verification | 79.37 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City17 commands](https://github.com/skjshr/PupilForge/blob/v0.16.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included a native build and integration tests during export. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.83 ms | 0.86 ms |
| Pan and change the grade | 42.03 ms | 42.06 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### How much does overlapping three previews save?

For a clear, full-quality request the GPU can trace a second pose on the calling thread while one host worker develops the first. The measurement used frames 63, 98 and 185 with crop `[230,884,520,418]`. Each request started with an empty proof cache and the same HIP scene resident. For the serial control, `_prepare_proofs` returned the current clear pose key and an empty dictionary, leaving all tracing and development to the single-frame path. Both modes used the same GPU, shader, traffic and sample count.

| Full-quality preview | Three times in ms | Median |
| --- | --- | ---: |
| Serial | 1484.60, 1485.10, 1486.61 | 1485.10 ms |
| Overlap | 1145.23, 1145.30, 1186.39 | 1145.30 ms |

The order was serial, overlap, overlap, serial, serial, overlap. The median elapsed time fell by 22.9%. All six contact sheets matched byte for byte. Each retained 1080 × 1920 image also matched an independent single-frame render. A cold process still has to load the city and compile its shaders. The optimization applies to uncached clear HIP previews with two or three missing retained poses. The single-frame, wet, clay and export paths have separate costs.

An independent compiler experiment used the 489,072-triangle City16 scene with six alternating builds in the same order. Omitting the unused glass entry point from the city modules lowered median first clay draw including compilation at 640 pixels high from 3.76 s to 2.97 s. The lit measurement moved from 14.23 s to 14.25 s. There was no measurable gain for that path. RGB, depth and camera buffers matched across ten lit and clay comparisons.

## Commercial district in 0.15

City16 has 489,072 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 17.82 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 171.43 ms |
| Repeat those frames with cached lighting, median of three | 11.51 ms |
| Rank 512 settings with prepared lighting | 9.92 ms |
| Optimize including preparation and validation | 1.65 s |
| First clay preview of frames 24, 98 and 192 including compilation | 3.18 s |
| First full-resolution crop, frame 185 | 550.98 ms |
| Pan over the same frame, median of 11 | 0.11 ms |
| Pan and change exposure, median of 11 | 12.68 ms |
| Clear glass, 192 frames including encoding and verification | 87.47 s |
| Wet glass and wipers, 192 frames including encoding and verification | 84.61 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City16 commands](https://github.com/skjshr/PupilForge/blob/v0.15.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included a native build, package checks and integration tests. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.78 ms | 2.09 ms |
| Pan and change the grade | 40.39 ms | 71.69 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Switching glass in a resident city

On the same HIP machine, an already running Python process needed 3.52 s to set up a second engine with the compiler cache warm. During the export run, switching the existing engine from clear to wet took 33.32 ms including cache eviction, before tracing the first wet view. These two measurements used separate runs on a shared PC. The road and buildings remain on the GPU. Switching discards previous light buffers, so the first image after a switch costs a fresh draw.

For a reproducibility check, request frames 24, 98 and 185 with crop `[245,760,590,602]` at the release settings. Hold a clear preview, switch to wet and compare. Then switch back. The wet row was byte-identical to a separately constructed wet engine and the second clear result matched the first. This comparison uses RGB pixels before JPEG encoding. The selected rectangle keeps the three panels below the contact sheet's 1800-pixel width limit. See [MCP and Python instructions](agents.md#switch-windshields).

## Commercial district in 0.14

City15 has 478,117 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 16.53 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 175.51 ms |
| Repeat those frames with cached lighting, median of three | 12.25 ms |
| Rank 512 settings with prepared lighting | 10.20 ms |
| Optimize including preparation and validation | 1.73 s |
| First clay preview of frames 24, 98 and 192 including compilation | 3.95 s |
| First full-resolution crop, frame 185 | 571.32 ms |
| Pan over the same frame, median of 11 | 0.10 ms |
| Pan and change exposure, median of 11 | 13.21 ms |
| Clear glass, 192 frames including encoding and verification | 73.23 s |
| Wet glass and wipers, 192 frames including encoding and verification | 71.34 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City15 commands](https://github.com/skjshr/PupilForge/blob/v0.14.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included a native build, package checks and integration tests. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.405 to +0.505 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.69 ms | 0.71 ms |
| Pan and change the grade | 42.50 ms | 45.22 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

### Compilation tradeoff

The HIP compiler now shares one copy of the secondary-ray path. On a development snapshot with 467,817 triangles, this reduced first-time shader compilation from 17.60 s to 9.12 s. Frames 24, 98 and 185 matched in float colour and depth at 640 and 1920 high. The three full-resolution draws took about 2.3% longer. The change favours frequent shader edits and short takes. The main table above measures the released geometry, including a fresh process.

## Commercial district in 0.13

City14 has 461,105 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 23.88 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 175.23 ms |
| Repeat those frames with cached lighting, median of three | 15.88 ms |
| Rank 512 settings with prepared lighting | 12.06 ms |
| Optimize including preparation and validation | 1.63 s |
| First clay preview of frames 24, 98 and 192 including compilation | 3.31 s |
| First full-resolution crop, frame 185 | 517.03 ms |
| Pan over the same frame, median of 11 | 0.12 ms |
| Pan and change exposure, median of 11 | 15.65 ms |
| Clear glass, 192 frames including encoding and verification | 59.74 s |
| Wet glass and wipers, 192 frames including encoding and verification | 73.23 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City14 commands](https://github.com/skjshr/PupilForge/blob/v0.13.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. Other work on the machine included a native build, package checks and integration tests. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.38 to +0.48 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Three full-resolution crops

Use a resident engine and request frames 63, 98 and 185 together at the release settings. Start with `[230,884,520,418]` and apply the same 11 offsets as in the single-frame test. For the second series use 89% of the original density and add `0.011 * (i + 1)` EV to the original exposure.

| Median per request, all three crops | Clear glass | Wet glass |
| --- | ---: | ---: |
| Pan | 0.87 ms | 1.00 ms |
| Pan and change the grade | 47.20 ms | 53.71 ms |

The first request populates up to three full frames in RAM, about 160 MiB for the retained layers and developed images. The table measures warm `Engine.preview` calls, excluding JPEG and transport. The test disabled ray tracing during both series and checked the final panels against independent full renders. Every byte matched in both scenes. Changes to lens or road roughness still require new rays. Changing film, sparkle or glass reflections invalidates a wet preview.

## Commercial district in 0.12

City13 has 449,185 triangles. The preview timings use a resident engine. Preparation and compilation are listed separately. The cached preview reuses the same light buffers, so a moving camera costs more.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 18.61 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 163.96 ms |
| Repeat those frames with cached lighting, median of three | 11.70 ms |
| Rank 512 settings with prepared lighting | 12.04 ms |
| Optimize including preparation and validation | 1.61 s |
| First clay preview of frames 24, 98 and 192 including compilation | 2.49 s |
| First full-resolution crop, frame 185 | 490.05 ms |
| Pan over the same frame, median of 11 | 0.09 ms |
| Pan and change exposure, median of 11 | 48.62 ms |
| Clear glass, 192 frames including encoding and verification | 78.72 s |
| Wet glass and wipers, 192 frames including encoding and verification | 125.03 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City13 commands](https://github.com/skjshr/PupilForge/blob/v0.12.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. The exports ran alongside a native build and integration tests. Times under load do not isolate the cost of the new materials. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.45 to +0.55 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

### Isolating the HIP traversal

With the same City13 shader, compare the previous explicit per-ray stack to the new mask of pending siblings. Only the traversal changes. Keep the meshes resident. For each row run the two implementations once to warm up, then time each frame group in ABBA order for the first row and BA order for the last two. Times sum the `Motorway.render` calls over the listed frames. They include scene updates and readback, excluding atmospheric filtering, development, droplet optics and encoding. Compare hashes of the float colour and depth arrays before further processing. Both arrays matched for every view.

| Scene and frame numbers | Sampling | Stack | Mask |
| --- | --- | ---: | ---: |
| Clear 24, 63, 98, 148, 186 | 1080 × 1920, 16 samples | 1.6482 s | 1.4876 s |
| Wiper geometry 1, 39, 98, 184 | 720 × 1280, 10 samples | 0.4380 s | 0.3992 s |
| Clay 24, 98, 186 | 360 × 640, 6 samples | 0.0392 s | 0.0350 s |

The first row uses the median per implementation. The others are single timed passes. These are short local measurements. They do not establish end-to-end speedups over other renderers.

The full-quality wet pass now supplies one lighting layer to the droplet kernel instead of three. At 1080 × 1920 the lighting argument went from 74,649,600 to 24,883,200 bytes per frame. With the same input buffers, single-layer and three-layer calls produced identical linear RGB at frames 24, 98 and 185. The other two layers remain available to the CPU for development. The fast display and search modes still use all three on the GPU.

## Commercial district in 0.11

City12 has 422,263 triangles. The lit and clay HIP programs compile separately. The first preview with `clay=true` pays the cost of preparing the second program. The same worker can then switch between the two without recompiling. Lighting changes in the shader source require a new program.

The following measurements are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9. Times include Python work. They describe different operations and should not be used as interchangeable frame rates.

| Task | Wall time |
| --- | ---: |
| Fresh process from first import to ready HIP city engine | 19.02 s |
| First lit preview of frames 24, 99 and 182 at 360 × 640 | 171.50 ms |
| Repeat those frames with cached lighting, median of three | 12.93 ms |
| Rank 512 settings with prepared lighting | 11.31 ms |
| Optimize including preparation and validation | 1.74 s |
| First clay preview of frames 24, 98 and 192 including compilation | 2.46 s |
| First full-resolution crop, frame 185 | 636.86 ms |
| Pan over the same frame, median of 11 | 0.08 ms |
| Pan and change exposure, median of 11 | 56.12 ms |
| Clear glass, 192 frames including encoding and verification | 71.08 s |
| Wet glass and wipers, 192 frames including encoding and verification | 96.48 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for the lit previews and search. The [City12 commands](https://github.com/skjshr/PupilForge/blob/v0.11.0/docs/city.md) reproduce the export settings. The two 1080 × 1920 exports streamed to FFmpeg without an image sequence. The clear render overlapped CPU checks and the wet render overlapped GPU tests. These are elapsed times from the production run under load. They do not isolate the cost of the new shaders. Driver and operating system writes were not measured.

For the crop test start with `[210,903,610,396]` at release settings. Use offsets `(-i,+i)` for i from 0 through 10, then repeat with exposure from +0.48 to +0.58 in steps of 0.01 EV. Every fixed-exposure crop and the final regraded crop matched the same region of a full render byte for byte. Rendering a different time or changing the lens requires new rays.

## Commercial district in 0.10

City11 packs 409,895 triangles. The first 48 frames follow the driver's gaze into the right mirror and back. At 24 fps, the commercial district now spans 8 seconds. The 6-second expressway is unchanged in length. Timings are from one Windows PC with a Ryzen 9 5900X, Radeon RX 9070 XT, ROCm 7 and CPython 3.12.9.

| Task | Wall time |
| --- | ---: |
| Fresh process, first import to ready HIP city engine | 22.73 s |
| First preview of frames 24, 99 and 182 at 360 × 640 | 172.93 ms |
| Repeat the same frames with cached lighting, median of three | 13.18 ms |
| Rank 512 settings with prepared lighting | 11.11 ms |
| Optimize including preparation and validation | 1.65 s |
| First full-resolution crop, frame 185 | 509.89 ms |
| Pan over the same frame, median of 11 | 0.09 ms |
| Pan and regrade that frame, median of 11 | 51.86 ms |
| Clear glass, 192 frames including encoding and verification | 57.19 s |
| Wet glass with wipers, 192 frames including encoding and verification | 69.22 s |

Use `pupilforge --backend hip --city boulevard benchmark --count 512` for preview and search. For exports, use the [City11 commands](https://github.com/skjshr/PupilForge/blob/v0.10.0/docs/city.md). The clear export overlapped a native build and a wheel test. The wet export overlapped the HIP tests. The two exports sent frames to FFmpeg through a pipe. Neither required an image sequence. Driver and operating system writes were not measured.

For the crop timing, use a 610 × 396 rectangle starting at (210, 903) at the release settings. Move one pixel left and one down on each iteration. Repeat with +0.01 EV per iteration. Pan-only crops and the final regraded crop matched the corresponding full renders byte for byte. The cached numbers only apply to the same pose and geometry. A change to the lens or the scene requires tracing new rays.

## Commercial district in 0.9

City10 packs 335,535 triangles. Windows 11, Ryzen 9 5900X, RX 9070 XT, ROCm 7 and CPython 3.12.9. These are local observations. A renderer on another machine, with different fonts or drivers, may give different results.

| Task | Wall time |
| --- | ---: |
| Fresh process, from the first import to a ready HIP city engine | 15.41 s |
| First three-frame preview in that engine | 147.64 ms |
| Repeat those frames, median of three | 11.24 ms |
| Rank 512 settings with prepared lighting data | 9.96 ms |
| Optimize including preparation and validation | 1.55 s |
| First full-resolution crop, frame 137 | 482.21 ms |
| Pan on that same frame, median of 11 | 0.09 ms |
| Pan and regrade without retracing, median of 11 | 49.80 ms |
| Clear, 144 frames including encoding and verification | 41.13 s |
| Rain and wipers, 144 frames including encoding and verification | 53.63 s |

Run `pupilforge --backend hip --city boulevard benchmark --count 512` to measure previews and search. For crops follow the 0.4 method below with [the City10 settings](https://github.com/skjshr/PupilForge/blob/v0.9.0/docs/city.md) and raise exposure from +0.505 to +0.605 EV. The exports use those City10 settings at 1080 × 1920, 24 fps. The wet export overlapped a CPU library build and a wheel check. The encoder receives raw frames through a pipe. The application writes no intermediate sequence. System and driver writes were not measured.

### Static scene traversal

The road and buildings now choose the median split axis with the smallest sum of child surface areas weighted by triangle count. On a development scene with 335,115 triangles, we compared the earlier longest-axis rule with this rule over all 15 levels. Both variants used identical triangles, lights, poses and shaders, warm GPU buffers and 16 samples per pixel. The timer covered `Motorway.render` for clear frames 19, 58 and 144 at height 1920, lens 1.159, road 1.04. Per-pair totals in ms, reversing order on even pairs:

| Pair | Longest axis | Area weighted |
| --- | ---: | ---: |
| 1 | 1106.98 | 1008.83 |
| 2 | 1126.93 | 1010.77 |
| 3 | 1122.09 | 1009.52 |
| 4 | 1109.80 | 1038.07 |
| 5 | 1115.09 | 1187.25 |

Median time for these three traces fell by 9.4%. The extra CPU build work took 590 ms. On HIP, CPU scene preparation now runs alongside shader compilation. Traversal order can change the winner at tied or nearly tied intersections. Across the three developed frames, 653 of 6,220,800 pixels changed, by at most four code values per channel. The table isolates the acceleration structure. Other scene and shader changes also affect total export time.

## Overlapping city passes in 0.8.1

For wet city exports at heights of 1280 and 1920, the GPU can trace the next street view while one CPU worker prepares the current frame's atmosphere and glass inputs. HIP calls remain on the calling thread. The change keeps an additional street view in memory and requires no intermediate image files. It does not change clear glass, single frames or the 640-pixel preview.

On the 0.8 machine below, a warm session traced City09 frames 1–10 at 1080 × 1920 into a SHA-256 sink without FFmpeg. The runs used the same engine and alternated the original 0.8.0 and revised `_stream_frames` functions in A/B/B/A order, in two sessions. The input was [the City09 wet preset](https://github.com/skjshr/PupilForge/blob/v0.8.1/docs/city.md#commercial-district--city09) with one warm-up render of frame 1 per session.

| Implementation | Session 1 (s) | Session 2 (s) | Median across six runs (s) |
| --- | --- | --- | ---: |
| 0.8.0 | 5.2974, 6.7296 | 5.2594, 5.4186, 5.3811, 5.2180 | 5.339 |
| 0.8.1 | 6.1191, 4.8751 | 3.7538, 3.8400, 3.6972, 3.6840 | 3.797 |

All twelve streams matched. The median elapsed time fell by 29% for this short test, with a slowdown on the first pair. In a separate full export, 144 frames took 58.80 s including FFmpeg, verification and hashing. The MP4 matched [City09-wet.mp4](https://github.com/skjshr/PupilForge/releases/download/v0.8.0/City09-wet.mp4) byte for byte. That full export and the 104.20 s observation below ran with different background loads. Use the paired test to assess the change.

## Commercial district in 0.8

City09 has 331,165 packed triangles. The following observations come from a Windows 11 machine with a Ryzen 9 5900X, RX 9070 XT, ROCm 7 and CPython 3.12.9. Run `pupilforge --backend hip --city boulevard benchmark --count 512` to repeat the first four rows. Startup and program compilation are outside that timer.

| Task | Wall time |
| --- | ---: |
| First three-frame preview, after scene construction | 186.30 ms |
| Repeat those frames, median of three | 12.41 ms |
| Rank 512 settings on prepared data | 9.44 ms |
| Optimize including preparation and checks | 1.79 s |
| First full-resolution crop on frame 137 | 534.26 ms |
| Move that crop, median of 11 calls | 0.10 ms |
| Move the crop and adjust exposure, median of 11 | 56.53 ms |
| Trace and encode 144 frames with clear glass | 54.95 s |
| Trace and encode 144 frames with wet glass | 104.20 s |

Use the [settings for City09](https://github.com/skjshr/PupilForge/blob/v0.8.1/docs/city.md#commercial-district--city09) for the last five rows. See the crop procedure under 0.4 below, starting the regrade at +0.455 EV. Panning reuses a rendered picture. Regrading reuses light transport. Changing the lens or geometry needs fresh traces. Both exports stream 1080 × 1920 RGB frames to FFmpeg. The clear export overlapped a native build and the wet export overlapped tests. The two releases use different geometry, optics and lighting, so their timings are not a controlled comparison. Neither disk endurance nor OS and driver cache writes were measured.

### Shader iteration

On this device, a [Python shader swap](agents.md#edit-a-city-shader-in-python) that changed the road highlights took 13.13 s to compile and validate. A proof comparing frames 15 and 50 against their original images took 95.7 ms. Going back to the original shader while it was still cached took 22.5 ms including validation. Meshes and the sign atlas stayed resident. This experiment used a development build during City09 tuning. A failed compile retained the previous revision and gave an identical comparison. The HIP compiler cache in PupilForge holds up to three programs in the process. Returning to a program that has been evicted incurs a recompile.

## Commercial district in 0.7

City08 packs 306,637 triangles, including shared meshes and the speedometer variants. Observed on Windows 11 with a Ryzen 9 5900X, RX 9070 XT, ROCm 7 and CPython 3.12.9. Run `pupilforge --backend hip --city boulevard benchmark --count 512` after setup for the first four rows. The timer starts with the scene resident, after device startup, geometry construction and shader compilation.

| Workload | Time |
| --- | ---: |
| First three-frame proof in a loaded session | 160.09 ms |
| Repeat the same proof, median of three | 14.57 ms |
| Rank 512 optical settings on a prepared lighting basis | 10.91 ms |
| Entire optimization, including preparation and checks | 1.66 s |
| First full-resolution trace for the crop, frame 137 | 547.03 ms |
| Move the crop on that frame, median of 11 | 0.08 ms |
| Change exposure and move the crop, median of 11 | 55.27 ms |
| Clear, trace and encode all 144 frames | 45.30 s |
| Rain and wipers, trace and encode all 144 frames | 79.72 s |

Part of the wet export overlapped a test run. The single-frame checks use the [release parameters](https://github.com/skjshr/PupilForge/blob/v0.7.0/docs/city.md#commercial-district--city08) and the crop procedure described under 0.4, increasing exposure from +0.08 to +0.18 EV. Panning only slices an existing image. Regrading reuses linear light. Neither figure measures a new scene or a change to the camera. Both silent 1080 × 1920 exports render fresh frames into an FFmpeg pipe. No intermediate sequence is saved. Driver and system writes were not measured.

## 3D expressway in 0.6

City07 contains 306,380 packed triangles. These times come from one Windows 11 workstation with a Ryzen 9 5900X, RX 9070 XT, ROCm 7 and CPython 3.12.9. They exclude startup, compilation, scene construction and transport to a client. Another local CPU workload overlapped part of the run. Timings are indicative.

| Operation on HIP | Observed time |
| --- | ---: |
| First three clear previews, 360 × 640 each | 180.67 ms |
| Repeat those frames from RAM, median of three | 12.23 ms |
| Score 512 settings on a prepared basis | 10.99 ms |
| End-to-end optimization and checks | 1.08 s |
| Three clay previews, frames 51, 84, 144 at lens 1.063 | 59.81 ms |
| First full-resolution crop of frame 137 | 474.32 ms |
| Pan over the cached frame, median of 11 crops | 0.08 ms |
| Regrade and return a crop, median of 11 | 48.74 ms |
| Trace, develop, encode and verify 144 clear frames | 43.28 s |
| Trace, develop, encode and verify 144 wet frames | 72.77 s |

Run `pupilforge --backend hip --city clear benchmark --count 512` for the first four rows. Use the [City07 settings](city.md) for the images and videos, and the 0.4 crop procedure below. Each video is 1080 × 1920 at 24 fps. The cache-hit measurements reuse existing light transport. The export times include fresh traces.

### CPU traversal comparison

Both builds used the same City07 geometry, camera, shading, 24 workers and MinGW-w64 g++ 5.3.0 with `-O3 -march=native -fno-math-errno`. Only the box test and BVH traversal changed. The baseline uses the 0.5 slab min/max and always retests a popped node. The new CPU path uses comparisons for finite bounds and skips the retest while the closest distance is unchanged. The GPU retains native min/max.

| Motorway.render workload | Baseline | Updated | Ratio |
| --- | ---: | ---: | ---: |
| 360 × 640, 5 samples, total for frames 12, 51, 134 | 2.635 s | 1.153 s | 2.29× |
| 90 × 160, 1 sample, all 144 frames | 2.738 s | 1.296 s | 2.11× |
| 1080 × 1920, 16 samples, frame 51 | 20.603 s | 9.252 s | 2.23× |

The first row is the median over five alternating pairs after warm-up. The other rows are single pairs. All float32 RGB and depth buffers were bit-identical across the two CPU builds in these tests. A separate native preview of three lit frames at a new focal length took 1.25–1.47 s including development. Other renderers and total SSD writes were outside this comparison.

## 3D expressway in 0.5

City06, same hardware as 0.4, one Windows session, after scene construction. This is a 144-frame shot with 298,254 packed triangles. Reproduce the first four rows with `pupilforge --backend hip --city clear benchmark --count 512`. The remaining rows used the [0.5 example settings](https://github.com/skjshr/PupilForge/blob/v0.5.0/docs/city.md).

| Operation | Observed time |
| --- | ---: |
| First three clear previews at 360 × 640 | 180 ms |
| Same frames, median of three repeats | 15.60 ms |
| Score 512 settings on a prepared basis | 10.67 ms |
| End-to-end optimization and checks | 1.20 s |
| First full-resolution crop on frame 137 | 557 ms |
| Move crop on the same frame, median of 11 calls | 0.07 ms |
| Adjust exposure and return the crop, median of 11 calls | 58.06 ms |
| Trace, develop, encode and verify the clear MP4 | 44.52 s |
| Trace, develop, encode and verify the wet MP4 | 78.30 s |

The crop experiment follows the 0.4 procedure below. Parallel development of three full-size clear frames (51, 84, 144) matched a direct call to `sensor.image` followed by `sensor.grain` and 8-bit conversion. Only the current frame's random generator checkpoints are retained for regrading. The linear light buffers and output use the same bounded preview cache as 0.4.

The lens control changes primary rays. On the native CPU backend the three fast previews of frames 51, 84 and 144 took 3.04–3.29 seconds to render at a new focal length in this run. A return to the original framing after cache eviction produced identical pixels. Measurements exclude compilation and MCP transport. The camera, materials and geometry changed since 0.4, so the timings are different workloads. These tests do not establish an engine ranking.

## 3D expressway in 0.4

City05 runs for 144 frames at 24 fps. The scene contains 295,782 packed triangles including shared assemblies and instrument variants. The measurements below come from one Windows workstation with an RX 9070 XT, Ryzen 9 5900X, ROCm 7 and Python 3.12. They exclude process startup, shader compilation and geometry construction.

| Operation | Time |
| --- | ---: |
| First three clear frames at 360 × 640, in a resident session | 185 ms |
| Same three views, median of three repeats | 13.61 ms |
| Score 512 settings on a prepared basis | 10.8 ms |
| End-to-end optimization including checks and proof | 1.25 s |
| First crop of the 1080 × 1920 clear frame | 628 ms |
| Move the 610 × 396 crop on the same frame, median of 11 calls | 0.11 ms |
| Change exposure of that frame and return the crop, median of 11 calls | 104 ms |
| Stream, encode and verify the clear 144-frame example | 45.72 s |
| Stream, encode and verify the wet 144-frame example | 91.96 s |

The first four rows use `pupilforge --backend hip --city clear benchmark --count 512` at default settings. The crop and exports use the [published grade](city.md). In one Python session, call `engine.preview([137], values, crop=[210-i,903+i,610,396])` for i from 0 to 10. For the regrade, increase exposure by 0.01 EV per call. The timings measure the renderer through proof assembly. JPEG encoding, client transport and model inference are outside the timer.

Moving the crop reuses the finished image. Exposure changes reuse two float RGB layers. The three retained arrays take 53.4 MiB. The crops and the last exposure change matched slices from independent full renders byte for byte. A different frame or road setting replaces the cache. Wet views, batch export and other sessions bypass it. Panning speed says nothing about tracing a new view.

For the exports, the driver, scenery, timing and camera path differ from 0.3. Both renders used a guard that fails on any call to the plate reader or the test track. The renderer pipes RGB into FFmpeg without saving intermediate images. The test does not measure system or driver writes, SSD endurance or relative performance against other engines.

## 3D expressway in 0.3

Windows, RX 9070 XT, Ryzen 9 5900X and Python 3.12. These are observations on one workstation. Timings start after scene construction and shader compilation.

| Operation | Measurement |
| --- | ---: |
| Repeated preview of three clear views at 360 × 640 | 12.9–31.5 ms |
| Score and shortlist 512 settings on a prepared basis | 9.5–19.7 ms |
| End-to-end optimization including validation and proof | 1.75–2.86 s |
| Stream, encode and verify the clear 72-frame example | 26.33 s |
| Stream, encode and verify the wet 72-frame example | 50.42 s |

Run `pupilforge --backend hip --city clear benchmark --count 512`. The first row gives the median of three warm previews from each of two runs. System load matters. A third run alongside other CPU tests took 82.7 ms for the same warm preview and 5.27 s for optimization. Repeated previews reuse images at the same poses. A change to geometry requires rebuilding the scene.

For an isolated comparison, render the same 1080 × 1920 frames into a SHA-256 sink, once by calling `Engine.render` in order and once through `tasks._stream_frames` with one CPU worker overlapping the GPU. The order was serial, overlapped, overlapped, serial. Mean time for six clear frames fell from 2.848 to 1.775 seconds. Four wet frames fell from 2.490 to 2.137 seconds. The two paths produced identical raw RGB hashes for each scene. These measurements exclude encoding. The opt-in HIP test checks the same ordering and pixel equality on a shorter pair.

The examples use the [city settings](city.md). A pipe feeds FFmpeg. The only media file written during export is the compressed MP4, verified before renaming. No frame sequence is written. The operating system, graphics driver and compiler can still write caches. No SSD endurance or system-wide write count was measured. Scene geometry changed between 0.2 and 0.3, so the two exports below and above are different workloads.

## 3D expressway in 0.2

Run `pupilforge --backend hip --city clear benchmark --count 512`. On an RX 9070 XT under Windows, the first three frames in a resident renderer took 237 ms. Repeating the same preview took a median 95 ms. Ranking 512 candidates from a prepared lighting basis took 11.7 ms. The complete operation including preparation, validation on other frames, full-size review and producing the comparison took 3.13 s. Geometry construction, shader compilation and host latency are excluded.

A separate test on frame 58 at 1080 × 1920 with 16 shutter samples compared returning every sample to the CPU against accumulating on the GPU. Each path was warmed once and measured three times in alternating order. Median trace and readback time fell from 433 ms to 281 ms. The two outputs matched bit for bit in RGB and depth in this run. The GPU returned 31.64 MiB in one transfer instead of 506.25 MiB in sixteen. These figures measure host transfer, not disk wear.

Streaming all 72 frames to a single H.264 MP4, including sensor processing, encoding, decode verification and hashing, took 65.9 s. No intermediate frames were saved. These timings compare two paths in PupilForge on the same hardware. There is no matched Blender or Unreal benchmark.

## Earlier dashcam study

Run `pupilforge --backend cpu --dashcam benchmark --count 512` and repeat with `--backend hip` on a supported GPU. The bundled dashcam footage is the input. Engine startup, plate decode, HIP compilation, model latency, JPEG transport and MP4 export are excluded. Cold here means a new engine with no frame data cached. Warm timings show medians of three repeats. Optimization follows those previews in the same worker.

| Stage | Ryzen 9 5900X | Radeon RX 9070 XT |
| --- | ---: | ---: |
| First three-frame preview | 451 ms | 135 ms |
| Warm three-frame preview | 179 ms | 23.7 ms |
| Candidate scoring and selection | 39.4 ms | 9.4 ms |
| Whole optimization including validation and sheet | 6.14 s | 2.14 s |

Single Windows run, Python 3.12.9, NumPy 2.2.3, OpenCV 4.12. CPU and HIP use different image models. System load, driver and thermal state affect these numbers.

HIP also compares 64 settings on frame 12, scoring every preview pixel with identical settings. Median retrace took 33.47 ms. Reading the prepared basis took 1.19 ms. Maximum absolute difference of band mean luminance was 0.000029 on a 0–255 scale. Basis construction is excluded from that paired measurement. This is a single hot operation. There is no Blender or Unreal comparison here.

The search uses frames 1, 12 and 21, refines a seeded sample and reranks up to 49 candidates at increased sampling density. CPU uses approximate luma samples and HIP uses every pixel for reranking. Up to four finalists including the baseline are rendered on frames 5–7 and 16–18. Per-band clipping, minimum edge retention and extra interframe change bound the choice. One additional 1080 × 1920 check can veto it. A checked take can still have visual artifacts outside the sampled frames.
