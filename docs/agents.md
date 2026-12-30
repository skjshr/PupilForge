# Use from Codex or Claude Code

For a new 3D world, follow the [scene workflow](studio.md#direct-a-shot-with-an-agent). To give the agent a real photo or video, start a [reference session](matching.md). For a moving subject use [conform](conform.md) with `compact=true` to check geometry, timing and contact without copying large patches through the model. It exposes a separate set of tools for building geometry, framing subjects, comparing scene edits and fitting lights. The rest of this page covers the procedural track, driving simulations and footage.

Use the same Python environment for the CLI and the stdio server. From the checkout, run `python -B run.py --backend cpu doctor` first. The examples below start the short procedural track. Replace both absolute paths. For an installed package, replace `"/absolute/path/to/PupilForge/run.py"` in the argument list with `"-m", "pupilforge"`. Keep global flags before `serve`.

### Codex

Use this entry in your Codex MCP config (TOML).

```toml
[mcp_servers.pupilforge]
command = "/absolute/path/to/python"
args = ["-B", "/absolute/path/to/PupilForge/run.py", "--backend", "cpu", "serve"]
tool_timeout_sec = 180
```

### Claude Code

Use a local MCP config file with this entry.

```json
{
  "mcpServers": {
    "pupilforge": {
      "command": "/absolute/path/to/python",
      "args": ["-B", "/absolute/path/to/PupilForge/run.py", "--backend", "cpu", "serve"]
    }
  }
}
```

For example, start Claude Code with `claude --mcp-config /absolute/path/to/mcp.json`. Use forward slashes for Windows paths, including the drive letter. Approve only the tools you intend to run.

For both clients, **export is off by default**. To enable it, append `"--output-dir", "/absolute/path/to/takes"` to the args array after `"serve"`. Choose a dedicated trusted directory. Set `"--plate", "/absolute/path/to/street.mp4"` before `"serve"` for another scene. For the earlier footage demo, add `"--dashcam"` before `"serve"`.

### Use either 3D city

The expressway (City07) runs for **144 frames**. The commercial district runs for **192 frames**. Both use 24 fps. Replace `"--backend", "cpu", "serve"` in either configuration with the appropriate arguments below.

| Renderer | Arguments | Requirements |
| --- | --- | --- |
| Clear windshield on GPU | `"--backend", "hip", "--city", "clear", "serve"` | Windows, RX 9070 XT at device 0, ROCm 7 with HIPRTC |
| Droplets and moving wipers | `"--backend", "hip", "--city", "wet", "serve"` | Same GPU setup |
| 3D city on CPU | `"--backend", "native", "--city", "clear", "serve"` | [Build the native library](native.md) and pass its absolute path as `PUPILFORGE_NATIVE` to the server process |

For the commercial district, replace `"clear"` with `"boulevard"` on either backend or `"wet"` with `"boulevard-wet"` on either backend. Try frames 24, 98 and 192 at `"lens": 1.043`. For the [City35 settings](city.md#city35--water-in-the-wheel-tracks), inspect the same lane marker at frames 96, 107 and 124. The water behind the two rear tyres should move across the lane with the car. Also check frames 178, 185 and 192 for sudden changes of paint brightness.

Test the chosen configuration with `doctor` in place of `serve`, omitting `--output-dir`. Check for the selected scene (`city-clear`, `city-wet`, `city-boulevard` or `city-boulevard-wet`) and `max_frame` 144 or 192. For Japanese lettering use the optional `signs` extra and local Japanese fonts. The fallback uses English lettering. The [clay pass](city.md) works in all city configurations.

To separate problems with shape from problems with light, call `preview` twice in one session. The top row in the second JPEG shows the untextured scene, the lower row shows the lit view. Both share the same frames, focal length and camera positions. The geometry stays in memory. A crop works too if both requests specify the same rectangle.

```json
{"frames":[51,84,144],"values":{"lens":1.063},"clay":true,"hold":true}
```

```json
{"frames":[51,84,144],"values":{"lens":1.063,"road":0.76,"ev":-0.035,"density":1.18},"compare":true}
```

### Inspect a whole shot

Call `review` with `{}` to trace every frame or `{"window":[32,45]}` for an inclusive interval of at least three frames. Use the same `values`, `revision` and any `drive` and `glass` from the take being reviewed. The city pass traces at 180 × 320. The 24-frame demo renders at 360 × 640 before reduction. No video or image path is accepted by this MCP action.

The response includes an inline proof. Match each row to the same entry in `events`. Read `frames` left to right, including at the boundaries. Frame numbers start at 1.

| Metric | Interpretation |
| --- | --- |
| `change` | Largest mean absolute RGB difference between neighbouring thumbnails, in 8-bit levels. The event frame is the later one. A fast turn can cause a peak. |
| `local_pulse` | Largest excursion of a grid cell's mean luma outside the range of its two neighbours in time. `grid_xy` is zero-based from the upper left of a 12 × 12 grid. A passing light may be intentional. |
| `extreme_luma` | Largest fraction of thumbnail pixels at luma ≤ 3 or ≥ 252. The report separates dark and white fractions. |

`adjacent_identical` counts identical neighbouring thumbnails. These measurements locate frames for inspection. They can miss fine texture errors, contact problems, subtle flicker or a failure outside a selected window. Recheck the reported frames with `preview` at full resolution. Preserve the input trajectory and lens. On a slow machine use smaller overlapping windows with at least two shared frames to keep three-frame events visible.

A host can scan a trusted local MP4 without opening a scene. Running `pupilforge review-video take.mp4 --report check.json --out check.jpg` checks the decoded stream and reports a frame-count mismatch if the container supplied a count. The check does not review audio. Python integrations can supply consecutive RGB frames of any fixed dimensions from their own render loop.

```python
from pupilforge.review import scan

def inspect(rgb_frames):
    report, sheet = scan(rgb_frames, first=1)  # uint8 arrays, H × W × 3
    return report["events"], sheet
```

The scanner keeps a moving three-frame window and bounded evidence thumbnails. It never spools a sequence to disk. The renderer and video decoder have separate caches. Use a settings report from the search step for replay.

### Check motion

With a city worker, call `preview` with `{"quality":"motion"}`. The result shows 12 frames spaced across the shot. Each 180 × 320 tile uses two samples per pixel. Read the tiles from left to right, then top to bottom. The reply includes the frame numbers and the grid dimensions. Empty trailing tiles are black.

For a one-frame step, send frames 166 through 177, then 167 through 178 on the same boulevard worker. It will retrace only 178. To see a different exposure without tracing again, send the second list again with `"values":{"ev":-0.19}`. Keep any other controls you already set in that dictionary. A preview request starts with the defaults for every omitted control.

The worker keeps one motion sheet in RAM, up to about 17.8 MiB in pixel arrays plus the comparison baseline if held. Geometry, lens, road and material edits change the view. Wet glass settings also affect the stored light. Switching glass or scene revision clears that history. Clay and road inspection passes skip this cache. Starting a new CLI process loses the saved views. See [measurements](benchmark.md#city35--sliding-a-motion-preview).

To check the overtake, hold the untextured view and compare it with the lit scene in the same session.

```json
{"quality":"motion","frames":[82,86,90,94,98,102,106,110,114,118,122,126],"values":{"lens":1.098},"clay":true,"hold":true}
```

```json
{"quality":"motion","frames":[82,86,90,94,98,102,106,110,114,118,122,126],"values":{"lens":1.098},"compare":true}
```

The first three rows show the held geometry. Match the frame at row two, column one with row five, column one to see how the indicator reads at frame 98. Use this preview for timing and framing. Return to `full` or request a crop to judge materials and fine highlights. Motion previews accept 1–12 frames and cannot be cropped. They stay in memory in MCP. The CLI writes a single sheet to the specified file.

For steering, send `{"quality":"motion","frames":[151,157,163,167,172,176,180,183,186,188,190,192],"values":{"lens":1.098}}` on the boulevard. Inspect the hand against the stationary cluster. To check contact at the rim, use `{"frames":[177,185,192],"crop":[495,1514,585,406],"values":{"lens":1.098}}`. The frame dimensions and crop are in output pixels.

### Adjust boulevard materials

On `boulevard` and `boulevard-wet`, the following values are available in Python, the CLI and MCP. They default to 1 and range from 0 to 2. Keep them in the `values` object with your exposure and lens.

| Value | What changes | Where to check |
| --- | --- | --- |
| `pavement` | Water coverage and strength of the reflected image. At zero, damp patches can remain. | Frame 63, below the signs |
| `glazing` | Reflections in building windows | Frames 50–63, the tower on the left |
| `cabin` | Illumination of the cabin trim and instrument hood | Frame 98, lower edge |
| `clearcoat` | Reflected light in the paint on the cars | Frames 98 and 185, roof and boot |

Compare two road settings with these sequential MCP `preview` calls. In a worker launched with wet glass, the calls temporarily select clear glass.

```json
{"frames":[63,98,185],"glass":"clear","values":{"lens":1.098,"pavement":0.65},"hold":true}
```

```json
{"frames":[63,98,185],"glass":"clear","values":{"lens":1.098,"pavement":1.25},"compare":true}
```

An edit retraces the view using the resident geometry and shader. No recompile is needed. The worker keeps the held image for comparison. Each call starts with default values, so pass all chosen settings again. `optimize` keeps these four controls fixed, just as it does with `road` and `lens`. The `road` value controls roughness. The `film` value affects the windshield. Use `export` with the reviewed revision, glass and values to reproduce the shot.

### Inspect the road

In a boulevard worker, hold the normal view and inspect the road beneath the car in the second row. Send these as two separate `preview` requests.

```json
{"frames":[63,98,176],"glass":"clear","crop":[222,936,600,388],"values":{"lens":1.098,"road":0.88,"ev":0.395,"density":1.205,"pavement":0.92,"glazing":1.33,"cabin":0.75,"clearcoat":1.19},"hold":true}
```

```json
{"frames":[63,98,176],"glass":"clear","crop":[222,936,600,388],"values":{"lens":1.098,"road":0.88,"ev":0.395,"density":1.205,"pavement":0.92,"glazing":1.33,"cabin":0.75,"clearcoat":1.19},"road_pass":"mirror","compare":true}
```

| `road_pass` | What to look for on the pavement |
| --- | --- |
| `diffuse` | Lit asphalt, paint and light bounced under the cars |
| `mirror` | Reflected buildings, vehicles and sky |
| `glints` | Narrow lamp returns and scattered highlights |
| `water` | Red for old tyre paths, green for wetness, blue for pooled water |
| `wake` | Red for the new tyre path, green for displaced water along its edges, blue for the local water level |

The last two rows use false colour. Pooling and the moving tyre wake are boulevard features. Exposure, haze, shadows and the lens can affect how the channels appear. The three light passes undergo the display transform separately, so their JPEG values will not add up to the normal view.

Use `--road-pass` on the CLI or `engine.preview(..., road_pass="mirror")` in Python. The normal preview and the diagnostic image remain separate. On the stock clear boulevard, a resident HIP worker can reuse the off-road samples described below. For the normal image omit the argument. A comparison records `baseline_road_pass` when either row is a diagnostic. The passes require a shaded 3D view with clear glass. Only `preview` accepts them.

### Repeat a road adjustment

Keep the same one to three distinct frames and the same resolution on the clear boulevard. Change `road`, `pavement` or `road_pass`. On HIP, each pixel that saw asphalt in at least one sample is traced again in full, including the road visible in the side mirror. The sensor processes the whole image so changes to nearby glare remain visible. Other scene controls, camera changes and sample counts invalidate the corresponding entries. This optimization is automatic in fast and full previews. It uses up to 100.9 MiB of GPU memory and writes no images to disk.

Switching the glass releases the saved views. Hot reloading a modified shader disables this reuse for the rest of the engine session because a custom program can use the pavement controls in other materials. Wet, clay, motion, export and native CPU paths use their ordinary rendering code. [Measured preview times](benchmark.md#city24--revising-wet-pavement) include the sensor and contact sheet.

### Switch windshields

In a HIP or native city worker, send the following two `preview` requests in order. Use the same settings, frames and crop for both. The top row of the second JPEG is the saved clear view. The bottom row shows wet glass and the moving blades.

```json
{"frames":[24,98,138],"glass":"clear","values":{"lens":1.098,"road":0.88,"ev":0.395,"density":1.205,"pavement":0.92,"glazing":1.33,"cabin":0.75,"clearcoat":1.19},"hold":true}
```

```json
{"frames":[24,98,138],"glass":"wet","values":{"lens":1.098,"road":0.88,"ev":0.395,"density":1.205,"pavement":0.92,"glazing":1.33,"cabin":0.75,"clearcoat":1.19},"compare":true}
```

The worker keeps the meshes, compiled programs and held image. It discards light buffers when the mode changes. Each mode has its own revision. Compare `baseline_scene` with `scene` and `baseline_revision` with `revision`. To export the lower row, pass its `revision` and `values` and use the same `glass` in `export`. The `optimize` tool also takes `glass`. Omitting it on any request selects the worker's original launch mode, even if the previous request changed it.

In Python, `engine.set_glass("wet")` persists for direct calls such as `engine.preview`. Switch back with `engine.set_glass("clear")`. Both 3D backends support both glass settings on the expressway and in the commercial district. Rebuild the native library when upgrading from 0.22.

### Compare lenses

For a lens comparison in the same worker, send these two `preview` arguments in order. The second JPEG shows both framings. Choose a lens visually and pass it to every subsequent call. Only one baseline is held at a time.

```json
{"frames":[51,84,144],"values":{"lens":1.0},"hold":true}
```

```json
{"frames":[51,84,144],"values":{"lens":1.15},"compare":true}
```

The server allows 300 seconds per city request and 150 seconds for other scenes by default. Set the client's tool timeout above the server deadline, for example `tool_timeout_sec = 360` in Codex for the city.

For a long native CPU export, set `--export-timeout` in seconds when launching the server with `--output-dir`. This example allows one hour per export. Set the client timeout above one hour too, for example `tool_timeout_sec = 3660`. The host controls this limit. Preview and optimization keep their usual deadlines.

```sh
python -B run.py --backend native --city boulevard serve --output-dir out --export-timeout 3600
```

### Sampling the final take

For a city, `samples` is an optional integer from 1 to 128 at the top level of the `export` arguments. An explicit setting retraces the scene even when a default preview is cached. Omit it to keep the resolution default. The windshield pass uses its own sampling. For example, after a clear boulevard preview, copy its revision and values into this request and run it on the same worker with export enabled.

```json
{"revision":"REPLACE_WITH_PREVIEW_REVISION","values":{"glazing":1.09},"height":1920,"frames":2,"samples":32}
```

If you switched glass during review, repeat that `glass` setting on export. Inspect the reported `start_frame`, `frames`, `samples` and SHA-256. For extended takes and large sample counts use the [CLI](city.md#export-quality) to avoid the worker deadline.

### Render a short interval

To check the hand during braking, trace the last second of the boulevard. This example renders 24 frames and writes one silent MP4. The output directory must be writable.

```sh
python -B run.py --backend hip --city boulevard export --start-frame 169 --frames 24 --height 640 --samples 5 --output-dir out
```

For a resident MCP worker with export enabled, use `export` with the exact revision, glass and values from your preview. For example, if you reviewed the default clear look, replace the revision below.

```json
{"revision":"REPLACE_WITH_PREVIEW_REVISION","values":{},"glass":"clear","start_frame":169,"frames":24,"height":640,"samples":5}
```

Scene frames are numbered from 1. A clip starting at 169 begins at movie time zero and shows the pose at scene time 7.00 s. The shutter, rain, wipers and sensor grain use the scene clock. Omit `frames` to render from the selected start through the end. A range past the end is rejected. The progress report includes the original start and the number of frames written. For a complete take omit both range arguments.

Use [the comparison script](#compare-two-takes) to check a small revision against an earlier full export. Use the same values and sampling for a close material check.

### Give the agent a review task

> Call preview with frames [24, 99, 182] on the boulevard, [12, 51, 134] on the expressway or [1, 12, 21] on the short track and hold true. Inspect the JPEG. Can you distinguish the vehicle silhouette from the road reflections? Call optimize with count 512, focus road and the preview revision. Compare the lower row with the upper row for lost reflections and clipped lights. Call preview again with compare true, the original frames, the returned options as values and the same revision. Keep the better settings and tell me which frame drove your choice. If export is enabled and requested, try 3 frames at height 640 first.

- `preview` accepts 1–6 frames (up to 12 for city motion previews) numbered 1–192 on the boulevard, 1–144 on the expressway or 1–24 elsewhere. Quality defaults to `fast`. A crop [x,y,width,height] selects `full` quality at 1080 × 1920. One baseline is held. Match the frame order, quality and crop for `compare`.
- Request `{"frames":[63,98,185],"crop":[230,884,520,418],"hold":true}` on the boulevard. Keep the worker running, then try the same frames and crop with `"values":{"ev":0.3,"density":0.9},"compare":true`. When starting from the release settings, send the full set of values again, including `lens` and `road`.
- A full preview retains two linear RGB layers and a developed image for the first three distinct frames of the active sheet in RAM. This costs about 53.4 MiB per frame and 160.2 MiB for three. Panning over a retained image reuses it. Changing `ev` or `density` develops only the requested rows plus a margin for the lens and filters. Noise is replayed from RAM checkpoints, preserving the grain and the previous full image. New poses, `road`, `lens` or wet glass controls require tracing again. Single-frame requests release other poses. Export bypasses these previews.
- On HIP with clear glass, a full preview with two or three new retained poses traces the next pose while a CPU worker develops the previous one. If a trace or sensor step fails, the previous sheet remains available. During replacement, both sets of up to three images can be live at the same time, plus render scratch space. Request one frame at a time if memory is limited.
- `optimize` accepts count 64–4096 and focus `glass`, `road` or `balanced`. The city search uses frames 12, 50 and 108, checks 65–67 and 136–138, then tests a proposed change at full resolution on frame 137. Read `columns` for the comparison order. Inspect `status`, `checks` and `full`. With `scout: true` you only get an unverified proposal. CLI export rejects scout reports.
- `export` requires the reviewed `revision` and `values`. Pass the chosen `options` as `values`. The `frames` argument is a count from `start_frame` (default 1). Omit the count to continue through the final scene frame, 192 on the boulevard, 144 on the expressway or 24 elsewhere. Height defaults to 640 and also accepts 1280 or 1920. Export needs FFmpeg with libx264 on PATH.
- `values` accepts film, sparkle, reflection, density and road (0–3, default 1) and ev (−2 to 3, default 0). The city scenes also accept `lens` from 0.92 to 1.23 (default 1). Lower values give a wider view. Both road and lens stay fixed during optimization. Clear mode ignores film, sparkle and reflection.
- The revision covers renderer sources, backend, decoded input and city sign artwork where applicable. Restart the server after changing code, fonts, native library or footage. Preview again to get the current revision.

For a CLI review, use `optimize --out comparison.jpg --report checked.json`, then `export --from-report checked.json --output-dir out` with the same global flags. Choose unused filenames for both the image and JSON. Repeating the command with shell redirection can erase an earlier report before the renderer starts.

### Replace a traffic model in Python

Call `replace_vehicle` between draws on the rendering thread. The following example adds a roof box to the taxi, compares the two images and restores the original builder. The comparison sheet stays in RAM. Use `Engine("native", city="boulevard")` with a matching native library to do this on CPU.

```python
from pupilforge import taxi
from pupilforge.engine import Engine

def roof_box(mesh):
    taxi.build(mesh)
    silver = mesh.mat((0.42, 0.44, 0.47), rough=0.27, metal=0.6)
    mesh.box((0, 1.2, 1.87), (1.1, 1.2, 0.25), silver)

with Engine("hip", city="boulevard") as engine:
    frames = [157, 186]
    original, _ = engine.preview(frames, hold=True)
    engine.replace_vehicle("taxi", roof_box)
    report, comparison = engine.preview(frames, compare=True)
    print(report["baseline_revision"], report["revision"])
    engine.replace_vehicle("taxi", taxi.build)
    assert engine.revision == original["revision"]
```

- The builder runs trusted local Python on a fresh `Mesh`. It has no CLI or MCP entry point. Keep a copy of your builder to reproduce the edit after closing the session.
- Available models are `taxi`, `saloon`, `van`, `estate` and, on the expressway, `truck`. All instances of the chosen model change together. The boulevard saloon uses `lambda mesh: sedan.build(mesh, merging=True)` from `pupilforge.sedan`.
- Keep the two original axle positions, order, radii and light locations. The motion and external lamps follow the shot. The renderer validates the axle layout and culling bounds. It does not check the lamp locations.
- Identical packed results return `False`. A changed model returns `True`, updates both glass revisions and clears cached views while preserving the held comparison. Preview again before exporting. A failed build or buffer copy leaves the previous model active.
- Budget a second set of scene geometry buffers during the swap. The unchanged ranges are copied on device for HIP. Only the replacement body and wheels cross from host memory. The program, sign atlas and other models' acceleration structures are reused.

### Replace the buildings in Python

`replace_buildings` repacks the whole static district. The car, traffic, road, moving pedestrians and sign atlas remain resident. A custom district hides the two indoor actors by default. Set `mesh.occupied_rooms = True` only if the original hotel and bookshop are still in place. The stock builder sets this flag. Sign lights are derived from the new panels in road coordinates before the street is bent. Here is a way to compare the street with a version without the street trees, using only trusted Python builders.

```python
from pupilforge import arc_approach, arc_left, arc_right, boulevard
from pupilforge.engine import Engine

def no_trees(mesh):
    arc_left.build(mesh)
    arc_right.build(mesh)
    arc_approach.build(mesh)
    mesh.occupied_rooms = True

with Engine("hip", city="boulevard") as engine:
    frames = [86, 98, 177]
    original, baseline = engine.preview(frames, hold=True)
    try:
        engine.replace_buildings(no_trees)
        changed, comparison = engine.preview(frames, compare=True)
    finally:
        engine.replace_buildings(boulevard.buildings)
    restored, check = engine.preview(frames)
    assert restored["revision"] == original["revision"]
    assert (check == baseline).all()
```

Use the matching native library and `Engine("native", city="boulevard")` for CPU. Call on the rendering thread. All model replacement methods keep the comparison image and invalidate cached views on success. A swap needs space for a second set of scene buffers. The script above keeps the images in RAM. Export the chosen revision after previewing it again. See [local timings](benchmark.md#city30--replacing-the-district).

### Edit a city shader in Python

In a trusted checkout on HIP, keep one Python session open. Save a change to the body of `pupilforge/metropolis.hip` between calls. Keep the kernel signature, memory layout, sample indexing and units compatible. An incompatible GPU program can still crash the process. This developer API runs local code and is intentionally absent from the MCP tools.

```python
from pupilforge.engine import Engine

with Engine("hip", city="boulevard") as engine:
    frames = [24, 98, 192]
    values = dict(lens=1.098, ev=0.395, road=0.88, density=1.205)
    _, before = engine.preview(frames, values, hold=True)
    input("Save the shader edit and press Enter. ")
    if engine.reload_shader():
        report, comparison = engine.preview(frames, values, compare=True)
        print(report["baseline_revision"], report["revision"])
```

The comparison is an RGB array with the original above the new rendering. The geometry and sign atlas stay on the GPU. The first lit view on HIP compiles only the lighting path. Budget a separate compilation the first time you ask for clay in that revision. If the clay shader fails to load, lit previews remain available. Unchanged code returns `False`. A new program is compiled and tested with a 72 × 128 single-sample render before the swap. Compilation or validation errors raise an exception while the working program remains available. A successful swap clears the light, image and search caches. Inspect the new view before exporting with its revision.

Call only between draws on the same thread. Restart Python after editing other source files, changing any buffer layout or changing installed fonts. Rebuild the library for native CPU changes. The worker stores no compiled files itself. System tools and GPU drivers may cache data independently.

### Boundaries

Tool arguments cannot select paths or execute code. Trust the host command, SDK, native library, input media, FFmpeg and destination before use. The worker isolates native crashes and provides no security sandbox. Requests run serially with a 64 KiB line limit. On worker loss, repeat the held preview. A connected model provider may receive images and reports from your client. Use only media you may share.

Limit exports to avoid filling the disk. The worker streams a single MP4 into a temporary folder in the output directory, verifies the decoded count, size and rate, then publishes a unique filename on the same volume. Check the reported SHA-256. A timeout or hard interruption can leave a hidden `.pupilforge-*` folder. Use a local filesystem with hard-link support on Linux or macOS.

Codex CLI was exercised through preview, optimize and a short MP4 export. Claude Code configuration is supplied for testing. Its signed-in end-to-end run is still unverified.

### Replace the wheel and hand in Python

On the boulevard, `replace_steering` swaps the hand, jacket and wheel between draws. Try changing the surface roughness on the hand while keeping both poses. Inspect the returned RGB array `pair` with the original above the edit.

```python
from pupilforge import cabin
from pupilforge.engine import Engine

def matte_hand(mesh, *, braced=False):
    cabin.steering(mesh, braced=braced)
    for i, surface in enumerate(mesh.materials):
        if surface[-1] == 40:
            mesh.materials[i] = (*surface[:3], 0.84, *surface[4:])

with Engine("hip", city="boulevard") as engine:
    frames = [165, 184, 192]
    original, image = engine.preview(frames, hold=True)
    try:
        engine.replace_steering(matte_hand)
        changed, pair = engine.preview(frames, compare=True)
        assert changed["revision"] != original["revision"]
    finally:
        engine.replace_steering(cabin.steering)
    restored, check = engine.preview(frames)
    assert restored["revision"] == original["revision"]
    assert (check == image).all()
```

Pass a trusted Python builder. The engine calls it on two fresh meshes, first with `braced=False` and then with `braced=True`. Keep the same triangle order, materials and UV mapping between the two poses. The hand must move between them. All vertices must stay within 65 cm of the wheel hub. The next draw applies the grip pressure for the requested frame. Replacing an identical model returns `False`.

Call the method from the rendering thread. HIP and the [native backend](native.md) support this on both boulevard windshields. The CLI and MCP interfaces do not accept Python builders. See the [grip timings](benchmark.md#city32--replacing-the-wheel-and-hand).

### Compare two takes

After a material or model edit, compare the same shot rendered twice. In a source checkout, pass two trusted portrait exports and an unused output path.

```sh
python -B compare_takes.py before.mp4 after.mp4 --out review.jpg
```

The [example sheet](city.md#city32--a-changing-grip-and-wet-wheel-paths) shows A on the left and B on the right. The script decodes both movies sequentially, holds the best crops in memory and writes one JPG or PNG. It prints JSON to stdout. Each record gives a one-based frame, a zero-based crop in original pixels as `[x, y, width, height]` and a score. Use the frame number to check adjacent frames before adopting an edit.

By default the script expects matching start times, dimensions and frame counts. Number both takes from frame 1. Use 24 fps and portrait clips at 640, 1280 or 1920 pixels high.

For a short test of a late change, supply the original first scene frame of the excerpt. In this example A contains the original 192 frames and B contains the last 24.

```sh
python -B compare_takes.py full.mp4 tail.mp4 --after-start 169 --out tail-check.jpg
```

Use `--before-start` when A is an excerpt. An omitted start defaults to 1. Supplying either start compares only the overlap and reports absolute scene frame numbers. Both clips must lie within frames 1–192. If the sizes differ, the script downsamples each larger frame to the smaller grid. The reported `xywh` coordinates refer to that grid. Expect differences from filtering and compression. The script does no motion alignment.

The upper half, next third and bottom sixth are scored independently. Differences below a small threshold are suppressed after downsampling. Edge detail helps resolve changes to distant buildings during camera motion. This is a way to locate visible differences. Compression, a moved camera or a change in exposure can dominate the ranking. A higher score says nothing about whether the change looks better.

## Compare steering and braking in one worker

Version 0.25 adds `drive_search` to `boulevard` and `boulevard-wet`. Rebuild the [native library](native.md) after switching revisions. Use one resident worker per accelerator. NumPy advances the candidate vehicles together in RAM. The HIP path overlaps CPU image processing with GPU tracing. An agent receives a JSON record and a paired image. The action creates no media files.

Start with a deliberately hard input. In an MCP client call `drive_search` with this object.

```json
{"drive":{"steer":5,"brake":5.8,"grip":0.61},"count":256,"rounds":3,"glass":"clear","values":{"lens":1.043}}
```

For a one-off CLI check, use a fresh output filename or omit `--out` for JSON only.

```sh
python -B -m pupilforge --backend hip --city boulevard drive_search --drive '{"steer":5,"brake":5.8,"grip":0.61}' --values '{"lens":1.043}' --out review.jpg
```

1. Inspect `before.failures`, `after.failures` and `history`. A status of `unresolved` means at least one motion constraint still fails. A status of `review` still needs visual review. Reject newly obstructed views or implausible motion even if the score improves.
2. Read the top 4 × 3 grid and corresponding bottom grid in row order using `frames`. The top shows the input, the bottom the proposal. Locations include peak excursions, neighbours and independent sample times. `image_review` measures mean absolute 8-bit RGB changes between takes and between consecutive frames within each take. Large changes can indicate a fast glance or a rendering issue. Inspect both. `sensor_fov_deg` is horizontal and vertical pinhole coverage before the sensor warp.
3. Call `preview` with the **returned** `drive`, `values`, `revision` and `glass`. Add `quality: "full"` and one to three frame numbers. For the original take use `baseline` as `drive` and `baseline_revision` as `revision`. Inspect a contiguous motion window and the other windshield separately. A glass change needs a new preview and revision. Omitting `drive` restores authored motion. Passing `{}` explicitly requests the default simulated drive.
4. Only after review, pass the four replay fields to `export` in a write-enabled session. Limit output with `start_frame` and `frames`. The revision binds the trajectory, scene and backend. Preserve the returned look separately. Hold/compare and lighting optimization apply to authored motion only.

Each round includes the incumbent in 16–1024 samples, with 1–6 rounds. All 192 times use 96 Hz dynamics. The search changes only braking demand (m/s²) and steering correction scale. Entry speed (m/s), starting offset (m), friction on wet asphalt and paint, and deck roughness stay fixed. Counts include repeated settings. `simulation_ms` measures search and scoring. `total_ms` also includes trajectory replay and paired image construction, excluding worker startup, JPEG encoding and transport. These are two rendered takes at selected times, even for thousands of simulated trials.

The bicycle model and spring response are animation approximations. Head motion follows the calculated pitch, roll and heave. The camera path, traffic bounds, hand poses, road profile and blade spray have authored components. No impact dynamics, off-road driving, anatomical solver or independent ground truth for realism is provided. Use full sequences to check for missed events.

To carry the same proposal across processes, run the following in a POSIX shell. The CLI starts a new renderer for each invocation. Use MCP for repeated changes.

```sh
pupilforge --backend hip --city boulevard drive_search --drive '{"steer":5,"brake":5.8,"grip":0.61}' --report proposal.json --out pair.jpg
pupilforge --backend hip --city boulevard review --from-report proposal.json --out events.jpg
pupilforge --backend hip --city boulevard preview --from-report proposal.json --quality full --frames 61 62 63 --out detail.jpg
```

Check the images and the remaining constraints. To render a selected interval, use `pupilforge --backend hip --city boulevard export --from-report proposal.json --start-frame 56 --frames 24 --output-dir out`. The CLI rejects direct export from an unresolved search report. Replay uses the same backend, scene, revision and settings. Changing Python sources, shaders, sign artwork or the trajectory can require a fresh search. Keep reports from your own trusted jobs. A revision check prevents stale reuse and does not authenticate a file.
