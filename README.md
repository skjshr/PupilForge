# PupilForge

PupilForge is a local renderer for short POV shots. Use Python, the CLI or a stdio MCP client to trace a frame, compare lighting across a moving camera path and stream the selected take to MP4. Preview and search data stay in memory.

## Night boulevard · the cut-in

[Watch with clear glass](https://github.com/skjshr/PupilForge/releases/download/v0.23.0/City30-clear.mp4) · [Rain and wipers](https://github.com/skjshr/PupilForge/releases/download/v0.23.0/City30-wet.mp4) · [Lighting and geometry side by side](https://github.com/skjshr/PupilForge/releases/download/v0.23.0/City30-pov-pair.mp4) · [Render settings](docs/city.md#city30--shopfronts-and-stop-lamps)

![Two moments from the driver's seat. Each shaded frame is paired with its geometry. A sedan cuts in, then brakes.](docs/city30.jpg)

Look right into the door mirror. A sedan passes, signals left and crosses into your lane. The queue brakes under the flyover. Watch the high stop lamp reflect off the boot lid and the bonnet. The shot ends just short of contact.

The videos above show City30 from release 0.23.0. The main branch renders [City34](docs/city.md#city34--braking-and-the-mirror-check). [Render just the final second](docs/agents.md#render-a-short-interval) to check the grip and tyre shadows. To inspect the models, run `python inspect_boulevard.py --orbit-pair --out orbit.mp4` from the checkout. The camera moves around the sedan while the traffic clock stays at frame 98. The lower panel shows the same geometry without materials.

All three silent videos follow the same eight-second path at 24 fps. The third lets you check the car, reflections and street against the bare geometry from the driver's seat. [City30](docs/city.md#city30--shopfronts-and-stop-lamps) uses original 3D models and an analytic road. The separate short windshield example uses a [credited clip](pupilforge/CREDITS.txt).

Render the city with rain and wipers on HIP or [build the native CPU library](docs/native.md). You can [replace the buildings](docs/agents.md#replace-the-buildings-in-python) in a running session. A district change and three previews took [1.54 seconds at the median](docs/benchmark.md#city30--replacing-the-district) on an RX 9070 XT.

In a trusted Python session you can [replace one traffic model](docs/agents.md#replace-a-traffic-model-in-python) without rebuilding the street. On City26 a taxi change and two small previews took [266 ms at the median](docs/benchmark.md#city26--replacing-a-vehicle) on an RX 9070 XT. A resident HIP worker can also [preview road changes](docs/agents.md#repeat-a-road-adjustment) without retracing every pixel. See the [measurements](docs/benchmark.md#city24--revising-wet-pavement) for the tested setup.

[Compare two exported takes](docs/agents.md#compare-two-takes) using one sheet of changed regions. [Check motion](docs/agents.md#check-motion) in a single 12-frame preview. [Change four materials](docs/agents.md#adjust-boulevard-materials) in a running worker without recompiling. [Isolate road reflections](docs/agents.md#inspect-the-road) in a preview with clear glass. With a HIP or native worker you can [switch between clear and wet glass](docs/agents.md#switch-windshields) without loading the city twice. [Change the shading in a resident Python session](docs/agents.md#edit-a-city-shader-in-python) to compare two versions without rebuilding the meshes.

The two portrait clips are silent, 1080 × 1920, 24 fps, eight seconds long. After [setup](#try-it), use HIP on a supported Radeon or substitute `--backend native` after the [CPU build](docs/native.md) for either glass setting.

```sh
look='{"lens":1.043,"ev":0.025,"density":1.32,"road":0.88,"pavement":0.92,"glazing":1.09,"cabin":0.75,"clearcoat":1.19}'
python run.py --backend hip --city boulevard preview --frames 24 98 192 --values "$look" --out boulevard.jpg
python run.py --backend hip --city boulevard preview --clay --frames 24 98 192 --values "$look" --out structure.png
python run.py --backend hip --city boulevard-wet preview --frames 24 98 192 --values "$look" --out wipers.jpg
```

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

Clear glass, wet glass and the clay diagnostic all run on HIP or the optional, locally built C++ CPU backend. Rebuild the native library after upgrading from 0.22. Use optional Pillow and a local Japanese font for Japanese lettering. The city renderer fails explicitly if its backend is unavailable.

| Goal | Options before the command | Requirements |
| --- | --- | --- |
| Inspect the 3D street | `--backend native --city clear` | [Local g++ build](docs/native.md) for this version |
| Render rain on CPU | `--backend native --city boulevard-wet` | [Local g++ build](docs/native.md) for this version |
| Render rain on GPU | `--backend hip --city wet` | Supported ROCm device |
| Test optics on footage | `--backend cpu --dashcam` | NumPy and OpenCV |
| Test optics without footage | `--backend cpu --procedural` | NumPy and OpenCV |

**Choosing a scene.** Footage is opt-in for both CLI and MCP. With no scene flag, explicit `hip` or `native` selects the clear expressway. Portable `cpu` and `auto` select the simpler procedural track. Select `--city clear` for the expressway or `--city boulevard` for the left bend through the commercial district. In Python, use `Engine("hip", city="clear")` for the street and pass a trusted path via `plate=` for footage.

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

The portable `--backend cpu` demo uses projected droplet footprints and screen-space refraction. HIP and the native city backend trace pupil samples on an inclined pane and use a 19-channel linear-light basis for search. If HIP startup fails, automatic selection can fall back to the portable demo only for non-city scenes. Select `--backend native` explicitly for 3D on CPU. The tested GPU path requires Windows, AMD RX 9070 XT at device 0 and ROCm 7 with HIPRTC. Point `ROCM_BIN` at a trusted SDK bin directory if discovery fails. Force `--backend hip` for diagnostics.

Search is deterministic within a fixed setup. It follows a lighting brief using brightness, contrast and highlight statistics across the image. It checks detail and extra temporal change on six withheld frames and compares a proposed change at full resolution on frame 6. It can retain the baseline. These checks cannot judge whether a shot looks real. Review both rows and play the take before approving it.

## Development and licensing

Run `python -m unittest discover -s tests -v`. Contributions should include a reproducible input, before/after proof and timings for the affected path. Avoid committing private footage, agent logs and local configuration.

Code, the 3D city and procedural track are [Apache-2.0](LICENSE). The Ljubljana demo clip, dashcam comparison and dashcam example carry [separate footage attribution](pupilforge/CREDITS.txt). Keep that attribution with redistributed demo derivatives. No FFmpeg or ROCm binaries are included.
