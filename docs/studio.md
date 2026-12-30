# Render a new 3D scene

An agent writes a [scene document](scene-format.md) from your brief. PupilForge traces the geometry and returns pictures and measurements. The agent can change the scene in memory until the shot reads as intended. No external service, model download or Blender process is required by the renderer. A connected AI client has its own data handling and costs.

## Run on CPU

Start with the [installed package](../README.md#build-a-shot) and a trusted C++14 `g++` on PATH. Build the tracer once on the target machine. Pick an unused filename in a private folder. Rebuild under a fresh name when the packaged shader changes. Keep this separate from the older city library.

Linux shell

```sh
python -m pupilforge.tracer build --out "$PWD/pf-tracer.so"
export PUPILFORGE_TRACER="$PWD/pf-tracer.so"
pupilforge --backend native --scene new doctor
```

Windows PowerShell

```powershell
python -m pupilforge.tracer build --out .\pf-tracer.dll
$env:PUPILFORGE_TRACER = (Resolve-Path .\pf-tracer.dll).Path
pupilforge --backend native --scene new doctor
```

Set `PUPILFORGE_THREADS` to 1–32 to limit native tracing workers. The CPU builds use local CPU instructions. Never load a shared library supplied by a scene. In scene mode both `cpu` and `native` require this build.

## Run on GPU

The GPU path was exercised on Windows with a Radeon RX 9070 XT at device 0 and ROCm 7 with HIPRTC. Use `pupilforge --backend hip --scene new doctor` first. The shader compiles on worker startup. Keep the worker open for iterations. `auto` tries HIP and falls back to a configured CPU tracer if HIP startup fails. There is no automatic compilation of a CPU library.

For shape, timing and motion, use [conform](conform.md). For colour and light, use [reference matching](matching.md). For gravity, impacts or breakage, see [simulate](simulation.md).

## Direct a shot with an agent

Start from [either client configuration](agents.md). With the wheel installed, the following Codex entry starts a general scene on CPU. Substitute absolute paths on the host. Claude Code uses the same command, argument list and environment in its MCP configuration.

```toml
[mcp_servers.pupilforge]
command = "/absolute/path/to/python"
args = ["-B", "-m", "pupilforge", "--backend", "native", "--scene", "new", "serve"]
env = { PUPILFORGE_TRACER = "/absolute/path/to/pf-tracer.so", PUPILFORGE_THREADS = "4" }
tool_timeout_sec = 330
```

For HIP, use `"hip"` in place of `"native"` and omit the CPU environment. To allow saving, add `"--output-dir", "/absolute/path/to/takes"` **after** `"serve"`. For long exports set `--export-timeout` there too and allow a longer deadline on the client. Scene calls default to 300 seconds. A timeout resets the worker, including unsaved edits. Keep a copy of the last accepted document.

Try this prompt once connected.

> Build a two-second close shot of a red wooden spinning top on an oak table. Give it a brass pin so I can see it turning. Move the camera sideways while keeping the spinning top in view. Use PupilForge to inspect the first, middle and last frames. Compare lighting, check the full motion and show the biggest remaining defect. Keep proposals in RAM until I select the take.

### Iteration protocol

1. Call `describe` with `{"document":true}` for the current JSON, revision and object names. `new` starts with a replaceable sphere. Send `edit` with that `revision` and a complete `scene`, such as the [spinning top](scene-format.md#complete-example). For smaller changes pass a `patch` instead. It merges nested objects, replaces arrays and removes keys whose patch value is null. Invalid changes leave the previous scene active.
2. Call `preview` with `{"frames":[1,24,48],"layer":"clay","height":240,"samples":2}`. Check silhouettes and contacts, then change the layer to `beauty`. Other passes are `normal`, `depth`, `albedo` and `id`. Depth uses focus distance divided by focus distance plus ray distance.
3. Call `compose` with `{"subjects":["top","pin"],"frames":[1,24,48],"fill":0.61}`. The first row is the current shot. The second is a proposal. Inspect the pictures and the per-frame observations. To accept, send `edit` with the returned **original** `revision` and `patch`. Check the new revision against `candidate_revision`.
4. Compare independent edits with `compare`, for example `{"patches":[{"materials":{"red":{"roughness":0.45}}},{"exposure":-0.5}],"frames":[1,24,48]}`. Each row after the first starts from the original. Use `edit` on the selected patch. Run `optimize` to propose a lighting change and use the same acceptance step as for `compose`.
5. Call `review` to inspect every frame at reduced resolution. Inspect the returned `events[].frames` at higher resolution with `preview`. Check continuity between samples and whether a highlight, obstruction or fast change makes sense. Repeat the weakest step. Only one edit is active at a time.
6. With an output directory, call `save_scene` for self-contained JSON or `export` for a silent 24 fps MP4. Both take the accepted `revision`. Export can take `start_frame`, a frame count in `frames`, an even `height` and a sample count in `samples`. FFmpeg with libx264 is needed only for export. Files receive new names in the host folder.

## How framing and lighting proposals work

![The original aim misses a spinning top in two frames. A proposed camera adjustment recovers it in all three.](composition.jpg)

For this example the starting camera target was moved to `[0.21,0,0.06]`. The bottom row uses the `compose` result. It changed the aim and field of view while retaining the original eye path. The largest subject span measured 61.6% of frame height against a requested 61%.

`compose` uses the first visible surface at each pixel. Include the names of all pieces you want to measure, including children. `bounds` are normalized left, top, right and bottom. `fill` sets the largest width or height fraction across the sampled views. Zero pixels may indicate occlusion, glass, a subpixel object or an object outside the view. The solver can aim at a missing object's pivot. It checks proposals with a finer ID pass and retains the baseline if the score fails to improve or a previously visible sampled view loses the subject. It does not move the camera around an occluder. A deliberate close pass or off-centre composition can be better left intact.

`optimize` estimates the contributions of up to four static lights by rendering with each disabled. It evaluates combinations of powers and exposure together in memory. The default is 256 candidates per round over three rounds. Only the leading proposal gets a full comparison against the original at 256 pixels high and eight samples per pixel. A worse score or excessive clipping keeps the original. Indirect highlight limiting makes the initial estimate approximate.

For a target colour, pass e.g. `{"targets":[{"rect":[0.25,0.35,0.5,0.4],"rgb":[0.52,0.36,0.23]}]}`. Rectangles are normalized x, y, width, height from top left. Targets use display sRGB means, whereas material values use linear RGB. Neither solver judges photorealism.

## CLI and Python

To replay a proposal, keep the input scene, backend and renderer version fixed. Inspect the comparison before applying. These commands use a POSIX shell and fresh filenames.

```sh
pupilforge --backend native --scene new compose --subjects subject --fill 0.45 --out pair.jpg --report camera.json
pupilforge --backend native --scene new apply --from-report camera.json --out reframed.json
pupilforge --backend native --scene reframed.json optimize --out lighting.jpg --report light.json
pupilforge --backend native --scene reframed.json preview --from-report light.json --frames 1 --out test.jpg
pupilforge --backend native --scene reframed.json export --from-report light.json --frames 12 --height 360 --samples 8 --output-dir takes
```

Use Python for an in-process loop. Each preview returns a metadata dictionary and an RGB8 NumPy image. Supply a Python scene dictionary, a file path or a sample name.

```python
from pupilforge.studio import Studio

with Studio("workbench", "native") as studio:
    changes = [{"exposure": -0.5}, {"exposure": 0.5}]
    report, image = studio.compare(changes, frames=[1, 36, 72], height=192, samples=2)
    # After inspecting the sheet, accept the second change if it looks better.
    selected = studio.edit(report["revision"], patch=changes[1])
    detail, frame = studio.preview([36], height=720, samples=32, revision=selected["revision"])
```

## Resource and quality limits

- A scene request has a 1 MiB line limit over stdio. Load larger trusted documents (up to 32 MiB) with `--scene path.json` on the host. An agent can reuse declared meshes and textures, but cannot open new file paths. For a scene with external assets, retrieve `describe` with `document=true` and keep the edited JSON beside the original assets. `save_scene` and CLI `apply` reject those scenes.
- Identical shapes share geometry. A change to an object's pose, material or light keeps the uploaded geometry. Changing only exposure can reuse linear renders. The 64 MiB preview cache is separate from scene buffers, textures and temporary images. Keep one worker per GPU and begin with small previews. Review and video export stream frames without keeping image sequences on disk.
- The renderer supports rough materials, reflections, refraction, emissive surfaces, direct lighting, indirect bounces, fog, camera aperture and motion blur. Low sample counts can show grain in glass, shadows and defocus. The display pass limits indirect outliers, adds subtle scatter, rolls off highlights and filters lower-sample renders.
- Motion uses authored or simulated transform tracks. The shutter approximates camera and object translation and rotation using neighbouring orientations and the shorter turn between them. Subframe deformation, cloth and fully coupled fluids are outside this version. Continuous collision tests cover selected sphere contacts. [Buoyancy](buoyancy.md) couples a ball to a wave surface. [Two-link IK](ik.md) accepts contact intervals and joint targets. [Joint and morph animation](deformation.md), [linear water waves](water.md), [rigid contacts](physics.md) and [box fracture](fracture.md) have separate limits. OBJ uses one material per instance and supports authored UVs with a triplanar fallback. The specialized road simulation remains in `--city`.
