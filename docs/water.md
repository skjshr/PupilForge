# Free water surface

```json
{
  "frames": 72, "aspect": [16, 9], "bounces": 4, "exposure": -0.25,
  "camera": {"eye": [0, -1.48, 0.34], "target": [0, 0.12, 0.02], "fov": 29},
  "environment": {"horizon": [0.05, 0.08, 0.115], "zenith": [0.09, 0.17, 0.26]},
  "materials": {
    "water": {"color": [0.73, 0.90, 0.94], "roughness": 0.055, "ior": 1.333, "transmission": 1},
    "pool": {"pattern": "stone", "scale": 1.3, "bump": 0.22, "color": [0.018, 0.044, 0.045]},
    "amber": {"emit": [13, 4.7, 1.23]},
    "white": {"emit": [6, 9, 14]}
  },
  "objects": {
    "pond": {
      "shape": "water", "material": "water", "size": [4, 3], "resolution": [128, 96],
      "depth": 0.42, "damping": 0.74, "wind": [0.82, 0.25], "seed": 7,
      "ripples": [
        {"frame": 5, "position": [-0.22, 0.02], "radius": 0.063, "velocity": -0.86},
        {"frame": 17, "position": [0.28, 0.19], "radius": 0.049, "velocity": -0.61}
      ]
    },
    "basin": {"shape": "box", "size": [4.4, 3.4, 0.1], "material": "pool", "position": [0, 0, -0.47]},
    "wall": {"shape": "box", "size": [5, 0.12, 2.8], "material": "pool", "position": [0, 1.56, 0.86]},
    "lamp": {"shape": "box", "size": [0.16, 0.04, 1.05], "material": "amber", "position": [-0.44, 1.46, 0.65]},
    "sky": {"shape": "box", "size": [0.36, 0.04, 1.55], "material": "white", "position": [0.59, 1.46, 0.95]}
  },
  "lights": {
    "warm": {"position": [-0.45, 1.28, 0.49], "radius": 0.11, "power": 0.27, "color": [1, 0.43, 0.19]},
    "cool": {"position": [0.59, 1.31, 0.84], "radius": 0.15, "power": 0.63, "color": [0.49, 0.7, 1]}
  }
}
```

Save the JSON as a local scene. Compare frames 4, 11, 24 and 47 using
the same camera. The first impulse begins at frame 5, with the first
nonzero displacement on frame 6. The two wave packets spread, interfere
and return from the basin walls. The lights give the reflected image
a stable reference. Use the normal pass to inspect the wave fronts
independently of lighting noise.

## Inspect the surface

With the example saved as `basin.json`, use a [configured renderer](studio.md)
and choose new output names. Replace `native` with `hip` on a supported GPU.

```sh
python -B -m pupilforge --backend native --scene basin.json preview --frames 4 11 24 47 --layer normal --out slopes.jpg
python -B -m pupilforge --backend native --scene basin.json preview --frames 11 24 --quality full --out reflections.jpg
```

The patch is centred on the object's local XY plane with +Z up and spans
`[-width/2, width/2]` by `[-height/2, height/2]`. Animate its parent or
transform as for any other mesh. Wave inputs use local metres before the
instance transform, so start with a unit scale for physically timed motion.
The surface is an open sheet. Supply your own basin, bottom and lights.
Choose a transmissive material with a water-like index of refraction for
submerged objects, or inspect the mesh as an opaque material.

| Water shape field | Meaning | Default and limits |
| --- | --- | --- |
| `size` | Width and length in metres | Required pair, each 0.001–10,000 |
| `resolution` | Cells in X and Y | `[96,96]`, each an integer from 4 to 256 |
| `depth` | Constant depth for wave dispersion, in metres | 1, range 0.001–10,000 |
| `wind` | Direction of travel and nominal speed, local [x,y] in m/s | `[0,0]`, each component −40 to 40 |
| `seed` | Wind direction and phase variation | 0, unsigned 32-bit integer |
| `damping` | Decay rate for each ripple in inverse seconds | 0.65, range 0–32 |
| `ripples` | Independent velocity impulses | Empty list, up to 64 entries |

Each ripple needs a one-based integer `frame` within the shot and a local
`position` pair within the patch. `radius` is the Gaussian standard deviation
in metres. The default is 0.08 or the shorter side if smaller. Valid radii
are at least 0.000001 and at most the shorter side. `velocity` is signed
vertical speed in m/s, from −10 to 10, with −0.45 as the default. A negative
value pushes the surface down. The velocity is a nominal input before
band limiting, removal of uniform vertical motion and reflection at walls.
Start with a source spanning at least two cells per standard deviation.
Very small sources are broadened to at least 1.1 times the larger cell spacing.

## Timing and limits

The shot clock runs at 24 fps. Each source excites cosine modes with zero
normal slope at the walls. For wave number `k`, angular frequency satisfies
`ω² = (9.80665 k + 0.0000728 k³) tanh(k depth)`. Each mode evolves from the
impact time with `sin(ω t) / ω` and an amplitude envelope `exp(−damping t)`.
The uniform mode is removed to conserve the mean ripple level. Frequencies
between 9 and 11 Hz fade out to reduce temporal aliasing. Spectral derivatives
give the shading normals. Wind adds twelve seeded, low-steepness travelling
waves. This artistic wind model crosses the boundaries, independently of
the reflected ripple field.

The linear model is suitable for ripples and small waves. It does not
generate breaking crests, foam, spray, underwater volumes, floating-body
forces or collision-driven impulses. Supply impact positions and times in
the shot. Keep displacement small compared with depth and slopes gentle.
Sampling evaluates deformation at the frame centre. Reflected highlights
may need more samples than a diffuse surface.

## Python

```python
from pupilforge.water import compile_surface
from pupilforge.shapes import pack

surface = compile_surface({
    "shape": "water", "size": [4, 3], "resolution": [96, 72],
    "ripples": [{"frame": 5, "position": [0.25, 0], "velocity": -0.35}]
}, frames=72)
mesh = surface.sample(23)
nodes, triangles = pack(mesh)
```

Only shape fields belong in `compile_surface`. Each requested frame returns
fresh vertices and unit normals with shared read-only triangle indices and UVs.
Frame requests are independent of seek order. For `nx` by `ny` cells, the mesh
has `2 nx ny` triangles. Resident wave data scales with grid area and two
one-dimensional coefficient vectors per ripple, independently of shot duration.
`surface.nbytes` estimates those arrays, excluding temporary FFT buffers, mesh
packing and renderer allocations. No frame sequence is written.
