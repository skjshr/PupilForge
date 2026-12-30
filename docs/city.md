# City shots in 3D

This mode builds and shades the entire scene locally. It does not open the dashcam clip, load a photographic road texture, or use the screen-space test track. The traffic, cockpit and skyline are original models. No external scene files are needed.

## City35 · water in the wheel tracks

![The sedan at frame 98 in three passes, from geometry to rain.](city35.jpg)

[Watch the three passes together](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-breakdown.mp4). The [clear](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-clear.mp4) and [wet](https://github.com/skjshr/PupilForge/releases/download/v0.24.0/City35-wet.mp4) videos share the same camera and [look settings](#city24--wet-pavement-and-car-reflections). Each uses 32 street samples per pixel. The untextured pass uses the [paired geometry view](#city29--compare-the-drivers-view-with-the-geometry) with a fixed shutter instant.

- **Frame 63**. Flooded wheel tracks return long reflections from signs. The sedan's position in the animation cuts two fresh tracks across the water as it changes lanes. The free surface and spray are approximations.
- **Frames 117 and 174**. Look through the rounded corner into the lit work floor, past a closed shutter and into the prep kitchen behind the outside stairs.
- **Frame 182**. The undertray ends at the wheel wells. The tyres have grooves across the shoulders and a small allowance for the contact footprint. The wheels rotate as rigid meshes. The shadows and water plume are approximate.

The [renderer source](https://github.com/skjshr/PupilForge/tree/71ddaa799557e5d2cf6b656fef74308e61db1061) packs 612,562 triangles and an analytic road. Rebuild the [native CPU library](native.md) when upgrading. In a running session [step through the braking sequence](agents.md#check-motion) and [write just the final second](agents.md#render-a-short-interval).

## City34 · braking and the mirror check

![Clear-glass crops of the office, tyre shadows and grip. City33 is on the left, City34 on the right.](city34.jpg)

The two columns use the same [camera path and look settings](#city24--wet-pavement-and-car-reflections). At frame 50 the light above the parapet comes through gaps between the tower fins. The street reflects in front of the lit rooms. The exposure lasts about 9.1 ms on the road and up to 12.1 ms during the mirror check, with a 3.9 ms readout.

At frame 182 the tyres still cast a dark shadow at each contact patch. A little light reaches under the bumper between them. This is an approximation based on the gap to the following headlamps and the height of the moving car. The thumb now crosses the stitching on the front of the wheel. Watch the pad compress and the tendons rise during braking.

[The source](https://github.com/skjshr/PupilForge/tree/2b21b1393daf100d13ddb16c63a1bba71fb93394) packs 608,224 triangles plus the analytic road. Use the [interval export](agents.md#render-a-short-interval) to inspect frames 169–192, including rain or wipers if selected. [Compare a shorter test against the full movie](agents.md#compare-two-takes) without rendering the approach again. Rebuild the [native library](native.md) after changing the shader.

## City33 · a walk around the sedan

![Three views of the same sedan at frame 98. The lower row shows the matching unshaded geometry.](city33.jpg)

To check what sits behind the silhouette, hold traffic at frame 98 and move the camera around the car. Compare the lower edge of each door with its reflection in the wet road. Watch the building behind the sedan emerge as the eye crosses the rear corner. The two panels use the same lens and pose. The light and shutter samples still span the original exposure.

```sh
python inspect_boulevard.py --orbit-pair --at .55 --height 720 --samples 24 --out side.png
python inspect_boulevard.py --orbit-pair --height 720 --samples 24 --out orbit.mp4
```

Run from a source checkout on HIP, or add `--backend native` after [building the CPU library](native.md). Use a new output path each time. Use `--pov-pair --height 960` in place of `--orbit-pair --height 720` to follow the driver’s head instead.

[This scene](https://github.com/skjshr/PupilForge/tree/4c02aa0012b82e268376cca384a483b8de140b0d) contains 606,894 packed triangles and an analytic road. The two occupants behind the hotel and bookshop windows each have 13 poses. Rewinding a preview rewinds those actions. Standing passengers are visible through the bus windows.

In the [clear-glass drive](#city24--wet-pavement-and-car-reflections), check how the spray leaves the rear tyre during the merge at 4.04 seconds. At 7.96 seconds, the high brake light is visible through the rear glass. Its reflection spreads over the wet boot. On the road, shallow waves break the nearby reflection of a sign while the distant highlights form long streaks.

## City32 · a changing grip and wet wheel paths

![City31 on the left and City32 on the right. Crops of the street, the wet road and the driver’s hand were selected from aligned frames.](city32.jpg)

This [automated comparison](agents.md#compare-two-takes) scanned the 192 frames from each clear-glass export. It picked frames 106, 50 and 179 for the top, middle and lower parts of the image. The changes at the sliding door in the top row are subtle.

At 2.58 seconds, compare the exit lane with the suspended signs. The boulevard now has shallower pools and a wider transition from exposed aggregate to a connected water film. The rough asphalt catches scattered light. Smooth patches return a narrower image of the signs, with less extra light from the broad reflection of the same source.

Look beyond the sedan to the partly open sliding door and blind at 4.38 seconds. Near 7.33 seconds the side windows reveal a staircase. At the final stop the skin between the thumb and index finger folds over the wheel. The dashboard gives the underside of the grip a cool fill.

[This revision](https://github.com/skjshr/PupilForge/tree/f5daf956e0a86ebd5fa7965fccf30df130f6214d) has 602,652 packed triangles plus the analytic road. Use the [boulevard settings](#city24--wet-pavement-and-car-reflections) for this eight-second shot. [Swap the steering assembly](agents.md#replace-the-wheel-and-hand-in-python) to try other hand poses in the running scene. Rebuild the native library for CPU when changing the shader.

## City31 · night markings and clearcoat

[The City31 lighting pass](https://github.com/skjshr/PupilForge/tree/f72cab0995263f314e1df17e7d023e4d9ea31377) keeps the City30 camera and traffic. Use the [same settings](#city24--wet-pavement-and-car-reflections). At frames 56 and 72, the left divider runs in shorter intervals beneath the exit sign. The beads in the marking return more light when the eye is close to the headlamp axis. The return uses the lamp beam and its visibility. At frames 188 and 192, compare the individual LEDs behind the rear window with their softer reflection on the boot. A film tied to the moving car spreads the reflected ray on upward-facing paint.

The [0.23.0 videos](https://github.com/skjshr/PupilForge/releases/tag/v0.23.0) show City30. For a CPU comparison, [build a separate library](native.md) for each checkout.

## City30 · shopfronts and stop lamps

![The car changes lanes at 4.04 seconds and brakes at 7.96 seconds. Each shaded frame is paired with the geometry at the centre of the exposure.](city30.jpg)

At frame 98, look past the turning indicator to the shop windows. The awnings, projecting bays and recessed entrances break up the rows of windows. Near frame 177 an external staircase crosses two floors. At frame 192 the seats show through the rear window and the high stop lamp reflects off the boot lid. Individual reflector cups change brightness as the car pitches. The occupants remain posed.

The [three videos](https://github.com/skjshr/PupilForge/releases/tag/v0.23.0) were rendered on an RX 9070 XT from [this revision](https://github.com/skjshr/PupilForge/tree/5512af3b1aa255707557ccb92cb4dbc79867772f) with 601,096 packed triangles and an analytic road. Both 1080 × 1920 views use [these settings](#city24--wet-pavement-and-car-reflections) and 32 samples per pixel. To check the entire shot against its geometry, use the [paired camera commands below](#city29--compare-the-drivers-view-with-the-geometry). The left panel uses 24 samples and the clay pass uses four at the centre of the shutter.

The native CPU backend now also renders the windshield, droplets and wipers. [Rebuild the library](native.md) for 0.23.0 and select `--backend native` in place of `--backend hip`. To iterate without rebuilding traffic, [replace the district](agents.md#replace-the-buildings-in-python) from Python.

## City29 · compare the driver's view with the geometry

![The sedan signals as it cuts in at frame 98. The same car, guardrail and shop fronts appear in the unshaded view on the right.](city29.jpg)

From a source checkout, inspect a single instant before committing to the full shot. The first command shows frame 63. The second streams all 192 pairs to FFmpeg at 24 fps without writing a frame sequence. Use fresh output names. The example defaults to HIP. For CPU rendering, rebuild the [native library](native.md) from this revision and add `--backend native`.

```sh
python inspect_boulevard.py --pov-pair --at .3246 --height 960 --samples 24 --out bend.png
python inspect_boulevard.py --pov-pair --height 960 --samples 24 --out drive.mp4
```

The two 540 × 960 panels share the driver's pose, frame number, focal length and lens distortion. The left side shows the shaded scene through clear glass, including motion during the exposure. The right side traces the geometry at the centre of the exposure with up to four samples per pixel. The blank panels and plain road on that side show where lettering, lane paint and reflected light come from shading. An eight-pixel divider brings the movie width to 1088.

Watch the long reflections on the bend at 2.58 seconds. The water film bridges the aggregate in shallow depressions. The surface slopes turn with the bend. At 4.04 seconds the sedan's tyres displace water and the spray opens up behind the tread. These are local approximations. Use the [City28 source](https://github.com/skjshr/PupilForge/tree/v0.22.0) to reproduce the earlier reflections.

## City28 · braking at night

![Crops from the driver's clear view during braking, passing the restaurant and following the sedan.](city28.jpg)

The [clear](https://github.com/skjshr/PupilForge/releases/download/v0.22.0/City28-clear.mp4) and [wet](https://github.com/skjshr/PupilForge/releases/download/v0.22.0/City28-wet.mp4) movies use the [same settings](#city24--wet-pavement-and-car-reflections). The source packs 597,786 triangles, including gauge variants, plus an analytic road. Rebuild the [native library](native.md) when upgrading. The tagged 0.22.0 build requires HIP for rain. From 0.23.0 the native library also renders wet glass.

- At frame 24 the driver checks the right mirror. The shutter integrates for up to 18.3 ms during the glance and 13.8 ms when facing the road. The sensor readout takes 3.9 ms. Motion comes from sub-frame camera and object transforms.
- At frame 98 the amber indicator and light from the shop windows move across the turn. The bonnet keeps a fine layer of water in both movies. Clear glass removes the windshield droplets and wipers.
- At frame 157 a pendant lantern passes on the left. Look for the reader inside the bookshop at frame 178. The people are posed models.
- At frame 192 the sedan's plate sits in a pressed recess with a mounting surface and camera. The rear glass transmits light from the seats and a weaker view through the opposite pane. The stop lamp casts a short red reflection over the boot lid.

The [exterior movie](https://github.com/skjshr/PupilForge/releases/download/v0.22.0/City28-geometry.mp4) uses a half-frame shutter for the shaded row. Compare the taxi driver's profile and grip at 2.00 seconds with the geometry below. The clay row freezes the exposure at the centre of each frame. See [the camera commands](#follow-a-moving-taxi).

For the previous shots, see [City27 source](https://github.com/skjshr/PupilForge/tree/f604a9e22fdc3976e0d9c1db17741545326128cc) and the [City23 movies](https://github.com/skjshr/PupilForge/releases/tag/v0.21.0).

## City27 · headlights on wet asphalt

![Two cars approach the exterior camera with separate headlight reflections. Below, a view into the clock shop and the driver's hand on the wheel.](city27.jpg)

City27 uses 589,466 packed triangles and an analytic road. The panel above combines one frame from the [exterior inspection](#follow-a-moving-taxi) with two crops from the [clear windshield movie](#city24--wet-pavement-and-car-reflections). Both use the same moving traffic. Only the driver's view is part of the POV shot.

- At frame 88, look below the watch billboard. A spiral staircase passes behind the glass. A task lamp lights a workbench. The bank has a partly closed blind and a practice room in the music store has a piano. The figures in these rooms are static.
- At frame 135 in the exterior inspection, each low beam has a separate reflection. The lamps move with the pitching bodies. The taxi has a recessed grille, projector lenses and a curved bumper. The projected light uses two finite sources per car on the taxi and sedan. The distant vans use a single wider source.
- At frame 159, watch the taxi on the left. The wheel reflections break up where the tyres have displaced water. The track is a local approximation based on the axle positions. Spray from each taxi axle is clipped against the body and the road.
- At frame 192 the hand and stitched wheel have different amounts of defocus. Focus stays on the traffic. Two blur levels approximate a 2.2 mm entrance pupil.

Use the [City26 source](https://github.com/skjshr/PupilForge/tree/d947a12649a0a3ad2293116bba9fa11a1ca0782e) for comparison. Rebuild the [native library](native.md) when switching revisions.

## City26 · the taxi

![Three points of view in the same CG street. An exterior camera follows the taxi at frame 124. The lower panels show the taxi reflecting brake lights at 186 and the view from behind at 157.](city26.jpg)

City26 used 579,295 packed triangles and a procedural wet road. The exterior camera and both driver views above use the same street, traffic and lights.

- **Frame 63**. Watch the reflection of the bank sign cross the long puddles. Narrow ridges break up the image. The camera still picks up the smaller light sources between the wheel paths.
- **Frames 124–157**. The taxi's tyres and wheel covers spin inside fixed wheel wells. The taxi has a driver, a rear passenger, fitted seat covers and a fare display. The high red running lights end above the separate lower reflectors. Pass the hotel dining room, then a quieter bar with a cooler service opening.
- **Frames 178–192**. Look at the red highlights on the left as the sedan brakes. Each door changes the reflected view around its own crease. The occupants are static. The camera, suspension, wheel travel and surface normals change the reflections.

Render with [the boulevard settings](#city24--wet-pavement-and-car-reflections). Rebuild the [native library](native.md) after upgrading. To compare bodywork in one session, try [replacing a vehicle](agents.md#replace-a-traffic-model-in-python). The [City25 source](https://github.com/skjshr/PupilForge/tree/61d25e0f7938b62ece4ebf0647c59e1ab5c5a800) remains available for comparison.

### Follow a moving taxi

From a source checkout, follow the fleet cab from behind, along its right doors and around to the headlights. The camera motion during each exposure includes both the bend and the motion of this tracking rig. The traffic clock advances through boulevard frames 44–139. Both rows use the same camera and lens distortion. The upper row shows the lit street and the lower row shows its geometry.

```sh
python inspect_boulevard.py --taxi-pair --at .5 --height 624 --samples 24 --out taxi.png
python inspect_boulevard.py --taxi-pair --height 624 --samples 24 --out taxi.mp4
```

The example produces a 1080 × 1256 image or a four-second, 24 fps movie. Each panel is 624 pixels high with an 8-pixel divider. The shaded row uses 24 samples per pixel. The geometry pass uses up to four, so some grain is visible. Use `--height 360 --samples 3` to inspect the path quickly. The movie streams directly to FFmpeg. Use a new filename in an existing directory. Add `--backend native` for a matching CPU build.

## City25 · motion on the boulevard

![Bare geometry and lit render of the exit sign over the left lane, the wet roadway and a car entering on the right.](city25.jpg)

City25 used 563,325 triangles and an analytic road. Both views above use the same wider inspection camera at frame 63. The two portrait movies use the driver's view. Street names and route numbers are part of a fictional road layout.

- **Frame 22**. Look through the side glass at the nearest crash barrier. The zinc, exposed edges and water below the bolts follow the steel around the bend.
- **Frames 49–69**. A cantilevered exit sign clears the skyline. Its reflection passes from the pavement to the hood. The panel lighting approximates two floodlights and the angular response of reflective lettering.
- **Frames 86–120**. Winter branches pass in front of the shop windows. Two people walk beneath one umbrella. Four poses share one acceleration structure. Each frame updates the moving triangles in memory, with a quarter-cycle offset between the walkers. The people inside the shops remain static.
- **Frames 110–185**. The spray behind the sedan follows the recent rear axle path, including its speed as it entered the water. The taxi has a short spray plume beside each visible wheel. Both are approximate volumes integrated up to the nearest surface.

Use the [same lens and exposure settings as City24](#city24--wet-pavement-and-car-reflections) on the current source checkout. Build a fresh [native library](native.md) if using CPU. The 0.21.0 release renders City23. For the previous geometry, use [the City24 revision](https://github.com/skjshr/PupilForge/tree/2be1acba9508d7296c59370993b21ac8944f7ec8).

## City24 · wet pavement and car reflections

![Three crops from the clear-glass movie at frames 63, 86 and 192. The bank logo appears in a water-filled rut as the sedan overtakes.](city24.jpg)

City24 used 531,478 triangles. Look at the road in frame 63. Parts of the bank and clock signs appear in the pooled water while narrow drainage channels and exposed stone break up the reflection. At frames 86–98, the sedan's clearcoat reflects illuminated walls and guardrails. Two customers shelter at the bakery. Other figures sit at a café table. The pedestrians are posed models. Their changing sightlines come from the moving camera.

These settings reproduce the portrait shots on HIP. From a POSIX shell, choose an output folder on a drive with enough space. The example assumes a local directory called `out`.

```sh
city24='{"lens":1.043,"ev":0.025,"density":1.32,"road":0.88,"pavement":0.92,"glazing":1.09,"cabin":0.75,"clearcoat":1.19}'
python run.py --backend hip --city boulevard preview --frames 63 98 192 --quality full --values "$city24" --out inspection.jpg
python run.py --backend hip --city boulevard export --height 1920 --frames 192 --samples 32 --values "$city24" --output-dir out
python run.py --backend hip --city boulevard-wet export --height 1920 --frames 192 --samples 32 --values "$city24" --output-dir out
```

Each movie runs for eight seconds at 24 fps without audio. For interactive material changes, keep a Python engine or [MCP session](agents.md#inspect-the-road) open. Each CLI invocation starts a fresh process.

## Commercial district · City23

On a left bend of radius 248 m the driver checks the right mirror. A sedan approaches on the right, indicates left and cuts in. The traffic ahead brakes. The sedan starts braking at 4.80 s and the driver responds at 6.05 s. At frame 192 the modeled hood is about half a metre from the sedan. When the belt takes the load, the view dips and rebounds. The driver checks the adjacent taxi and turns back toward the stop lamps. The shot ends before contact.

Use the checkout commands below on the supported HIP device. These are the settings for the [0.21 release](https://github.com/skjshr/PupilForge/releases/tag/v0.21.0) in a POSIX shell. For CPU previews and exports of `boulevard`, [build the library](native.md) and replace `--backend hip` with `--backend native`. Only HIP renders droplets. Use Pillow and a Japanese system font for the Japanese sign designs. The English layouts need only OpenCV and NumPy.

```sh
settings='{"lens":1.098,"density":1.205,"ev":0.395,"road":0.88,"pavement":0.92,"glazing":1.09,"cabin":0.75,"clearcoat":1.19}'
python run.py --backend hip --city boulevard preview --quality motion --values "$settings" --out motion.png
python run.py --backend hip --city boulevard preview --frames 98 --quality full --clay --values "$settings" --out clay98.png
python run.py --backend hip --city boulevard preview --frames 98 --quality full --values "$settings" --out clear98.png
python run.py --backend hip --city boulevard export --height 1920 --samples 32 --frames 192 --values "$settings" --output-dir out
python run.py --backend hip --city boulevard-wet export --height 1920 --samples 32 --frames 192 --values "$settings" --output-dir out
```

- **Frame 24** looks into the convex mirror. `mirrors.py` builds the optical surface and the housing. The lit renderer redirects a ray through the camera, mirror and street at one shutter time. Reflected cars use the same geometry, lights and wet road shader as the forward view. The clay pass stops at the reflector. The lit pass projects an amber warning symbol onto the mirror surface. Its brightness depends on the approaching sedan’s position in the adjacent lane. This is a visual effect for the shot. `arc_approach.py` builds the car park and station. Side window beads occupy a separate plane beyond the A-pillar and stay outside the wiper sweep.
- **Frame 64** shows the curved glass tower and the commercial displays. `arc_left.py`, `arc_right.py` and `arc_deck.py` build these blocks and the roadway. `marquees.py` draws four fictional displays in memory. The LED materials are attached to meshes. Reflections sample the scene in 3D. At shallow angles, the wet pavement also collects light from a wider cone between patches of exposed aggregate. The wake of the merging car reduces that return until water flows back.
- **Frame 98** shows the indicator, its reflection on the road and the passing car. `boulevard.py` integrates forward motion from the lateral trajectory and vehicle speed. The two axles drive wheel rotation and contact shading. A separate soft shadow covers the raised floorpan.
- **Frame 138** shows the seats and passengers of a neighbourhood bus crossing above the street. `shuttle.py` builds a single rigid model. `arc_deck.crossing` follows the height and tangent of the same ramp that carries its wheels. The wheels behind the parapet and the passengers are fixed to the bus.
- **Frames 151–192** show the light change under the flyover, followed by the reflection of brake lamps in the hood. The weathering follows the welded stiffeners on the steel girders. Some shop and office interiors use modeled furniture and people. Distant rooms use a parallax shader. Paint, spray, wet asphalt, local light spill and glass are approximations. The moving objects follow scripted trajectories.

### Export quality

The release uses 32 samples per pixel on the 3D scene. Pass `--samples` to the export command for a city on HIP or native. The allowed range is 1 to 128. When omitted, heights of 640, 1280 and 1920 use 5, 10 and 16 samples respectively. Looking through rain adds a separate windshield pass with its own sampling. Previews and the light search retain their own budgets. A new native build is required for the changed BVH layout.

### What changed since City21

Compare frames 1 and 63 for the dark streaks approaching the hood, 98 for the turn signal and 174 for the stop lamps. Water coverage now attenuates the local reflected light once per lobe. Surface slopes break up the reflected image between stones. These adjustments started in City22 on the development branch. The clock and bank artwork is generated in Python. The new materials evaluate the signs at the viewing angle, with light scattering in the air before the camera response.

During braking the hand changes pose on the wheel. The fingers tighten before the main deceleration and ease as the driver checks the next lane. The change uses corresponding 3D vertices of two authored poses. A shared BVH encloses the paths of the vertices between poses. The engine updates the affected face range once per changed pose, with no frame cache on disk. The wrist and finger movement is scripted. The pressure stays fixed within one exposure while the wheel continues to turn.

### Inspect one instant from multiple directions

From the current source checkout, [inspect_boulevard.py](../inspect_boulevard.py) holds the traffic clock at frame 98 (4.04 seconds). Follow the rear indicator along the ground, pass the left doors and look back at the headlights. The wheel, light and shutter samples still cover the original exposure. The camera follows a separate spline between images. This is a diagnostic view of the scene. The two vertical videos use the driver's head motion throughout.

```sh
python inspect_boulevard.py --at .37 --out low.png
python inspect_boulevard.py --at .37 --clay --out low-geometry.png
python inspect_boulevard.py --at 1 --out looking-back.png
python inspect_boulevard.py --height 1080 --samples 32 --out inspection.mp4
```

The first three commands render one still each. The last streams 192 frames to FFmpeg at 24 fps. Use `--backend native` for CPU rendering after [building the library](native.md) from this checkout. The 0.21.0 wheel and its native library predate this feature. To change a viewpoint directly, move the camera in metres relative to the car. X points right, Y points forward and the road is at Z=0.

```python
from pupilforge.metropolis import CityView, Motorway

world = Motorway(boulevard=True)  # add native=True for CPU
try:
    world.wet = False
    camera = CityView((4.22, 2.70, .39), (3.11, 6.30, .88), focal=.72, exterior=True)
    rgb, depth, params = world.render(98, 720, width=1280, spp=8, view=camera)
finally:
    world.kernel.close()
```

The two points are the eye and target. The focal length is relative to image height. The raw RGB values are linear. See the script for exposure and display conversion. The cabin uses a detailed dashboard insert. Once the camera clears the hood, `exterior=True` swaps that insert for a touring wagon with a complete body and rolling wheels, and disables the driver's windshield reflection. The passing sedan, surrounding traffic, street and sky stay in place. Some distant façades and the road beyond the shot have limited coverage. This interface supports the clear boulevard only.

### Check the origin of the image

[Three sightlines in City21 at frame 98](https://github.com/skjshr/PupilForge/releases/download/v0.20.0/parallax.jpg) show the same instant with the same orientation. From left to right the camera is 66 cm left of the driver, at the driver's eye, then 24 cm to the right. The near pillar crosses the sedan much faster than the office windows move. Each lower panel shows the same view with neutral shading and a tighter vertical crop.

The wheel includes `ljubljana.mp4` for a separate windshield example. To check the city path independently, run this in the Python environment from the [native build](native.md). Both the plate loader and the procedural test track will raise if called. The rendered arrays stay in RAM.

```python
from unittest.mock import patch
from pupilforge.engine import Engine

with patch("pupilforge.scene.plate", side_effect=AssertionError("plate")), \
     patch("pupilforge.scene.environment", side_effect=AssertionError("test track")), \
     Engine("native", city="boulevard") as engine:
    assert engine.source is None
    frames = [24, 98, 192]
    controls = dict(ev=.395, density=1.205, road=.88, lens=1.098,
                    pavement=.92, glazing=1.33, cabin=.75, clearcoat=1.19)
    engine.preview(frames, controls, hold=True, clay=True)
    info, pair = engine.preview(frames, controls, compare=True)
    assert info["baseline_clay"] and not info["clay"]
    print(info["scene"], pair.shape)
```

The first row shows the mesh and road in neutral lighting. The second shows the mirror reflection, street lights and paint on that same geometry. The [HIP integration test](../tests/test_city.py) checks the same two loaders in all four city modes when `PUPILFORGE_TEST_HIP=1`.

### Motion through the windscreen

In City23, each row records 7.5 ms of light when facing forward. This rises to 12.3 ms during the glance across the darker side window. The bottom row starts about 3.9 ms after the top. The renderer samples the turning head and moving eye within that interval, including the turn of the car along the bend. Check the near A-pillar against the car park at frames 14 and 39. The right hand comes into view as the head turns, and again under braking. The glass scatters light from distant objects along the paths of the two blades even when droplets are disabled. These are residual wipe marks.

At frame 98 the rear wheel, rim and tread rotate about the axle. The tyre stays on the ground as the body pitches. Look for spray in the headlights behind the wheel. The thickness of the spray depends on wheel speed and the road surface. At frame 185 the undertray is visible in the gap below the bumper. Near the end the bumper and our own hood hide most of the tyres. A softer reflection of the instrument hood crosses the vehicle shadow through the windscreen.

### Follow a reflection

Look to the left between frames 50 and 63. The watch advertisement on the opposite building reflects across separate panes of glass. Each has a slight bow, tilt and tint. The narrow panes meet at angled metal caps. The upper floor and reception area have their own interior lighting. At frame 98 the same sign rolls across the roof of the passing car. Follow the fuel flap and the highlight along the boot lid as the car turns.

The raised road studs have a sloped shell and two inset reflectors. Their return depends on the angle between the viewer and the light source. The light reflected in standing water changes as the tyre wakes and the texture of the asphalt interrupt the film. See [material controls](agents.md#adjust-boulevard-materials) for working examples.

### Inspect the road

Under the signs at frame 63, light reaches the eye from a large area of the pavement at a shallow angle. Patches of water return a sharp image of the signs. The ridges of aggregate between them collect a softer contribution from the surrounding lights. Old tyre marks fill in across the pools. Look at frames 98 and 176 to see the two fresh tracks cut across that pattern.

```sh
python run.py --backend hip --city boulevard preview --road-pass mirror --frames 63 98 176 --crop 0 925 1080 562 --values "$settings" --out reflected.png
```

Use the [five preview passes](agents.md#inspect-the-road) on either city with clear glass. The driver, buildings, sky and traffic stay lit for context. The wake of the merging car is specific to the boulevard.

### Lamp covers and reflected light

Inspect frames 98, 164 and 176 with clear glass. A reflected ray can now continue through the sedan's clear lamp shell or rear glazing to the emitters behind it. The hood picks up the same light guides. On the road an extra term approximates unresolved emitters by integrating across a thin strip in the local viewing direction. The weights of this term and the traced reflection are tuned for the shot.

The layer of water is interrupted where stone protrudes. Deeper patches retain a sharper image of the lamps. Shallow cross waves, the angle of the pavement and the distribution of exposed stone control how that image breaks up. Look for the red image under the number plate as the driver closes the gap. The prism markers on the barrier respond to the angle between the driver and the two dipped beams.

### Where the water moves

[City20](https://github.com/skjshr/PupilForge/releases/tag/v0.19.0) and City23 share the same traffic clock. At frames 83–98, compare the rubber window channel with the rolled metal strip around the side glass. Two people sit at a hotel window above the entrance, with the music shop beside it. On the road, fine aggregate breaks through water near the edge of a resurfaced patch. The coherent return is strongest on deeper patches.

### Steering and braking

The head follows the sedan’s bearing on the curve with a 115 ms delay. Under braking, the driver pitches forward against the belt and settles back before the final dip. The steering wheel, right hand and sleeve move as one instance about the tilted column. The instrument cluster stays fixed. Shutter time affects both the hand and its reflection.

The initial angle uses a 2.71 m wheelbase, a 14.5 to 1 steering ratio and the road radius. Small corrections are scripted in `metropolis.steering_angle`. The route remains prescribed. Steering does not change the path of the car, and fingers keep their grip throughout the turn. To compare the approach and the correction, inspect frames 163, 177, 185 and 192 with `lens` set to 1.098.

Surface slopes, crossfall and wheel paths vary along the road. Shallow depressions interrupt the dark tracks and return sharper reflections. From frames 96 to 129, follow the two strips behind the rear wheels as they cross the lane marker. Every two metres, `boulevard.rear_track` records the path and elapsed time of the rear axle along the curved road. Each ray hitting the road interpolates between these stations. Tyres push water aside, form rougher edges and leave a track that fades over the next 24 m. A separate volume integrates spray up to the first visible surface and picks up light from the brake lamps. Both effects follow the merging car. Two scales of expanding ripples disturb the reflection on standing water even with clear glass. They use the time of each shutter sample and a deterministic drop pattern. Other traffic uses a simpler wake. This is a local approximation of water displacement without a fluid cache.

At frame 185 the headlights catch the boot lid. The rear fairing wraps around four exhaust pipes and the lower corners turn into the recessed diffuser. At frame 192 look for the seat backs, side of the driver's head, recessed lamps and exhaust trim. A broad paint layer underneath the clear coat scatters reflections. The two low beams have a softer response on paint at close range.

### Camera and reflections

Road reflections combine a ray traced through the local water normal with a broad lobe from the sign emitters. The amount of reflected light depends on wheel tracks and drainage. The haze colour uses a reduced view of nearby bright surfaces, so objects just outside the frame have a limited effect on it.

To inspect a wider field of view, the following low-level example traces a landscape frame on HIP. The portrait crop is not stretched. It omits the windshield water pass. This returns an RGB byte array in memory.

```python
from pupilforge import sensor
from pupilforge.engine import controls, look_args
from pupilforge.metropolis import Motorway

scene = Motorway(boulevard=True)
try:
    scene.wet = False
    values = controls(dict(ev=0.395, density=1.205, lens=1.098, road=0.88,
                           pavement=.92, glazing=1.33, cabin=.75, clearcoat=1.19))
    raw = scene.render(63, 972, width=1460, spp=24, road=values["road"],
                       lens=values["lens"], **look_args(values))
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

For repeated work, put `--city wet` or `--city clear` before `serve` in the [agent configuration](agents.md). The host chooses the scene. The worker keeps geometry on the GPU across requests. For long jobs use the CLI or [extend the export timeout](agents.md) when starting the MCP server. City requests default to 300 seconds. Start with 640 for quick review. Use 1280 or 1920 for judging highlights and motion. Each number denotes frame height in pixels. No rendered frame cache goes to disk.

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

To reproduce both City07 examples, pass `--values '{"ev":-0.035,"density":1.18,"road":0.76,"lens":1.063}'` to the export command (POSIX quoting). Use mode `clear` or `wet`. The other controls stay at 1. The comparison uses frame 84. For the matching geometry pass in the checkout run `python show_geometry.py --frame 84 --lens 1.063 --out frame84.png` with HIP or append `--backend native` for the CPU build. Both backends use the resident scene and its shader. The wheel provides the same view through `preview --clay` at the selected preview quality. The lane directions match the overhead signs, and the rear demister and centre stop lamp sit inside the sedan's glass. Check frame 137 for the highlight roll-off on the trunk and frame 144 for the reflection of the brake lights on the hood. The clay pass keeps the same camera and samples a fixed shutter instant. It omits lens defocus, colored light, markings and lettering.

The optimizer checks a proposed change at 1080 × 1920 after testing two sequences of three consecutive frames.

| Scene | Initial search | Sequence checks | Full resolution |
| --- | --- | --- | --- |
| Expressway | 12, 50, 108 | 65–67, 136–138 | 137 |
| Commercial district | 24, 98, 156 | 113–115, 184–186 | 185 |

The faster candidate ranking approximates the sensor response. Final selection is based on the actual renderer. Clear mode only searches exposure and bloom density. The optimizer holds focal length and road roughness fixed in both modes. Set it manually to compare surface finishes.

The road layout and signs are fictional. There is no route reconstruction, tire or fluid dynamics solver, driver body simulation, or general-purpose scene editor. Other GPU architectures are untested. A native CPU build supports clear and wet views. Choosing it on an unsupported device returns an error instead of substituting footage.
