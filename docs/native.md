# Render the 3D city on CPU

Use `--backend native --city clear` to render the [night expressway](city.md) on CPU. Use `--backend native --city boulevard` for the [commercial district](city.md#city35--water-in-the-wheel-tracks). The expressway runs for 144 frames and the commercial district for 192, both at 24 fps. The native backend uses the same geometry, camera path and material shader as HIP. Floating-point results can differ. The clay diagnostic runs on CPU too. Use `--city wet` on the expressway or `--city boulevard-wet` in the commercial district for droplets and moving wipers. Both backends use the same windshield shader and can [switch glass in memory](agents.md#switch-windshields). The separate `--backend cpu` mode runs the short test track or a plate.

## Build the city library

Start at the root of a trusted checkout with Python 3.10 or later, NumPy, OpenCV and a trusted C++14-capable `g++` on PATH. The PowerShell example targets Windows x64. Use the same Python environment and checkout to build, verify and render.

Choose a private, writable location and an unused filename. **Rebuild when upgrading from 0.24.** Keep the old file for any earlier checkout that still uses it.

```powershell
New-Item -ItemType Directory -Force -Path out | Out-Null
$lib = Join-Path (Get-Location).Path 'out/pupilforge-city36-01.dll'
python -B -m pupilforge.native build --out $lib
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$env:PUPILFORGE_NATIVE = $lib
python -B run.py --backend native --city clear doctor
if ($LASTEXITCODE -ne 0) { throw 'Check the native library and Python environment' }
```

Check the JSON for `"backend": "native"`, `"scene": "city-clear"` and `"max_frame": 144`. Compilation runs only on the explicit build command. Temporary build files live beside the output. The build refuses to overwrite an existing file. It uses `-march=native`, so build on the machine that will render.

On Linux with GCC, use the same Python environment that will load the library. This example creates a private build directory under the current working directory.

```sh
build_dir=$(mktemp -d "$PWD/pupilforge-build.XXXXXXXX") || exit 1
export PUPILFORGE_NATIVE="$build_dir/city.so"
python -B -m pupilforge.native build --out "$PUPILFORGE_NATIVE" || exit 1
python -B -m pupilforge --backend native --city clear doctor
```

## Choose the backend and limit CPU use

With an explicit `--city`, `--backend auto` first tries HIP. If HIP startup fails, it can use the trusted absolute file path supplied via `PUPILFORGE_NATIVE`. Missing, relative or incompatible libraries cause the city request to fail. Use `--backend native` to skip GPU initialization or `--backend hip` to require the GPU. Without a city flag, `auto` keeps the portable test track as its default scene.

Set `PUPILFORGE_THREADS` in the launcher environment before creating the worker. Use an integer from 1 to 32. The native ray tracer uses the smaller of this limit and the available logical CPU count, accounting for processor affinity where Python exposes it. The default upper bound is 32. OpenCV, NumPy and FFmpeg may have their own worker threads. This limit applies to native ray tracing only.

```powershell
$env:PUPILFORGE_THREADS = '4'
python -B -m pupilforge --backend auto --city boulevard doctor
```

Read `backend`, `device` and `note` from the JSON. A native result includes the selected worker count. For multiple workers on one host, divide the CPU budget across processes or keep one resident MCP server. Use the latter to avoid duplicating scene data and initialization work.

## Check the result

```powershell
python -B run.py --backend native --city boulevard preview --frames 24 98 192 --out out/boulevard.jpg
python -B run.py --backend native --city clear preview --frames 12 51 134 --out out/street.jpg
python -B run.py --backend native --city boulevard-wet preview --frames 98 181 --out out/rain.jpg
python -B run.py --backend native --city clear preview --clay --frames 12 51 134 --out out/geometry.png
python -B run.py --backend native --city clear preview --frames 137 --crop 300 500 480 480 --out out/detail.png
python -B run.py --backend native --city clear export --height 640 --frames 3 --output-dir out
```

The first command shows the default three frames at 360 × 640 each. A crop renders at 1080 × 1920 before extracting the detail. Choose unused image names on each run. For repeated crop and exposure changes on one frame, keep an [MCP worker](agents.md) running to reuse its last full preview.

Video export requires FFmpeg with libx264 on PATH. The example writes only the opening three frames. Omit `--frames 3` for all 144 expressway frames or all 192 boulevard frames. Choose `--height 1920` for 1080 × 1920. The renderer uses up to 32 CPU workers. A full take may exceed the default 300-second MCP deadline. Use the CLI or set [the export timeout](agents.md) when launching the server from a current checkout.

## Reuse or rebuild

In a new shell, set `PUPILFORGE_NATIVE` to the absolute path of your existing build and run `doctor` again. Rendering does not invoke the compiler or search for a library. Only load your own trusted builds. A shared library can execute native code before the compatibility check runs.

The backend compares a fingerprint of the generated C++ program with the value embedded in the library. This catches changes to the windshield shader in `camera.hip`, the shader from `metropolis.hip` and the CPU adapter in `native.py`. It cannot authenticate a binary. Python-only changes to the camera path or meshes can use the existing build if the generated program and buffer layout are unchanged.

If you see `Native shader mismatch`, repeat the build block with a fresh filename such as `pupilforge-city36-02.dll`. Pass the updated `PUPILFORGE_NATIVE` to the process that launches the MCP server, then restart the server. A running worker keeps its original library loaded. Preview the updated shot before reusing settings from an earlier revision.
