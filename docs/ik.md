# Two-bone inverse kinematics

Save as `step.json`. The hip advances, the knee bends toward negative Y, and the foot lifts between two planted intervals. The numbers illustrate a step and do not come from motion capture.

```json
{
  "frames": 24,
  "camera": {"eye":[2.1,-1.1,0.9],"target":[0,-0.2,0.46],"fov":43},
  "materials": {"bone":{"color":[0.77,0.38,0.1]},"rubber":{"color":[0.05,0.11,0.18]}},
  "objects": {
    "hip": {"shape":"tube","material":"bone","a":[0,0,0],"b":[0,0,-0.43],"radius":0.063,
            "position":[0,0.1,0.85],"keys":[{"frame":24,"position":[0,-0.4,0.86]}]},
    "knee": {"parent":"hip","shape":"tube","material":"bone","a":[0,0,0],"b":[0,0,-0.43],
             "radius":0.048,"position":[0,0,-0.43]},
    "foot": {"parent":"knee","shape":"box","material":"rubber","size":[0.12,0.25,0.1],
             "position":[0,0,-0.43]},
    "floor": {"shape":"box","material":"rubber","size":[3,3,0.08],"position":[0,0,-0.04]}
  }
}
```

Use this JSON object as the value of `simulate --ik`.

```json
{
  "root":"hip","joint":"knee","tip":"foot","pole":[0,-1,0],
  "targets":[
    {"frame":1,"position":[0,0,0.05]},
    {"frame":12,"position":[0,-0.19,0.18]},
    {"frame":18,"position":[0,-0.42,0.05]}
  ],
  "contacts":[[1,7],[18,24]],
  "flexion":[0,145]
}
```

Save the second block as `markers.json`. Compare the planted poses at frames 1 and 22 with the swing at frame 12. Run this in a POSIX shell.

```sh
pupilforge --backend native --scene step.json simulate --ik "$(cat markers.json)" --frames 1 12 22 --out step.jpg --report proposal.json
```

The [simulation review](simulation.md) compares the original scene with the patch. For in-memory use on any platform, call the solver directly.

```python
from pupilforge import ik, stage
import json
from pathlib import Path

scene, _ = stage.load("step.json")
options = json.loads(Path("markers.json").read_text(encoding="utf8"))
patch, stats = ik.bake(scene, **options)
take = stage.merged(scene, patch)
print(stats)
```

## Retarget tracked points

1. Calibrate the footage or export markers from a motion-capture tool. Convert positions to world XYZ in metres, Z up. Align the clip to 24 fps and index the first frame as 1. Recovering depth, camera motion and joint locations from pixels is outside this solver.
2. Select three consecutive nodes in the direct parent chain. For an arm, use shoulder, elbow and wrist. Their origins are the joint centres. A target tracks the tip origin, so include any ankle-to-sole or wrist-to-grip offset. To solve a skinned character, add `"mesh":"actor"` and name the nodes in that mesh's `deform.joints`. Existing bind-space pivots, ancestor animation and uniform scale are respected.
3. Supply `targets` as increasing frame and position keys starting at 1. Sparse markers use the same monotone cubic curve as other scene tracks. The last value holds. The `pole` vector gives the preferred world direction of knee or elbow bend. For a turning subject, replace it with measured world-space knee or elbow markers in the same key format as `targets`. The following markers guide the knee.

```json
{"pole":[{"frame":1,"position":[0,-0.1,0.47]},
         {"frame":12,"position":[0.04,-0.43,0.58]},
         {"frame":24,"position":[0,-0.55,0.46]}]}
```

The marker sets the bend plane. The two segment lengths determine the joint location. A marker must be distinct from the root. At a pole crossing the solver carries the preceding bend plane through the singularity to prevent a sudden flip. Set `flexion` to the measured minimum and maximum bend in degrees. The default is `[0,180]` with zero at full extension. Choose narrower limits for the subject.

## Planting and review

- `contacts` accepts ordered non-overlapping inclusive frame pairs. During each interval the tip holds its first reachable world position and its original world orientation at entry. The curve ignores marker drift inside that interval and interpolates from the held marker on release. Outside contact the solver keeps the authored world orientation of the tip.
- The patch sets rotation keys at each frame on the three nodes only. Existing position and scale keys remain intact. Use a second solve on the merged scene for a separate limb. Moving the pelvis afterwards requires rebaking affected legs.
- `contact_frames` counts held frames. `max_error_m` measures the largest difference from the requested trajectory after contact filtering. `clamped_frames` counts misses over 0.1 micrometre. `max_slip_m` measures the largest departure from a planted tip's first reached position. These are analytic pivot diagnostics before rendering or skin weighting. A large miss with little slip can mean a stable plant at the wrong height.
- Review the foot geometry, the shadows under it and the transition into swing. The solver never translates the pelvis or stretches a segment to repair a bad mark. If the root moves too far, the plant can slip. Adjust the root trajectory, limb scale or marker registration. Torso balance, toe roll, surface detection, collisions and secondary deformation need separate tracks or simulation.
