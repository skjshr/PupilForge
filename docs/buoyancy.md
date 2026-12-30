# A floating sphere

```json
{
  "frames": 96, "aspect": [16,9], "bounces": 4,
  "camera": {"eye": [0,-2.1,0.64], "target": [0,0,0.19], "fov": 32},
  "environment": {"horizon": [0.14,0.21,0.31], "zenith": [0.14,0.27,0.46]},
  "materials": {
    "float": {"color": [0.92,0.19,0.022], "roughness": 0.19, "pattern": "ceramic"},
    "water": {"color": [0.71,0.92,0.96], "roughness": 0.052, "ior": 1.333, "transmission": 1},
    "pool": {"color": [0.044,0.098,0.11], "pattern": "stone", "scale": 2, "bump": 0.18},
    "strip": {"emit": [5.4,8.3,12.1]}
  },
  "objects": {
    "ball": {"shape": "sphere", "radius": 0.12, "material": "float", "position": [-0.22,0,0.57]},
    "pond": {"shape": "water", "size": [4,3], "resolution": [112,84],
             "material": "water", "depth": 0.9, "wind": [0.74,0.12], "damping": 0.91},
    "base": {"shape": "box", "size": [4.2,3.2,0.1], "position": [0,0,-0.95], "material": "pool"},
    "back": {"shape": "box", "size": [4.2,0.1,2.4], "position": [0,1.55,0.27], "material": "pool"},
    "reflector": {"shape": "box", "size": [0.23,0.05,1.3], "position": [-0.51,1.46,0.72], "material": "strip"}
  },
  "lights": {
    "key": {"position": [1.05,-0.6,1.65], "power": 4.5, "color": [1,0.75,0.48], "radius": 0.46},
    "rim": {"position": [-0.57,1.25,0.94], "power": 1.35, "color": [0.58,0.75,1], "radius": 0.26}
  }
}
```

Save the first block as `pool.json`. Use this simulation request.

```json
{"subject":"ball","water":"pond","mass":2.85,"velocity":[0.42,0,0]}
```

## Inspect the motion

With a [configured renderer](studio.md), choose new output names. In a POSIX
shell, run the following command. The first row is the original scene. The
second uses both the new ball trajectory and the waves it produces.

```sh
python -B -m pupilforge --backend native --scene pool.json simulate \
  --buoyancy '{"subject":"ball","water":"pond","mass":2.85,"velocity":[0.42,0,0]}' \
  --substeps 8 --frames 8 12 27 --out check.jpg --report proposal.json
```

In this example the ball touches the water on frame 9. It disappears below
the surface, comes up again around frame 24 and bobs with decreasing amplitude.
Try a mass of 10 kg with the same launch to see it settle on the bed instead.
The water depth in the example places the simulated bed at the top face of
the visible base. Place the bottom geometry yourself for other scenes.

For a file-free Python proposal, pass a loaded scene dictionary.

```python
from pupilforge import buoyancy, stage

patch, stats = buoyancy.bake(
    document, subject="ball", water="pond", mass=2.85,
    velocity=(0.42, 0, 0), density=1000., drag=0.47, substeps=8,
)
candidate = stage.merged(document, patch)
print(stats["first_contact"], stats["final_submerged_fraction"])
```

The simulation starts at frame 1 and samples at 24 fps. It leaves the input
unchanged and proposes one position per frame. If the sphere has an existing
track, its initial position and authored orientations are used. Its position
animation is replaced. The water patch retains existing ripple sources.

| Input | Meaning |
| --- | --- |
| `subject` | Name of a root sphere with scalar `radius`, fixed uniform scale and world radius of at least 0.1 mm |
| `water` | Name of a stationary, unrotated root [water surface](water.md) with unit scale and no keyframes |
| `mass` | Sphere mass in kg, from 1e−8 to 1e9 |
| `velocity` | Initial world XYZ velocity in m/s, defaults to zero, each component within ±1000 |
| `density` | Fluid density in kg/m³, defaults to 1000, range 0.1–20,000 |
| `drag` | Dimensionless quadratic drag coefficient, defaults to 0.47, range 0–10 |
| `substeps` | Sphere integration steps per frame, default 8, range 1–32. Pass separately from the CLI request JSON |

`stats.first_contact` is the first one-based frame with contact or null.
`events` lists newly emitted sources. `max_submerged_fraction` and
`final_submerged_fraction` describe displaced volume relative to the full
sphere. `final_velocity` is in world m/s. `ms` measures baking alone.

## Model and limits

The solver measures the spherical cap below the local water level. Gravity
and the displaced fluid weight determine vertical acceleration. Half the
displaced mass contributes to inertia. Quadratic drag uses a wetted disk
approximation and the relative velocity of the sphere and water. A separate
vertical damping term near the waterline approximates wave radiation.

Entry and sufficiently fast crossings of the sphere's centre through the
surface can emit signed Gaussian pulses. Their strength depends on relative
speed and the effective fluid mass in the footprint. Amplitudes are capped
to limit steep waves. Authored sources take priority within the 64-source
budget. Water height and vertical speed feed back into the next integration
interval, including returning waves, wind and newly emitted pulses. A
spectral recurrence evaluates the same modes as the rendered sheet at the
sphere's horizontal location without saving intermediate meshes.

This is a small-wave approximation for one translating sphere. The solver
samples height at the centre once per frame, interpolates in time over the
substeps and attenuates vertical fluid velocity toward the bed. Choose a
resolution that spans the radius with several cells and keep lateral travel
per frame small compared with ripple widths. Increase substeps for fast
entries. The model does not conserve full fluid momentum or generate
breaking waves, wakes, spray, torque or air cavities.

The flat bed at the specified depth stops downward motion without rebound.
There are no side-wall or other scene collisions. Outside the patch the
sphere falls freely. For prescribing motion independently of water forces,
use the rigid-body simulation with its separate `--water` switch.
