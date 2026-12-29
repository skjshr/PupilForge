# Render the 3D city on CPU

Use `--backend native --city clear` for the [night expressway](city.md) without HIP. The native build runs the same geometry, camera path and material shader on CPU. Floating-point results can differ from HIP. The windshield and clay diagnostic still require HIP.

## Build once

Start in a trusted checkout with Python, NumPy and OpenCV. The build also requires a trusted local `g++` on PATH. This procedure was tested on Windows x64 with MinGW-w64 g++ 5.3.0 and Python 3.12.

Choose a private, writable location and an unused filename. Run the following in PowerShell.

```powershell
New-Item -ItemType Directory -Force -Path out | Out-Null
$lib = Join-Path (Get-Location).Path 'out/pupilforge-city-01.dll'
python -m pupilforge.native build --out $lib
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$env:PUPILFORGE_NATIVE = $lib
python run.py --backend native --city clear doctor
```

Compilation runs only on the explicit build command. Temporary build files live beside the output. The build refuses to overwrite an existing file. It uses `-march=native`, so build on the machine that will render.

## Check the result

```powershell
python run.py --backend native --city clear preview --frames 9 32 58 --out out/street.jpg
python run.py --backend native --city clear preview --quality full --frames 58 --out out/detail.jpg
python run.py --backend native --city clear export --height 640 --frames 3 --output-dir out
```

Video export requires FFmpeg with libx264 on PATH. Start with short previews at 360 × 640. On a Ryzen 9 5900X with 24 workers, one local run took 2.8 seconds to render the three preview frames and 25 seconds for frame 58 at 1080 × 1920, excluding startup. The renderer uses up to 32 CPU workers.

## Reuse or rebuild

In a new shell, set `PUPILFORGE_NATIVE` to the absolute path of the library you built. Rendering does not invoke the compiler or search for a library. Only load your own trusted builds. Loading a shared library executes native code before the compatibility check can run.

The build combines the vector helpers from `camera.hip`, the city shader from `metropolis.hip` and a CPU adapter that supplies pixel coordinates. At startup, the backend checks the compiled source fingerprint against the current code. If it reports a mismatch, build again with a fresh filename and update the environment variable. This check detects stale builds and cannot authenticate a binary.
