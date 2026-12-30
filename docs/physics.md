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

## Fast impacts

Continuous collision detection (CCD) runs automatically in `bake` and
[`simulate --bodies`](simulation.md). Give a projectile a sphere proxy and
include its target in `bodies`. The solver corrects initial overlaps before
motion, preserving the authored release key. Start with separated proxies
to avoid a visible correction. The solver finds the first impact within a
substep, applies the impulse there and advances through the remaining time.

| Contact | Detection |
| --- | --- |
| Sphere against sphere or oriented box | Swept, including translation and box rotation |
| Sphere against the floor plane | Swept under constant acceleration |
| Mesh with vertex-based floor contact | Discrete for the floor, swept sphere for pairs |
| Box against box or floor | Discrete |

For example, a ball travelling at 96 m/s covers 4 m in one frame. This
checks a bounce off a 6 mm plate even with one substep per frame.

```python
from pupilforge.physics import bake

scene = {
    "frames": 3,
    "materials": {"steel": {"metal": 0.8}},
    "objects": {
        "ball": {"shape": "sphere", "material": "steel", "radius": 0.1,
                 "position": [0, 0, 1]},
        "plate": {"shape": "box", "material": "steel", "size": [0.006, 2, 2],
                  "position": [1, 0, 1]},
    },
}
patch, stats = bake(scene, gravity=[0, 0, 0], floor=None, substeps=1, bodies={
    "ball": {"velocity": [96, 0, 0], "restitution": 1},
    "plate": {"mass": 0, "restitution": 1},
})
print(round(stats["events"][0]["time_s"], 8))  # 0.00934375
print(round(patch["objects"]["ball"]["keys"][1]["position"][0], 3))  # -2.206 m
```

The output still has one key per frame. Both sampled poses lie to the left
of the plate. Review the event time when both the impact and rebound fit
between frames.

## Review and limits

Inspect the first impact and the resting pose. `events` lists the first 24
contact onsets. Each includes the output frame, `time_s` in seconds since
frame 1 (even with a later release), object names `a` and `b` (null for the
plane) and closing `speed` in m/s. Discrete events use the detection time.
`contacts` counts all detected onsets. `max_overlap_m` measures the deepest
detected penetration before correction.

- `coarse_steps` counts substeps where predicted travel exceeds a body's
  smallest proxy half extent. This can be high even for a successful sweep.
- `ccd_hits` counts swept impacts. `ccd_queries` counts detailed pair checks,
  excluding the plane. The solver allows 20 advances per pair check, 128
  checks per substep and 65,536 per bake. Unresolved pairs can tunnel.
- `ccd_limited_steps` counts substeps that ran into a limit. After eight
  impact or support splits in one substep, all bodies pause for any time
  left in that substep. `ccd_held_s` totals the skipped seconds.

If time was skipped, increase `substeps` and compare event times and poses.
If the total query budget was exhausted, reduce the number of interacting
bodies or shorten the bake. Zero warnings cannot guarantee every impact.

The solver uses constant gravity, world-axis spin and sequential impulses at
one representative point per contact. It handles sphere pairs, sphere against
box and oriented box pairs, with up to three correction passes per substep.
Slow impacts suppress bounce to help resting contacts. A slowly settling box
can align a nearly horizontal face with the floor. Expect approximations
for stacks, edge impacts, thin debris and high spin.
The model omits gyroscopic precession, rolling resistance,
deformation and fluid forces. Mesh pairs use their proxies even when a corner
extends beyond one. Keep generous separation between unconnected pieces.
