# City shots in 3D

This mode builds and shades the entire scene locally. It does not open the dashcam clip, load a photographic road texture, or use the screen-space test track. The traffic, cockpit and skyline are original models. No external scene files are needed.

## Commercial district · City11

On a left bend of radius 248 m the driver checks the right mirror. A sedan approaches on the right, indicates left and cuts in. The traffic ahead brakes. The sedan starts braking at 4.80 s and the driver responds at 6.05 s. At frame 192 the modeled hood is about half a metre from the sedan. Playback ends before contact.

Use the checkout commands below on the supported HIP device. These are the settings for the [0.10 release](https://github.com/skjshr/PupilForge/releases/tag/v0.10.0) in a POSIX shell. For CPU previews and exports of `boulevard`, [build the library](native.md) and replace `--backend hip` with `--backend native`. Only HIP renders droplets. Use Pillow and a Japanese system font for the Japanese sign designs. The English layouts need only OpenCV and NumPy.

```sh
settings='{"lens":1.159,"density":0.945,"ev":0.495,"road":1.15}'
python run.py --backend hip --city boulevard preview --frames 24 --quality full --clay --values "$settings" --out clay24.png
python run.py --backend hip --city boulevard preview --frames 24 --quality full --values "$settings" --out clear24.png
python run.py --backend hip --city boulevard export --height 1920 --frames 192 --values "$settings" --output-dir out
python run.py --backend hip --city boulevard-wet export --height 1920 --frames 192 --values "$settings" --output-dir out
```

- **Frame 24** looks into the convex mirror. `mirrors.py` builds the optical surface and the housing. The lit renderer redirects a ray through the camera, mirror and street at one shutter time. Reflected cars use the same geometry, lights and wet road shader as the forward view. The clay pass stops at the reflector. `arc_approach.py` builds the car park and station. Side window beads occupy a separate plane beyond the A-pillar and stay outside the wiper sweep.
- **Frame 64** shows the curved glass tower and the commercial displays. `arc_left.py`, `arc_right.py` and `arc_deck.py` build these blocks and the roadway. `marquees.py` draws four fictional displays in memory. The LED materials are attached to meshes. Reflections sample the scene in 3D.
- **Frame 98** shows the indicator, its reflection on the road and the passing car. `boulevard.py` integrates forward motion from the lateral trajectory and vehicle speed. The two axles drive wheel rotation and contact shading. A separate soft shadow covers the raised floorpan.
- **Frames 151–192** show the light change under the flyover, followed by the reflection of brake lamps in the hood. Some shop and office interiors use modeled furniture and people. Distant rooms use a parallax shader. Paint, spray, wet asphalt, local light spill and glass are approximations. The moving objects follow scripted trajectories.

### Where the water moves

For comparison with [City10](https://github.com/skjshr/PupilForge/releases/tag/v0.9.0), add 48 frames to the older timeline. From frames 96 to 129, follow the two strips behind the rear wheels as they cross the lane marker. Every two metres, `boulevard.rear_track` records the path and elapsed time of the rear axle along the curved road. Each ray hitting the road interpolates between these stations. Tyres push water aside, form rougher edges and leave a track that fades over the next 24 m. A separate volume integrates spray up to the first visible surface and picks up light from the brake lamps. Both effects follow the merging car. Other traffic uses a simpler wake. This is a local approximation of water displacement without a fluid cache.

At frame 185 the headlights catch the boot lid. At frame 192 look for the seat backs, side of the driver's head, recessed lamps and exhaust trim. A broad paint layer underneath the clear coat scatters reflections. The two low beams have a softer response on paint at close range.

### Camera and reflections

City11 samples a 7.4 ms shutter interval with a rolling readout. Road reflections combine a ray traced through the local water normal with a broad lobe from the sign emitters. The amount of reflected light depends on wheel tracks and drainage. The haze colour uses a reduced view of nearby bright surfaces, so objects just outside the frame have a limited effect on it.

To inspect a wider field of view, the following low-level example traces a landscape frame on HIP. The portrait crop is not stretched. It omits the windshield water pass. This returns an RGB byte array in memory.

```python
from pupilforge import sensor
from pupilforge.engine import controls
from pupilforge.metropolis import Motorway

scene = Motorway(boulevard=True)
try:
    scene.wet = False
    values = controls(dict(ev=0.495, density=0.945, lens=1.159, road=1.15))
    raw = scene.render(63, 972, width=1460, spp=24, road=values["road"], lens=values["lens"])
    rgb, lights = sensor.atmos(*raw, wet=False)
    image = sensor.develop(rgb, lights, 63, values)
finally:
    scene.kernel.close()
```

## Night expressway · City07

For the clear view on CPU, follow the [native build instructions](native.md). The commands below use a Windows RX 9070 XT with ROCm 7 and HIPRTC at device 0. Start in the repository root with the same Python environment as the CLI. Optional Pillow and local Japanese system fonts produce Japanese signage. The English fallback uses OpenCV. No fonts are bundled.

```sh
python run.py --backend hip --city clear preview --frames 12 51 134 --out geometry.jpg
python run.py --backend hip --city wet preview --quality full --frames 137 --out through-glass.jpg
python run.py --backend hip --city wet export --height 1920 --frames 144 --output-dir out
python run.py --backend hip --city clear preview --clay --frames 84 --out clay.png
```

For repeated work, put `--city wet` or `--city clear` before `serve` in the [agent configuration](agents.md). The host chooses the scene. The worker keeps geometry on the GPU across requests. For long jobs use the CLI. The MCP worker has a 300-second limit per city request. Start with 640 for quick review. Use 1280 or 1920 for judging highlights and motion. Each number denotes frame height in pixels. No rendered frame cache goes to disk.

The two modes share the same camera path, traffic, headlamps, tire spray and wet road. **Clear** retains reflection of the actual cockpit in the glass. It leaves the pane free of droplets and wipers. **Wet** adds refraction through moving water, a residual film and two physical wipers. The lens and sensor response apply to both. Duration is 1–144 frames at 24 fps, portrait and silent.

A commuter train crosses at 14.6 m/s as the car leaves the shelter. The van brakes 2.86 seconds into the shot. The sedan reacts at 3.57 seconds, followed by the viewer's car at 6.05 seconds. The camera dips, dashboard readout and pointers follow the speed change, and the suspension responds to expansion joints. The closest gap from the modeled hood to the sedan at frame 192 is about 52 cm. This take stops before contact.

City07 uses the axle locations to place tire shadows, with a separate soft shadow underneath the body. Tire spray, road wetness and microfacet slopes are procedural approximations. The road is a bounded analytic surface. Paint, paving repairs and puddles use road coordinates. The front wheels of the truck sit inside open arches. Tile courses and facade panels follow the curvature of the street. The instrument cluster has a curved transparent shield. It reflects nearby trim and approximates visible lights through the back window.

## Compare focal lengths

Use `--values '{"lens":0.92}'` (POSIX shell) in either city mode. The multiplier scales the focal length used to generate rays. The range is 0.92–1.23, default 1. In the checkout, use `python show_geometry.py --frame 84 --lens 0.92 --out wide-clay.png` for the corresponding clay camera. To compare frames in RAM with a single scene load, use the [MCP example](agents.md) or Python.

```python
from pupilforge.engine import Engine

with Engine("hip", city="clear") as renderer:
    frames = [51, 84, 144]
    renderer.preview(frames, {"lens": 1.0}, hold=True)
    info, rgb = renderer.preview(frames, {"lens": 1.15}, compare=True)
```

A new lens retraces the scene. The response contains the settings for the new view and the held baseline. No image is saved by this code.

## Renderer

- `geometry.py` packs smooth or flat triangles into a median-split bounding volume hierarchy per assembly. Wheels have independent axle transforms. Vehicles share geometry.
- `railway.py` places a straight steel bridge over the curved road. Five instances share one `commuter.py` carriage mesh and its passenger silhouettes. The train moves while the bridge stays fixed. `highway.py` places the shelter, `city.py` builds office and shop interiors, and `estate.py` adds the station wagon.
- `metropolis.py` sets up traffic, lighting, camera pose and the shutter interval. The expressway bends right at a 339 m radius and the boulevard bends left at a 248 m radius. The shader recovers lateral offset and distance along the arc at each road intersection. This keeps lane paint, repairs, grooves and water in the same place as the car turns. The city, crash barriers, gantry, lamps, vehicles and instruments use mesh intersections.
- `metropolis.hip` traces the primary view, secondary reflections, local visibility and approximate spray. Rays sample object and wheel motion during each exposure. Street lights, brake lamps and headlights drive local illumination. The emitters on the moving vehicles follow the shutter samples. Wet asphalt combines traced reflection with finite lamp highlights. The projected width of a rear lamp increases at grazing incidence. Directional wear, drainage, wheel paths, patched paving and worn lane markings modulate the surface. This is a specialized direct-light renderer, with approximations for indirect light, glass, distant windows and atmospheric scattering.
- `sensor.py` applies depth-dependent haze, optical spread, lens distortion, highlight compression and fine grain. `camera.hip` handles windshield optics. `rain.py` updates water on the sloping pane.
- The verification in `tests/test_city.py` can run with `PUPILFORGE_TEST_HIP=1` on a supported GPU. It rejects any call to either the footage decoder or the original test track during a city render.

To reproduce both City07 examples, pass `--values '{"ev":-0.035,"density":1.18,"road":0.76,"lens":1.063}'` to the export command (POSIX quoting). Use mode `clear` or `wet`. The other controls stay at 1. The comparison uses frame 84. For the matching geometry pass in the checkout run `python show_geometry.py --frame 84 --lens 1.063 --out frame84.png` with HIP or append `--backend native` for the CPU build. Both backends use the resident scene and its shader. The wheel provides the same view through `preview --clay` at the selected preview quality. The lane directions match the overhead signs, and the rear demister and centre stop lamp sit inside the sedan's glass. Check frame 137 for the highlight roll-off on the trunk and frame 192 for the reflection of the brake lights on the hood. The clay pass keeps the same camera and samples a fixed shutter instant. It omits lens defocus, colored light, markings and lettering.

In city mode, optimization explores frames 12, 50 and 108. It verifies consecutive triplets 65–67 and 136–138, then checks a proposed change at 1080 × 1920 on frame 137. The faster candidate ranking approximates the sensor response. Final selection is based on the actual renderer. Clear mode only searches exposure and bloom density. The optimizer holds focal length and road roughness fixed in both modes. Set it manually to compare surface finishes.

The road layout and signs are fictional. There is no route reconstruction, tire or fluid dynamics solver, driver body simulation, or general-purpose scene editor. Other GPU architectures are untested. A native CPU build supports the clear view. Choosing it on an unsupported device returns an error instead of substituting footage.
