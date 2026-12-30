# Preview motion and breakage

Use `simulate` in [scene mode](studio.md) to try one motion model at a time. Choose rigid bodies, a breaking box, a floating sphere or inverse kinematics (IK) for a joint chain. The two rows show the original shot and the proposed shot at the same times. No edit is applied, and no frame sequence is written. The optional proof image and JSON report are the only files created by these examples.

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
- Floor contact uses the lowest vertices of each rotated fragment. Contact between fragments uses inscribed spheres. Thin or pointed parts can visibly intersect. The result is an animation approximation. It cannot predict real material failure.

## Float a sphere

Save the [pool scene](buoyancy.md) as `pool.json`. Try these frames around the initial splash and rebound.

```sh
pupilforge --backend native --scene pool.json simulate --buoyancy '{"subject":"ball","water":"pond","mass":2.85,"velocity":[0.42,0,0]}' --substeps 8 --frames 8 12 27 --out float.jpg --report float.json
```

The sphere must be a root object with a scalar radius. Choose a stationary, unrotated root water surface at unit scale. Set `mass` in kg, `velocity` in m/s, fluid `density` in kg/m³ and dimensionless `drag`. The `water` name inside `buoyancy` identifies the surface. The separate `--water` switch belongs to rigid bodies only.

Check `stats.first_contact` for the entry frame and `stats.max_submerged_fraction` for the deepest immersion. A null contact indicates no entry. Without explicit proof frames the comparison includes the first contact when it falls inside the shot.

## Plant a foot

Save the [two-bone example](ik.md) as `step.json`. The following request fixes the foot during contact and moves it between the two holds.

```sh
pupilforge --backend native --scene step.json simulate --ik '{"root":"hip","joint":"knee","tip":"foot","pole":[0,-1,0],"targets":[{"frame":1,"position":[0,0,0.05]},{"frame":12,"position":[0,-0.19,0.18]},{"frame":18,"position":[0,-0.42,0.05]}],"contacts":[[1,7],[18,24]],"flexion":[0,145]}' --frames 1 12 24 --out step.jpg --report step.json
```

Choose a direct parent chain. For mesh joints, set `mesh` to the object that owns the rig. Supply world-space targets in metres from frame 1 and a world-space bend direction in `pole`. Contact intervals include both endpoints. `flexion` is a pair of degree limits. Check `stats.max_slip_m`, `stats.max_error_m` and `stats.clamped_frames`. If a goal is out of reach, adjust the target or root motion and compare again.

## Use with an agent

Call `describe` first. Send `simulate` the current `revision` and exactly one of `bodies`, `fracture`, `buoyancy` or `ik`. The following request uses the worker's current revision for the pane scene.

```json
{"fracture":{"subject":"pane","frame":8,"pieces":8,"seed":7},"frames":[7,11,36]}
```

1. Optionally set `frames` to 1–3 one-based indices. This selects the comparison columns only. At 24 fps the physical solvers use 8 `substeps` per frame by default, adjustable from 1 to 32. IK runs directly on the frame targets. Use `gravity` and `floor` with bodies or fracture only. The default `gravity` is [0, 0, −9.81] m/s² and `floor` is a world Z coordinate in metres.
2. Inspect the lower row, `rows[1].rgb_change`, and `stats` (or `stats.physics` for a break). For rigid bodies and fragments, the first 24 reported contact events name the objects. A null second name denotes the floor. Check `max_overlap_m` and `coarse_steps` for possible interpenetration or missed collisions. Increase substeps and review again if necessary. Large image changes alone do not establish quality.
3. To adopt, pass the returned **original** `revision` and `patch` unchanged to `edit`. Check that the new revision equals `candidate_revision`. Keep nulls in fracture patches to remove the original box. A stale revision requires a new simulation.
4. Call `review` around the event, then inspect individual frames with `preview`. Use `save_scene` or `export` only after inspection on a worker configured with an output directory.

The CLI and MCP action share the same replay limit. `patch_bytes` counts the ASCII JSON patch with ordinary whitespace. The action reserves 4 KiB for the 1 MiB request envelope. For an oversized edit, shorten the shot or reduce the number of moving parts. Selecting fewer proof frames does not shrink the motion tracks.
