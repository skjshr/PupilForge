# Compare CPU rendering on a common scene

[bench_scene.py](../bench_scene.py) runs a small visibility workload. Its purpose is to check that two renderers see the same triangles and to measure the cost of redrawing those triangles as the camera moves. The result says little about the speed of complex lighting, glass, motion blur, production shots or GPU rendering.

## Run from a checkout

Follow [CPU scene setup](studio.md#run-on-cpu) first. Set `PUPILFORGE_TRACER` to the absolute path of your own matching scene library. The first command works with no Blender installation. The second runs an existing trusted Blender executable in background mode, with factory startup and script auto-execution disabled. Neither command installs software.

```powershell
python -B bench_scene.py --threads 4
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
python -B bench_scene.py --threads 4 --blender $blender --out comparison.png
```

For a POSIX shell, use the local absolute executable path in place of the example.

```sh
python -B bench_scene.py --threads 4 --blender /opt/blender/blender --height 360
```

The script prints JSON to stdout. Use `--height 90`, `180` or `360` to reproduce the three sizes below. Supported heights are multiples of 18 from 36 through 720. Defaults are 180 pixels high, 8 samples per pixel, 5 timed draws after one initial render and up to 4 rendering threads, respecting a lower `PUPILFORGE_THREADS` default. `--threads` explicitly requests a count between 1 and 32, limited by the CPUs available to the process. Both engines use the same requested budget. Support threads in Blender or Python can still run.

An optional fresh `.png` shows PupilForge, Cycles and 4× the absolute linear difference from left to right. All three are clipped to [0, 1] and converted to sRGB for this image only. The comparison uses a single temporary 32-bit EXR to read the final Cycles result in background mode. It is removed when the call ends. Set the launcher’s temporary directory to a suitable volume before starting Python if needed. The benchmark writes no frame sequence.

## What the clocks measure

- Both workloads use five overlapping panels built from the same eight triangle faces, a 16:9 pinhole camera looking along +Y with a vertical field of view of 44°, and no aperture, motion blur, separate lights or environment lighting. The warm draws alternate a 6.25 cm shift to either side, then return to centre. The scene hash includes the camera keys.
- Both renderers receive the same RGB radiances. PupilForge uses a black base with emission and an index of refraction of 1. Cycles uses emission nodes. Each has a bounce cap of one. Cycles uses a box pixel filter, persistent scene data, fixed sample count and no denoising. Sampling sequences and edge coverage differ.
- `setup_ms` covers scene construction inside each running process. PupilForge includes loading the native tracer and preparing transforms. Blender has already started when its scene timer begins. These values exclude interpreter and application launch. `first_ms` times the first render after setup. `warm_ms` contains the later draws and `median_ms` is their median.
- PupilForge calls the stage’s linear trace directly with precomputed frame transforms, bypassing the preview image cache and display processing. Blender updates the camera and calls its render operator. The latter includes scene synchronization and render management. These are wall times at different API boundaries on one machine, with PupilForge running first. EXR transfer, PNG conversion and process startup are outside the timed draws.
- `separate_preview` times a PupilForge display preview from an empty image cache, then repeats that view with linear radiance already in memory. Each request still develops a monitor image. Those times are excluded from the cross-engine comparison.

The final centred view is compared in scene-linear RGB before display transforms. The script reports mean absolute error, root mean square error, peak error and intersection over union of foreground pixels (maximum RGB channel above 0.04). It withholds the ratio if mean absolute error reaches 0.01, foreground overlap drops below 0.97 or the reported thread counts differ. These checks flag gross mismatches. They cannot establish general render quality.

## Local observations

Windows 11, Ryzen 9 5900X, 4 tracing threads, PupilForge 0.27 development checkout with the native scene library and Blender 4.4.3 Cycles CPU. Each range spans two runs of five warm camera changes at 8 samples per pixel. This was a shared development machine. Other work was running, and the Python sources were being edited between runs. The fixture hash began with `1390672de2a80ebe` in all six runs.

| Size | PupilForge warm median (ms) | Cycles warm median (ms) | Linear RGB MAE | Foreground IoU |
| --- | ---: | ---: | ---: | ---: |
| 160 × 90 | 10.11–10.62 | 8.71–13.54 | 0.00177 | 0.99456 |
| 320 × 180 | 24.36–25.39 | 25.87–42.38 | 0.00084 | 0.99798 |
| 640 × 360 | 96.53–133.78 | 102.80–124.20 | 0.00046 | 0.99876 |

At 320 × 180 the separate PupilForge preview took 46.0–48.9 ms to fill a 921,600-byte cache and 4.59–5.27 ms per median repeated preview. The difference image showed errors concentrated at the panel edges. At the smallest and largest sizes the faster engine changed between runs. Benchmark your own workload on an otherwise idle machine and keep the full JSON record, including revisions, before claiming a speed gain.
