# Animated mesh deformation

A mesh can carry a skeleton, expression shapes or both. The renderer samples a pose directly at any frame. Scrubbing backward gives the same geometry as playing forward.

## A flexible probe

Copy the JSON into `probe.json`. Frame 1 is the bind pose. At frame 36 a second joint curls the tip while the `swell` morph widens the bend. At frame 72 the probe returns to rest. Change the middle weight to zero and compare frame 36 to isolate the shape correction. The small number of rings keeps the example editable.

```json
{
  "frames": 72,
  "aspect": [1,1],
  "camera": {"eye":[0.195,-0.53,0.245],"target":[0.049,0,0.113],"fov":30,"aperture":0.001},
  "environment": {"horizon":[0.17,0.21,0.25],"zenith":[0.18,0.25,0.32]},
  "materials": {
    "silicone": {"color":[0.64,0.13,0.041],"roughness":0.37},
    "socket": {"color":[0.42,0.38,0.31],"roughness":0.23,"metal":0.88},
    "slate": {"color":[0.056,0.066,0.072],"roughness":0.52}
  },
  "lights": {
    "key":{"position":[-0.32,-0.26,0.57],"power":0.57,"radius":0.14},
    "rim":{"position":[0.25,0.26,0.31],"color":[0.62,0.8,1],"power":0.39,"radius":0.09}
  },
  "objects": {
    "table":{"shape":"box","material":"slate","position":[0,0,-0.03],"size":[3,3,0.06]},
    "mount":{"shape":"cylinder","material":"socket","position":[0,0,0.01],"radius":0.043,"height":0.02},
    "rim":{"shape":"torus","material":"socket","position":[0,0,0.02],"radius":0.029,"minor":0.004},
    "probe": {
      "shape":"mesh","material":"silicone","position":[0,0,0.017],
      "vertices":[
        [0.025,0,0],[0.01768,0.01768,0],[0,0.025,0],[-0.01768,0.01768,0],
        [-0.025,0,0],[-0.01768,-0.01768,0],[0,-0.025,0],[0.01768,-0.01768,0],
        [0.022,0,0.06],[0.01556,0.01556,0.06],[0,0.022,0.06],[-0.01556,0.01556,0.06],
        [-0.022,0,0.06],[-0.01556,-0.01556,0.06],[0,-0.022,0.06],[0.01556,-0.01556,0.06],
        [0.02,0,0.087],[0.01414,0.01414,0.087],[0,0.02,0.087],[-0.01414,0.01414,0.087],
        [-0.02,0,0.087],[-0.01414,-0.01414,0.087],[0,-0.02,0.087],[0.01414,-0.01414,0.087],
        [0.019,0,0.105],[0.01344,0.01344,0.105],[0,0.019,0.105],[-0.01344,0.01344,0.105],
        [-0.019,0,0.105],[-0.01344,-0.01344,0.105],[0,-0.019,0.105],[0.01344,-0.01344,0.105],
        [0.018,0,0.132],[0.01273,0.01273,0.132],[0,0.018,0.132],[-0.01273,0.01273,0.132],
        [-0.018,0,0.132],[-0.01273,-0.01273,0.132],[0,-0.018,0.132],[0.01273,-0.01273,0.132],
        [0.017,0,0.183],[0.01202,0.01202,0.183],[0,0.017,0.183],[-0.01202,0.01202,0.183],
        [-0.017,0,0.183],[-0.01202,-0.01202,0.183],[0,-0.017,0.183],[0.01202,-0.01202,0.183],
        [0.012,0,0.197],[0.00849,0.00849,0.197],[0,0.012,0.197],[-0.00849,0.00849,0.197],
        [-0.012,0,0.197],[-0.00849,-0.00849,0.197],[0,-0.012,0.197],[0.00849,-0.00849,0.197],
        [0,0,0.202],[0,0,0]
      ],
      "triangles":[
        [0,1,9],[0,9,8],[1,2,10],[1,10,9],[2,3,11],[2,11,10],[3,4,12],[3,12,11],
        [4,5,13],[4,13,12],[5,6,14],[5,14,13],[6,7,15],[6,15,14],[7,0,8],[7,8,15],
        [8,9,17],[8,17,16],[9,10,18],[9,18,17],[10,11,19],[10,19,18],[11,12,20],[11,20,19],
        [12,13,21],[12,21,20],[13,14,22],[13,22,21],[14,15,23],[14,23,22],[15,8,16],[15,16,23],
        [16,17,25],[16,25,24],[17,18,26],[17,26,25],[18,19,27],[18,27,26],[19,20,28],[19,28,27],
        [20,21,29],[20,29,28],[21,22,30],[21,30,29],[22,23,31],[22,31,30],[23,16,24],[23,24,31],
        [24,25,33],[24,33,32],[25,26,34],[25,34,33],[26,27,35],[26,35,34],[27,28,36],[27,36,35],
        [28,29,37],[28,37,36],[29,30,38],[29,38,37],[30,31,39],[30,39,38],[31,24,32],[31,32,39],
        [32,33,41],[32,41,40],[33,34,42],[33,42,41],[34,35,43],[34,43,42],[35,36,44],[35,44,43],
        [36,37,45],[36,45,44],[37,38,46],[37,46,45],[38,39,47],[38,47,46],[39,32,40],[39,40,47],
        [40,41,49],[40,49,48],[41,42,50],[41,50,49],[42,43,51],[42,51,50],[43,44,52],[43,52,51],
        [44,45,53],[44,53,52],[45,46,54],[45,54,53],[46,47,55],[46,55,54],[47,40,48],[47,48,55],
        [48,49,56],[1,0,57],[49,50,56],[2,1,57],[50,51,56],[3,2,57],[51,52,56],[4,3,57],
        [52,53,56],[5,4,57],[53,54,56],[6,5,57],[54,55,56],[7,6,57],[55,48,56],[0,7,57]
      ],
      "deform":{
        "joints":{
          "base":{"pivot":[0,0,0],"keys":[{"frame":36,"rotation":[0,-6,0]},{"frame":72,"rotation":[0,0,0]}]},
          "tip":{"pivot":[0,0,0.1],"parent":"base","keys":[{"frame":36,"rotation":[0,73,0]},{"frame":72,"rotation":[0,0,0]}]}
        },
        "weights":[
          {"base":1},{"base":1},{"base":1},{"base":1},
        {"base":1},{"base":1},{"base":1},{"base":1},
        {"base":1},{"base":1},{"base":1},{"base":1},
        {"base":1},{"base":1},{"base":1},{"base":1},
        {"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},
        {"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},{"base":0.78,"tip":0.22},
        {"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},
        {"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},{"base":0.41,"tip":0.59},
        {"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},
        {"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},{"base":0.03,"tip":0.97},
        {"tip":1},{"tip":1},{"tip":1},{"tip":1},
        {"tip":1},{"tip":1},{"tip":1},{"tip":1},
        {"tip":1},{"tip":1},{"tip":1},{"tip":1},
        {"tip":1},{"tip":1},{"tip":1},{"tip":1},
        {"tip":1},{"base":1}
        ],
        "morphs":{
          "swell":{
            "indices":[16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31],
            "deltas":[
              [0.004,0,0],[0.00283,0.00707,0],[0,0.01,0],[-0.00283,0.00707,0],
        [-0.004,0,0],[-0.00283,-0.00707,0],[0,-0.01,0],[0.00283,-0.00707,0],
        [0.004,0,0],[0.00283,0.00707,0],[0,0.01,0],[-0.00283,0.00707,0],
        [-0.004,0,0],[-0.00283,-0.00707,0],[0,-0.01,0],[0.00283,-0.00707,0]
            ],
            "keys":[{"frame":36,"weight":1},{"frame":72,"weight":0}]
          }
        }
      }
    }
  }
}
```

## Editing a rig

Use `deform` on an inline `mesh` object. The rig acts in the mesh's own coordinates, in metres. The usual object transform then places it in the scene. Material and UV bindings follow the same vertex indices. The sample order is additive morphs, skinning, then a fresh set of smooth normals.

| Field in `deform` | Meaning |
| --- | --- |
| `joints` | Up to 128 named joint definitions. Each requires a `pivot` in the original mesh's coordinates. An optional `parent` names a joint in this rig. |
| `weights` | Required with joints. Each vertex has one dictionary of at most eight joint weights in 0–1. Positive totals are normalized. An empty dictionary leaves that point in the morphed pose. |
| `skinning` | The default `dual_quaternion` blends rotations and translations while preserving the radius of a simple axial twist. Use `linear` to blend transformed positions directly. |
| `morphs` | Up to 128 named sets of XYZ displacements. Without `indices`, list a delta for every vertex. Otherwise give unique zero-based indices and one delta per entry. |

Joint `position` is a translation from the bind pose, expressed in the parent frame. Joint `rotation` applies Euler angles in degrees around X, Y and Z in order. Both default to zero. Pivots are always specified in the original mesh space, even for children. Translating a parent moves its descendants. Multiple skeleton roots are allowed.

Morph `weight` defaults to zero and accepts −1 through 1. Each displacement is multiplied by its current weight and added to the bind vertex. For example, a localized cheek deformation can share a joint rig with a rotating jaw. Motion is authored. The renderer does not infer facial anatomy, muscle behaviour or contact.

Animate the joint's `position` or `rotation`, or the morph's `weight`, with independent [scene tracks](scene-format.md). Key numbers increase strictly from 1 through the final frame. A key at frame 1 replaces the base value. The last pose holds. The rig stores channel curves and joint poses, with no per-frame vertex cache.

A deformed mesh supports 300,000 vertices, 300,000 triangles and one million total displacement rows, subject to the scene's overall limits. Triangle winding determines smooth outward normals. Duplicate a vertex along a hard edge. Input normals are validated and serve as a fallback for points with no net incident face normal. Keep the animated triangles nondegenerate and inspect joint bends for self-intersections.

## Check geometry in Python

```python
import json
from pathlib import Path
from pupilforge import deform, shapes

scene = json.loads(Path("probe.json").read_text(encoding="utf-8"))
obj = scene["objects"]["probe"]
spec = {k: obj[k] for k in ("shape", "vertices", "triangles", "deform")}
rig = deform.compile_mesh(spec, scene["frames"])
for frame in (1, 36, 72):
    mesh = rig.sample(frame)
    nodes, faces = shapes.pack(mesh)
    print(frame, "tip", mesh["vertices"][56], "triangles", len(faces))
```

Pass just the geometry and deformation fields to `compile_mesh`. A sample contains new vertices and normals plus shared, read-only triangle indices and UVs where present.
