# Fracture a solid box

Use `pupilforge.fracture.bake` to split a panel, block or slab at a chosen frame.
The result is a JSON merge patch plus diagnostics. Baking leaves the input intact
and requires no rendering, frame images or simulation files.

```python
from pupilforge import fracture, stage

scene = {
    "frames": 36,
    "materials": {"chalk": {"color": [.54, .49, .39]}},
    "objects": {
        "pane": {"shape": "box", "size": [1.4, .12, 1.25],
                 "position": [0, 0, 1.2], "material": "chalk"}
    }
}
patch, stats = fracture.bake(
    scene, subject="pane", frame=12, pieces=12, seed=7,
    point=[.23, -.06, .15], impulse=[0, 3, 1], spread=1.5, substeps=16,
)
broken = stage.merged(scene, patch)
print(stats["physics"]["coarse_steps"])
```

The patch removes `pane` and creates `pane_part_00` through `pane_part_11`.
Each piece exists from the first frame, has thickness and shares the source material.
At the centre of frame 12 the pieces still fit together. Compare frames 11, 12,
13 and 20 for release timing, then check the landing. To try a different impact,
bake again from `scene`, keeping the seed fixed for comparable cuts.

## Inputs

| Argument | Meaning |
| --- | --- |
| `subject` | Name of a static, unbevelled box with no parent, children or animation keys. Position, rotation and uniform scale are supported. |
| `frame` | Last assembled pose, from 1 through `frames - 1` at 24 fps. |
| `point` | Impact point in unscaled box coordinates in metres, measured from its centre. Each component must lie within half the corresponding full size. Defaults to the centre. |
| `impulse` | World-space impulse in N·s, default `[0, 4, 0]`. The centre of mass launches at impulse divided by mass. An off-centre hit also induces rotation. |
| `mass` | Total mass in kg, default 1. Each piece receives a share proportional to its volume. |
| `spread` | Additional outward speed scale in m/s, default 1. Zero removes dispersion and random tumbling. |
| `pieces`, `seed` | From 2 to 64 pieces and an unsigned 32-bit seed. Defaults are 12 and 0. |
| `gravity`, `floor` | World acceleration in m/s² and floor Z in metres. Defaults are `[0, 0, -9.81]` and 0. Use `floor=None` to disable the collision plane. |
| `substeps`, `restitution`, `friction` | [Rigid-body solver](physics.md) controls. Defaults are 8 steps per frame, 0.35 rebound and 0.5 friction. |

## Scope and diagnostics

Recursive plane cuts create closed convex pieces with more subdivision near
the impact. This models a scheduled brittle break. It does not predict failure
from stress, propagate cracks or simulate material strength. Dispersion adds
energy while preserving net linear impulse. Spin and inertia are approximate.
Textured materials can show seams because pieces have separate local origins.
Transparent materials can reveal interior faces before the break.

Only the fragments and the optional floor participate in this bake. The floor
uses each rotated mesh's lowest vertices. Fragment pairs use inscribed spheres,
so long or thin pieces can visibly overlap. The floor is invisible unless the
scene also includes matching geometry.

`stats` reports the subject, frame, seed, piece count, total volume in m³, mass,
impulse and collision approximation. Inspect `stats["physics"]` for contact
events and maximum overlap before correction. If `coarse_steps` is positive,
increase `substeps` up to 32 and compare the fast contacts. Extremely thin
pieces, very low fragment mass or excessive angular velocity can exceed the
solver's limits. Use fewer pieces, increase thickness or reduce the impulse.
