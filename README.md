# PupilForge

PupilForge is a local 3D renderer for agents and artists. Start with a brief in Codex or Claude Code. The agent builds a scene from objects, materials, lights and animation tracks, then inspects the rendered frames and revises the shot in one worker. The same renderer runs from Python, a CLI or a stdio MCP server.

[Download v0.28.0](https://github.com/skjshr/PupilForge/releases/tag/v0.28.0) · [Run a scene](docs/studio.md) · [Scene JSON](docs/scene-format.md) · [Agent setup](docs/agents.md) · [Contributing](CONTRIBUTING.md)

![A brass lens on a repair bench and a satellite above a planet, rendered from two independent scene files.](docs/studio.jpg)

[Camera workshop](pupilforge/scenes/workbench.json) and [orbital debris](pupilforge/scenes/orbit.json) are editable scene files. Both frames above use the lighting proposal from `optimize`. They use no footage, background plates or external models.

## Iterate against a real reference

For motion, use [conform](docs/conform.md) with a short local video. It tracks a visible subject, tests changes to the 3D scene and withholds alternating observations to check the result. An agent can inspect the proposed geometry, motion and floor contact before applying anything. The optional comparison MP4 includes the original footage.

```sh
pupilforge --backend native --scene model.json --reference motion.mp4 serve
```

For light, colour and composition, start one [reference session](docs/matching.md) to compare a 3D scene with a local photograph or video. The agent can trace a visible discrepancy back to the objects and materials involved, test changes to the scene and recheck other times before committing an edit. PupilForge reports image differences. The reviewing agent still needs to judge realism.

```sh
pupilforge --backend native --scene model.json --reference photo.jpg serve
```

![An articulated arm drives a probe into a water surface while a ball moves a wooden box.](docs/dynamics.jpg)

[Run this example](docs/simulation.md#tabletop-example) · [Joint and morph animation](docs/deformation.md) · [Water](docs/water.md) · [Rigid motion](docs/physics.md) · [Fracture](docs/fracture.md) · [CPU comparison with Cycles](docs/scene-benchmark.md)

## Build a shot

Install the wheel in a Python 3.10–3.12 environment or run `python -m pip install .` from the checkout. [Set up the CPU tracer](docs/studio.md#run-on-cpu) with a C++14 compiler, or select `--backend hip` on the [tested Radeon setup](docs/studio.md#run-on-gpu). Use one of the examples, a local JSON file or `new` for a minimal starting scene.

```sh
pupilforge --backend native --scene workbench preview --frames 1 36 72 --out bench.jpg
pupilforge --backend native --scene orbit review --out events.jpg
pupilforge --backend native --scene new serve
```

The [agent workflow](docs/studio.md#direct-a-shot-with-an-agent) includes replacing a scene in RAM, loading host-provided OBJ meshes and textures, comparing edits, fitting the camera to visible geometry, searching lighting and checking motion. The agent supplies the scene design and judges the pictures. Realism still depends on assets, animation and lighting. See [inverse kinematics](docs/ik.md), [buoyancy](docs/buoyancy.md) and [continuous contact limits](docs/physics.md) for supported constraints. Supply your own rigs and collision shapes. **Rebuild the native scene tracer when upgrading from 0.26.**

## Check a render without a compiler

The following checks need NumPy and OpenCV. They run locally without an account, a GPU or a model download.

```sh
pupilforge --backend cpu doctor
pupilforge --backend cpu review --out inspection.jpg --report inspection.json
```

The first example scans a 24-frame procedural test track. Each row of the proof locates a large transition, a local brightness pulse or extreme exposure. The report gives the exact frame numbers. To inspect an existing local MP4 from any renderer without tracing it again, run `pupilforge review-video shot.mp4 --out events.jpg`. Omit output paths to keep the images in memory. [How to interpret the evidence](docs/agents.md#inspect-a-whole-shot).

## Pick a workflow

| Task | Starting point |
| --- | --- |
| Use Codex or Claude Code | [Start a local worker](docs/agents.md) and call `preview` or `review`. File export needs an explicit output directory. |
| Find an issue beyond the initial sample frames | [Scan every frame](docs/agents.md#inspect-a-whole-shot), then request full resolution at the returned times. |
| Search lighting | [Use the portable workflow](#try-it) to compare the selected settings with a baseline. |
| Test steering and braking | [Run parallel motion trials](docs/agents.md#compare-steering-and-braking-in-one-worker) in the 3D boulevard and replay one proposal. |
| Check another renderer's output | Pass an RGB8 frame iterator to [`pupilforge.review.scan`](docs/agents.md#inspect-a-whole-shot) or use `review-video`. |

The older driving environments have their own physics, shaders and [CPU library](docs/native.md). Keep using `--city` for those shots. Use `--scene` and the [scene tracer](docs/studio.md) for new worlds.

## Night boulevard · the cut-in

[Clear windshield](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-clear.mp4) · [Rain and wipers](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-wet.mp4) · [Watch all three passes](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-breakdown.mp4) · [Render settings](docs/city.md#city35--water-in-the-wheel-tracks)

![Frame 98 from the driver's seat. The same sedan and street appear as bare geometry, with lights and materials, then through the wet windshield.](docs/city35.jpg)

Check the right mirror. A sedan signals left and pulls into the gap. Under the flyover the queue brakes. The shot cuts just before contact. The two portrait MP4s run for eight seconds at 1080 × 1920 and 24 fps, silent. The third video shows the bare model, the lit scene and the wet windshield in sync.

City35 builds the traffic, shops, cockpit and road locally in 3D. No footage or photographic background is used in the city. The [dashcam example](#earlier-demo--dashcam-compositing-cpu-or-hip) is a separate, credited clip.

### Render the same city

After [setup](#try-it), use `hip` on the supported Radeon or `native` after the [CPU build](docs/native.md). The portable `cpu` test track is a different scene. The following commands use POSIX shell quoting.

```sh
look='{"lens":1.043,"ev":0.025,"density":1.32,"road":0.88,"pavement":0.92,"glazing":1.09,"cabin":0.75,"clearcoat":1.19}'
pupilforge --backend hip --city boulevard preview --frames 24 98 192 --values "$look" --out boulevard.jpg
pupilforge --backend hip --city boulevard preview --clay --frames 24 98 192 --values "$look" --out structure.png
pupilforge --backend hip --city boulevard-wet preview --frames 24 98 192 --values "$look" --out wipers.jpg
```

### Iterate with Codex or Claude Code

Version 0.25 adds [parallel motion trials and matched visual replay](docs/agents.md#compare-steering-and-braking-in-one-worker) on the boulevard. The videos above were rendered with v0.24.0.

1. [Start one MCP worker](docs/agents.md#use-either-3d-city) with `--city boulevard`. Set `--output-dir` after `serve` to enable MP4 export.
2. [Check the moving shot](docs/agents.md#check-motion). Move the 12-frame window by one frame and the renderer traces just the new frame. Regrading a held sequence reuses the linear light in RAM. [See the timings and limits](docs/benchmark.md#city35--sliding-a-motion-preview).
3. [Inspect the road](docs/agents.md#inspect-the-road), [try different materials](docs/agents.md#adjust-boulevard-materials) or [switch the glass](docs/agents.md#switch-windshields). Export [only the last second](docs/agents.md#render-a-short-interval) and [compare it against the longer take](docs/agents.md#compare-two-takes).

In a trusted Python session you can replace [a vehicle](docs/agents.md#replace-a-traffic-model-in-python) or [the buildings](docs/agents.md#replace-the-buildings-in-python) in memory. HIP also supports [shader edits](docs/agents.md#edit-a-city-shader-in-python). From a checkout run `python inspect_boulevard.py --orbit-pair --out orbit.mp4` to move the camera around the sedan with traffic held at frame 98.

## Night expressway · geometry to glass

![The same camera pose rendered with clay, lit materials, and through a wet windshield](docs/city.jpg)

All three views use the same original 3D scene. The left pass shades the bare triangles and road surface, the centre adds materials, lights and clear glass, and the right adds water and moving wipers. No camera footage is used in this scene.

[Watch the three passes together](https://github.com/skjshr/PupilForge/releases/download/v0.6.0/City07-breakdown.mp4) · [Clear glass MP4](https://github.com/skjshr/PupilForge/releases/download/v0.6.0/City07-clear.mp4) · [Rain and wipers MP4](https://github.com/skjshr/PupilForge/releases/download/v0.6.0/City07-wet.mp4) · [Try the CPU build](docs/native.md) · [Render settings](docs/city.md)

Both videos run for 6 seconds at 1080 × 1920, 24 fps, silent. Follow the truck out of the amber glow of the shelter, look up as a commuter train crosses, then follow the brake lights from the van to the sedan. Watch the reflections slide down the trunk and onto the hood as the gap closes.

On Windows with an RX 9070 XT and ROCm 7, run these commands from the checkout after setup.

```sh
python run.py --city clear preview --frames 12 51 134 --out street.jpg
python run.py --city wet export --height 1920 --frames 144 --output-dir out
python run.py --city clear preview --clay --frames 12 51 134 --out clay.png
```

With a resident [MCP worker](docs/agents.md) you can compare focal lengths without a shader rebuild. Hold frames 51, 84 and 144 at `lens: 1`, then compare them at 0.92 for more cockpit or 1.23 for a tighter view of the sedan. The camera traces each view through the same geometry. The optimizer preserves the chosen lens.

Clear glass, wet glass and the clay diagnostic all run on HIP or the optional, locally built C++ CPU backend. Rebuild the native library after upgrading from 0.24. Use optional Pillow and a local Japanese font for Japanese lettering. The city renderer fails explicitly if its backend is unavailable.

| Goal | Options before the command | Requirements |
| --- | --- | --- |
| Inspect the 3D street | `--backend native --city clear` | [Local g++ build](docs/native.md) for this version |
| Render rain on CPU | `--backend native --city boulevard-wet` | [Local g++ build](docs/native.md) for this version |
| Render rain on GPU | `--backend hip --city wet` | Supported ROCm device |
| Test optics on footage | `--backend cpu --dashcam` | NumPy and OpenCV |
| Test optics without footage | `--backend cpu --procedural` | NumPy and OpenCV |

**Choosing a scene.** For scene files, use [Studio](docs/studio.md). Footage is opt-in for both CLI and MCP. With no scene flag, explicit `hip` or `native` selects the clear expressway. Portable `cpu` and `auto` select the simpler procedural track. Select `--city clear` for the expressway or `--city boulevard` for the left bend through the commercial district. In Python, use `Engine("hip", city="clear")` for the street and pass a trusted path via `plate=` for footage.

## Earlier demo · dashcam compositing (CPU or HIP)

![Left to right: source frame 5, frame 5 through the wet glass, then the moving wiper on frame 13](docs/demo.jpg)

**Left** shows the original dashcam frame. **Centre** adds the glass at the same instant. **Right** shows the wiper eight frames later. [Watch the 1-second render](https://github.com/skjshr/PupilForge/releases/download/v0.1.0/pupilforge-demo.mp4) · [See the source clip](pupilforge/ljubljana.mp4)

The city, moving car, fog and wet street are real footage from [On the Road: Foggy Ljubljana](https://commons.wikimedia.org/wiki/File:On_the_Road-_Foggy_Ljubljana.webm) by Renato Lozinšek, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Cropped, retimed, muted and composited. The comparison uses HIP. [Full credit](pupilforge/CREDITS.txt).

## Try it

These portable commands use the simple test track. For the city on CPU, follow the [native instructions](docs/native.md). Start in a fresh Python 3.10–3.12 virtual environment in a trusted checkout.

```sh
python -m pip install .
pupilforge --backend cpu doctor
pupilforge --backend cpu --procedural preview --frames 5 13 21 --out proof.jpg
pupilforge --backend cpu --procedural optimize --count 512 --out comparison.jpg --report checked.json
pupilforge --backend cpu --procedural export --from-report checked.json --output-dir out --height 1920
```

If NumPy and OpenCV are already available, replace `pupilforge` with `python run.py` in the checkout. No model weights, API keys or accounts required. Export needs an external FFmpeg with libx264 on PATH. Proof files use exclusive creation. Choose unused names on each run. The CLI prints a JSON report, including the generated filename for video.

- **Use your own plate** with `pupilforge --plate street.mp4 preview --out my.jpg`. Supply the same global options for optimization and export. The first 24 frames play at 24 fps. Use a trusted local MP4 (up to 128 MB, 8.4 MP per frame), or JPEG/PNG (32 MB, 24 MP). Portrait centre crop. The still stays fixed.
- **Inspect native detail** with `pupilforge --backend hip --city clear preview --frames 137 --crop 210 903 610 396 --out crop.png`. In a resident session, you can pan across this clear frame and adjust the grade without tracing it again. Full quality outputs a 1080 × 1920 frame before the proof sheet is fitted to size.
- **Run entirely procedural geometry** with `pupilforge --procedural preview --out track.jpg`. This stylized test fixture exposes road motion and light response without footage.
- **Connect an agent** using the [MCP setup and review loop](docs/agents.md). Trial images live in memory unless explicitly saved.
- **Measure your machine** with `pupilforge benchmark`. See [method and results](docs/benchmark.md).

## Scope of the 0.1 dashcam demo

Each take is a silent, one-second optical study in 9:16. Plate video is sampled at 607 × 1080 internally and upscaled for full output. The rain and wipers are rendered at the selected resolution. Depth is estimated with a fixed dashboard boundary at 74.1% height. Other camera layouts can show incorrect occlusion. Off-screen light, water flow and blade motion use approximations. The renderer cannot build arbitrary photorealistic worlds.

The portable `--backend cpu` demo uses projected droplet footprints and screen-space refraction. HIP and the native city backend trace pupil samples on an inclined pane and use a 19-channel linear-light basis for search. With `--city`, automatic selection first tries HIP. If the initial probe fails, it can use an explicitly configured `PUPILFORGE_NATIVE` library. Missing accelerators never switch the city to the simple test track. Set `PUPILFORGE_THREADS` to cap native tracing workers at 1–32. This leaves OpenCV and video encoding independent. The tested GPU path requires Windows, AMD RX 9070 XT at device 0 and ROCm 7 with HIPRTC. Point `ROCM_BIN` at a trusted SDK bin directory if discovery fails. Force `--backend hip` for diagnostics.

Search is deterministic within a fixed setup. It follows a lighting brief using brightness, contrast and highlight statistics across the image. It checks detail and extra temporal change on six withheld frames and compares a proposed change at full resolution on frame 6. It can retain the baseline. These checks cannot judge whether a shot looks real. Review both rows and play the take before approving it.

## Development and licensing

Run `python -m unittest discover -s tests -v`. Contributions should include a reproducible input, before/after proof and timings for the affected path. Avoid committing private footage, agent logs and local configuration.

Code, the 3D city and procedural track are [Apache-2.0](LICENSE). The Ljubljana demo clip, dashcam comparison and dashcam example carry [separate footage attribution](pupilforge/CREDITS.txt). Keep that attribution with redistributed demo derivatives. No FFmpeg or ROCm binaries are included.
