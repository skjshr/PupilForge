# Scene JSON reference

A scene describes one continuous shot. Only `materials` and `objects` are required. Use metres, a right-handed coordinate system with +Z up, and linear RGB triples. Looking along +Y with this up vector puts +X on the right. There is no implicit floor, vehicle or sun.

See [joint weights and morph targets](deformation.md) for `mesh.deform`, [surface waves](water.md) for `shape: water` and [simulation](simulation.md) for generating motion keys. These examples work with the same scene, camera and material format.

## Complete example

This two-second shot follows a spinning top. The brass pin inherits the body's rotation. The tip rests at Z = 0, exactly on the upper surface of the table.

```json
{
  "frames": 48,
  "aspect": [16, 9],
  "camera": {
    "eye": [0.14, -0.31, 0.16],
    "target": [0, 0, 0.05],
    "fov": 31,
    "keys": [{"frame": 48, "eye": [-0.04, -0.29, 0.12]}]
  },
  "materials": {
    "oak": {"color": [0.28, 0.11, 0.04], "pattern": "wood", "bump": 0.2},
    "red": {"color": [0.48, 0.02, 0.01], "roughness": 0.24},
    "brass": {"color": [0.85, 0.56, 0.22], "metal": 1, "roughness": 0.19}
  },
  "objects": {
    "table": {"shape": "box", "size": [1, 1, 0.04], "position": [0, 0, -0.02], "material": "oak"},
    "top": {
      "shape": "lathe",
      "profile": [[0, 0], [0.05, 0.04], [0.05, 0.05], [0.008, 0.06], [0.008, 0.1], [0, 0.1]],
      "material": "red",
      "keys": [{"frame": 48, "rotation": [0, 0, 720]}]
    },
    "pin": {"shape": "sphere", "radius": 0.004, "parent": "top", "position": [0, -0.05, 0.045], "material": "brass"}
  },
  "lights": {
    "key": {"position": [-0.25, -0.2, 0.4], "radius": 0.1, "power": 0.6}
  }
}
```

## Shot settings

| Root field | Default | Accepted values |
| --- | --- | --- |
| `frames` | 96 | Integer 3–2400 at 24 fps |
| `aspect` | `[9,16]` | Width and height ratio `[9,16]`, `[16,9]` or `[1,1]` |
| `exposure` | 0 | −8 to +8 EV |
| `shutter` | 0.5 | 0–1 fraction of the frame interval. Use multiple samples for motion blur. |
| `bounces` | 4 | Integer 1–8 |
| `camera`, `environment` | See below | One object each |
| `objects`, `materials`, `lights` | Omit `lights` for environment and emission only | Maps keyed by names of 1–128 characters. Use 1–1024 objects, 1–256 materials and 0–64 lights. |

Use finite numbers and only the listed fields. Keep the JSON within 32 MiB. Stable object order preserves the colours of the ID pass.

## Objects

Every object needs a `shape`, its geometry fields and a `material` naming one entry in `materials`. Dimensions are local. Use positive lengths.

| Shape | Geometry fields |
| --- | --- |
| `box` | Full XYZ `size`. Optional `bevel` from 0 to half the shortest side. |
| `sphere` | Scalar `radius` or three `radii` for an ellipsoid. |
| `cylinder` | `radius` and `height`, centred on the origin along Z. |
| `tube` | Distinct XYZ endpoints `a` and `b` and a `radius`. Ends are capped. |
| `torus` | Major `radius` and smaller tube radius `minor`, around Z. |
| `rock` | `radius` sets the approximate size. Optional integer `seed` from 0 to 4294967295, default 0. |
| `lathe` | `profile` of at least two distinct successive `[radius,z]` pairs revolved around Z. Use zero radius only at endpoints. To close the surface, return to the first point or touch the axis at both ends. |
| `mesh` | XYZ `vertices` and `triangles` of three zero-based vertex indices each. Optional `normals` with one nonzero XYZ vector per vertex. For texture coordinates, give one `uv` pair per vertex. Duplicate vertices along seams. |
| `obj` | Relative `file` path to one local OBJ. |
| `water` | [Wave surface](water.md) with `size` in metres, optional wind and ripple sources. |

All shapes except `mesh`, `water` and `obj` accept integer `segments` up to 256. The minimum is 6 for spheres and rocks, 3 otherwise. Use consistent outward winding, especially for glass. Meshes support up to 300,000 triangles each. The scene limit is 1,000,000 triangles across unique shapes. Repeat identical geometry fields to share a mesh.

## Camera, lights and motion

- **Object transforms.** `position` and `rotation` default to `[0,0,0]`. Uniform `scale` defaults to 1. Apply scale, then Euler rotation in degrees about X, Y and Z in that order, then translation. A `parent` names another object whose transform applies to the result. Cycles are invalid.
- **Camera.** Defaults are `eye` at `[0,-4,1.4]`, `target` at `[0,0,1]`, `up` along `[0,0,1]` and vertical `fov` of 55° (5–145°). Keep the eye and target distinct and the up vector nonparallel to the view at every frame. `aperture` is the lens radius in metres (0–0.2, default 0). Omit `focus` to track the target distance or specify a positive distance in metres.
- **Lights.** Each light defaults to `position` of `[-2,-3,4]`, `radius` of 0.35 m, `color` of `[1,0.8,0.6]` and `power` of 16. A larger radius softens shadows. Intensity falls approximately with inverse distance squared. Place lights outside opaque housings.

Add a `keys` array to an object, camera or light. Each entry needs a strictly increasing integer `frame` in 1…`frames` and at least one animated field. Animate the three object transforms or any camera or light field listed above. Base values define frame 1 unless overridden there. Channels interpolate independently using monotone cubic curves and hold after their last key. Rotations preserve full turns. You can author motion directly or use [simulate](simulation.md) to produce contact and collision keys.

## Materials and environment

Material defaults are `color` of `[0.5,0.5,0.5]`, `roughness` of 0.5, `ior` of 1.5 (1–3), and zero `metal`, `transmission`, `bump` and `emit`. Use 0–1 for surface controls and RGB channels. `emit` accepts RGB up to 100,000 per channel. Pair visible emitters with explicit lights for direct illumination.

Choose a `pattern` from `solid` (default), `wood`, `stone`, `brushed`, `fabric`, `concrete`, `marble`, `ceramic`, `rubber` and `ice`. The secondary `accent` defaults to half the base colour. Material `scale` controls spatial frequency in object space. Start at 1 and increase for finer detail. Wood grain runs along local X.

The `environment` blends `horizon` `[0.35,0.42,0.5]`, `zenith` `[0.09,0.15,0.26]` and `ground` `[0.04,0.03,0.02]` as sky radiance, up to 10,000 per channel. `fog` sets extinction per metre (0–2, default 0).

## Local assets

Declare assets in a host-loaded JSON file. Use relative paths inside its directory, such as `"file": "models/vase.obj"` or `"texture": "maps/tile.png"`. Each file is limited to 32 MiB. Absolute paths, parent traversal and references resolving outside the directory are rejected.

OBJ imports positions, faces, UV coordinates and optional normals. It triangulates polygons of up to 256 corners and ignores groups and material libraries. Assign one material per object. A JPEG or PNG `texture` replaces `pattern`. PupilForge linearizes sRGB pixels, samples the authored UV chart with repetition and multiplies the result by `color`. UV origin is bottom left. Triangles with missing or degenerate coordinates use projection along three local axes. Set `color` to `[1,1,1]` for an untinted image. The shared linear RGB texture atlas has a 64 MiB limit.
