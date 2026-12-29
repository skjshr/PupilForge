# Night expressway • 3D study

This mode builds and shades the entire scene locally. It does not open the dashcam clip, load a photographic road texture, or use the screen-space test track. The traffic, cockpit and skyline are original models. No external scene files are needed.

## Render a take

For the clear view on CPU, follow the [native build instructions](native.md). The commands below use a Windows RX 9070 XT with ROCm 7 and HIPRTC at device 0. Start in the repository root with the same Python environment as the CLI. Optional Pillow and local Japanese system fonts produce Japanese signage. The English fallback uses OpenCV. No fonts are bundled.

```sh
python run.py --backend hip --city clear preview --frames 9 32 58 --out geometry.jpg
python run.py --backend hip --city wet preview --quality full --frames 58 --out through-glass.jpg
python run.py --backend hip --city wet export --height 1920 --frames 72 --output-dir out
python show_geometry.py --frame 10 --out clay.png
```

For repeated work, put `--city wet` or `--city clear` before `serve` in the [agent configuration](agents.md). The host chooses the scene. The worker keeps geometry on the GPU across requests. Set a client timeout over 300 seconds for a 72-frame full-resolution export. Start with 640 for quick review. Use 1280 or 1920 for judging highlights and motion. Each number denotes frame height in pixels. No rendered frame cache goes to disk.

The two modes share the same camera path, traffic, headlamps, tire spray and wet road. **Clear** retains reflection of the actual cockpit in the glass. It leaves the pane free of droplets and wipers. **Wet** adds refraction through moving water, a residual film and two physical wipers. The lens and sensor response apply to both. Duration is 1–72 frames at 24 fps, portrait and silent.

The van brakes 1.15 seconds into the shot. The sedan reacts at 1.86 seconds, followed by the viewer's car at 2.338 seconds. The camera dips, dashboard readout and pointers follow the speed change, and the suspension responds to expansion joints. The driver sees the other vehicles at different angles as the lanes curve.

## Renderer

- `geometry.py` packs smooth or flat triangles into a median-split bounding volume hierarchy per assembly. Wheels have independent axle transforms. Vehicles share geometry.
- `metropolis.py` sets up traffic, lighting, camera pose and the shutter interval. A 339 m radius arc runs down the deck. The shader recovers lateral offset and distance along the arc at each road intersection. This keeps lane paint, repairs, grooves and water in the same place as the car turns. The city, crash barriers, gantry, lamps, vehicles and instruments use mesh intersections.
- `metropolis.hip` traces the primary view, secondary reflections, local visibility and approximate spray. Rays sample object and wheel motion during each exposure. Street lights, brake lamps and headlights drive local illumination. Wet asphalt combines traced scene reflection with directional light lobes. This is a specialized direct-light renderer, with approximations for indirect light, glass, distant windows and atmospheric scattering.
- `sensor.py` applies depth-dependent haze, optical spread, lens distortion, highlight compression and fine grain. `camera.hip` handles windshield optics. `rain.py` updates water on the sloping pane.
- The verification in `tests/test_city.py` can run with `PUPILFORGE_TEST_HIP=1` on a supported GPU. It rejects any call to either the footage decoder or the original test track during a city render.

To reproduce both examples, pass `--values '{"ev":0.06,"density":1.14,"road":0.76}'` to the export command (POSIX quoting). Use mode `clear` or `wet`. The other controls stay at 1. The selected take keeps the brighter sky and reflected signs after visual comparison with the lower-exposure proposal. The before/after stills use frame 10. The standalone clay pass keeps the same camera and samples a fixed shutter instant. It omits lens defocus, colored light, markings and lettering.

In city mode, optimization explores frames 9, 29 and 55. It verifies consecutive triplets 45–47 and 63–65, then checks a proposed change at 1080 × 1920 on frame 46. The faster candidate ranking approximates the sensor response. Final selection is based on the actual renderer. Clear mode only searches exposure and bloom density. The optimizer holds road roughness fixed in both modes. Set it manually to compare surface finishes.

The road layout and signs are fictional. There is no route reconstruction, tire or fluid dynamics solver, driver body simulation, or general-purpose scene editor. Other GPU architectures are untested. A native CPU build supports the clear view. Choosing it on an unsupported device returns an error instead of substituting footage.
