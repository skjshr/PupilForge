# Bake rigid motion into a shot

Use `pupilforge.physics.bake` to turn initial velocities and contacts into ordinary
Studio keys. It runs in memory with NumPy. You can compare different releases
against the same source and keep only the preferred patch.

```python
from pupilforge.physics import bake
from pupilforge.stage import merged

scene = {
    "frames": 48,
    "materials": {"stone": {}, "steel": {"metal": 0.8}},
    "objects": {
        "ball": {"shape": "sphere", "radius": 0.12, "material": "steel",
                 "position": [-0.5, 0, 1.4]},
        "ramp": {"shape": "box", "size": [2, 1, 0.1], "material": "stone",
                 "position": [0, 0, 0.3], "rotation": [0, 12, 0]},
    },
}
patch, stats = bake(scene, start_frame=8, substeps=12, bodies={
    "ball": {"mass": 0.45, "velocity": [0.25, 0, 0], "restitution": 0.3},
    "ramp": {"mass": 0},
})
shot = merged(scene, patch)
print(stats["events"])
```

The patch replaces keys only on dynamic objects. Their centre poses through
`start_frame` come from existing Studio tracks. Set the release velocity explicitly.
Later keys on dynamic bodies are replaced. Reuse the original input to try a new
release. At the release frame, shutter velocity includes the next simulated pose.

## Inputs

The scene uses metres, Z up and 24 frames per second. `start_frame` defaults
to 1 and must precede the last frame. The default gravity is
`[0, 0, -9.81]` m/s². Set `floor` to a Z coordinate for an infinite plane
(default 0), or `None` in Python and `null` in JSON to remove it. The plane is
invisible. Add visible geometry separately. Use `substeps` from 1 to 32
(default 8) to refine contacts.

Select 1 to 64 root objects in `bodies`. Only selected objects collide. Their
scale must remain constant from release. Children can follow a parent body's
transform through normal Studio parenting.

| Body option | Default | Meaning |
| --- | --- | --- |
| `mass` | 1 | kg, zero for a fixed obstacle. At least one body must move freely. |
| `velocity` | [0, 0, 0] | XYZ in world m/s |
| `angular_velocity` | [0, 0, 0] | XYZ in world degrees/s |
| `restitution` | 0.35 | Normal bounce from 0 to 1. Pairs use the lower value. |
| `friction` | 0.5 | Coulomb coefficient from 0 to 2. Pairs use the geometric mean. |
| `radius` | inferred | Local sphere radius before scale |
| `size` | inferred | Full local XYZ box dimensions before scale |

Choose at most one proxy override. By default a box uses its sharp oriented
bounds, a rock its nominal radius and an ellipsoid its largest radius. Other
shapes need an explicit proxy. Centre that proxy at the object origin. A mesh
with a sphere proxy and up to 4096 vertices also uses its lowest transformed
vertex for plane contacts. This lets a shard land on its tip while pair tests
still use spheres.

## Review and limits

Inspect the first impact and the resting pose. `events` lists the first 24
contact onsets, including the output frame, object names `a` and `b` (null for
the plane) and closing `speed` in m/s. `contacts` counts all onsets including
initial overlaps. `max_overlap_m` measures the deepest penetration before
correction. `coarse_steps` counts substeps where a body travels faster than
its smallest proxy half extent per step. Increase substeps when this is high
or contact times change across runs. A zero count cannot rule out tunnelling.

The solver uses constant gravity, world-axis spin and sequential impulses at
one representative point per contact. It handles sphere pairs, sphere against
box and oriented box pairs, with up to three correction passes per substep.
Slow impacts suppress bounce to help resting contacts. Expect approximations
for stacks, edge impacts, thin debris and high spin. Collisions are sampled at
discrete times. The model omits gyroscopic precession, rolling resistance,
deformation and fluid forces. Mesh pairs use their proxies even when a corner
extends beyond one. Keep generous separation between unconnected pieces.
