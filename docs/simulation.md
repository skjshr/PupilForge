# Preview motion and breakage

Use `simulate` in [scene mode](studio.md) to propose either rigid motion or a box breaking into pieces. The two rows show the original shot and the proposed shot at the same times. No edit is applied, and no frame sequence is written. The optional proof image and JSON report are the only files created by these examples.

## Tabletop example

The [example scene](../examples/dynamics.json) combines animated joints, a deforming hose and a water tank. The two ripple sources are authored at the probe contact times. To add a ball striking the crate, run these commands from the source checkout with the [native scene library](studio.md#run-on-cpu) configured. Use a POSIX shell.

```sh
pupilforge --backend native --scene examples/dynamics.json simulate --bodies '{"ball":{"velocity":[1.7,0,2],"mass":1},"crate":{"mass":0.95,"friction":0.25}}' --frames 1 16 33 --out motion.jpg --report impact.json
pupilforge --backend native --scene examples/dynamics.json export --from-report impact.json --height 576 --samples 36 --output-dir takes
```

For a sphere falling into a horizontal [water surface](water.md), add `--water` to `simulate --bodies` or pass `"water":true` over MCP. Set the floor below the water height. The solver interpolates the crossing between two poses and emits a wave based on the object's downward speed and radius. Check `stats.ripples` for detected events. Existing sources take precedence. This is a one-way approximation. A crossing and rebound within the same frame may be missed. It does not add buoyancy, drag, spray or a reaction force.

## Drop a body

After [building the native tracer](studio.md#run-on-cpu), try the built-in `new` scene. Run the commands from a directory with unused output names. Select `--backend hip` throughout if using the HIP tracer.

```sh
pupilforge --backend native --scene new simulate --bodies '{"subject":{"velocity":[0.25,0,1.1],"restitution":0.6}}' --frames 1 12 24 --out bounce.jpg --report bounce.json
pupilforge --backend native --scene new review --from-report bounce.json --window 1 24 --out motion.jpg
pupilforge --backend native --scene new apply --from-report bounce.json --out animated.json
```

The physics floor lies at Z = 0 and has no visible geometry. Add a surface to the scene to show it. Only objects named in `bodies` participate in collisions. Include a fixed obstacle by giving it `"mass":0`. At least one mass must be positive.

- Choose 1–64 root objects. Motion starts from their authored pose at `--start-frame`, default 1. Scale must remain fixed after release. The solver replaces later positions and rotations of moving bodies with a key at every frame.
- Each object accepts `mass` in kg, `velocity` in m/s and `angular_velocity` in degrees/s along world axes. Defaults are 1 kg and zero velocities. Default `restitution` is 0.35 and `friction` is 0.5.
- Boxes use their size. Spheres and rocks use a sphere collider. For other shapes specify a local `radius` or full `size` triple in metres. Those fields override the collider without changing the rendered mesh.

## Break a box

Save this [scene document](scene-format.md) as `pane.json`.

```json
{
  "frames": 36,
  "aspect": [16, 9],
  "camera": {"eye": [1.3, -4.4, 2.4], "target": [0.1, 0.3, 0.95], "fov": 36},
  "materials": {
    "oak": {"color": [0.6, 0.2, 0.04]},
    "ground": {"color": [0.21, 0.24, 0.27]}
  },
  "lights": {"key": {"position": [-1, -2, 4], "power": 28, "radius": 0.5}},
  "objects": {
    "pane": {
      "shape": "box", "size": [1.4, 0.12, 1.25],
      "position": [0, 0, 1.2], "material": "oak"
    },
    "floor": {
      "shape": "box", "size": [16, 16, 0.1],
      "position": [0, 0, -0.05], "material": "ground"
    }
  }
}
```

```sh
pupilforge --backend native --scene pane.json simulate --fracture '{"subject":"pane","frame":8,"pieces":8,"seed":7,"impulse":[0.6,1,1],"point":[0,-0.06,0.15]}' --out shards.jpg --report shards.json
```

Choose a static, unbevelled box with no parent or children. The box holds together through the specified frame. This is an authored break time, independent of contact events. Use a frame before the end of the shot. Keep `seed` fixed for repeatable cuts.

- `point` is relative to the unscaled box centre in local metres. Choose a point in or on the box. `impulse` is a world-space vector in N·s.
- `pieces` accepts 2–64. `mass` describes the whole box in kg. `spread` controls additional velocity variation in m/s. The fragments inherit the material.
- The fragments collide with one another and the floor using inscribed spheres. Thin or pointed parts can visibly intersect. The result is an animation approximation. It cannot predict real material failure.

## Use with an agent

Call `describe` first. Send `simulate` the current `revision` and exactly one of `bodies` or `fracture`. The following request uses the worker's current revision for the pane scene.

```json
{"fracture":{"subject":"pane","frame":8,"pieces":8,"seed":7},"frames":[7,11,36]}
```

1. Optionally set `frames` to 1–3 one-based indices. This selects the comparison columns only. At 24 fps the solver uses 8 `substeps` per frame by default, adjustable from 1 to 32. The default `gravity` is [0, 0, −9.81] m/s² and `floor` is a world Z coordinate in metres.
2. Inspect the lower row, `rows[1].rgb_change`, and `stats` (or `stats.physics` for a break). The first 24 reported contact events name the objects. A null second name denotes the floor. Check `max_overlap_m` and `coarse_steps` for possible interpenetration or missed collisions. Increase substeps and review again if necessary. Large image changes alone do not establish quality.
3. To adopt, pass the returned **original** `revision` and `patch` unchanged to `edit`. Check that the new revision equals `candidate_revision`. Keep nulls in fracture patches to remove the original box. A stale revision requires a new simulation.
4. Call `review` around the event, then inspect individual frames with `preview`. Use `save_scene` or `export` only after inspection on a worker configured with an output directory.

The CLI and MCP action share the same replay limit. `patch_bytes` counts the ASCII JSON patch with ordinary whitespace. The action reserves 4 KiB for the 1 MiB request envelope. For an oversized edit, shorten the shot or reduce the number of moving bodies or fragments. Selecting fewer proof frames does not shrink the motion tracks.
