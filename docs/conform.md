# Fit moving 3D geometry to footage

Use a local constant-frame-rate MP4, a rough [scene](scene-format.md) with a named object, and the matching camera. Give the object plausible dimensions and an approximate track. Use the same real-time playback speed and metric scale. Leave this worker running while you iterate.

```sh
pupilforge --backend native --scene model.json --reference motion.mp4 serve
```

Only the host selects the paths. The proof includes pixels from the reference and a connected agent can transmit the image to its model provider. Use the local CLI alone for private review. The 3D renderer receives geometry, materials and transforms. Reference images never enter the scene as a plate or texture.

## Agent loop

1. Read `describe` with `document=true`. Keep the original JSON. Pick one clearly visible moving object in an uninterrupted shot. Use 8–48 scene frames at 24 fps. The reference starts at the same 1-based frame unless you specify `reference_start`. The default window starts at scene frame 1 and uses up to 48 available frames.
2. Call `conform` with `rounds=0` to inspect tracking first. Check the cyan outline on the reference. Provide a tight first-frame `roi` in the centre-cropped view, measured from top left as fractional x, y, width and height. Without it the worker uses the initial rendered bounds. If tracking fails, move the window or correct the crop. A median background needs unobstructed views of the area behind the moving subject.
3. Use the same ROI and time range to test changes. For example, for a box sliding on a floor, use the following MCP arguments after substituting the scene names, revision and coordinates.

```json
{
  "revision": "from-describe",
  "subject": "crate",
  "window": [1, 36],
  "roi": [0.22, 0.48, 0.14, 0.21],
  "mode": "grounded",
  "floor": 0,
  "rounds": 4,
  "carve": true,
  "compact": true
}
```

4. Read `tracking.dropped`, `validation`, `physics` and `diagnosis`. The proof shows reference, original render, proposal and a magnified mask comparison in rows. Orange marks extra geometry, cyan marks missing coverage, white marks common pixels. Check the original and revised views around the largest error and contact frames. A better overlap can still mean an implausible shape, a wrong identity or a bad depth estimate.
5. Only a `review` result has an accepted search candidate. Call `preview` with both `revision` and `candidate_revision`, `frames` around the defect and `layer` set to `clay`, `normal` or `beauty`. Compare at delivery size. Test another edit when the most visible error remains, or use `edit` with those same two revision IDs to commit the candidate in RAM. Another conform call replaces the proposal. A scene edit invalidates it. Compact mode leaves large geometry and motion patches in the worker, avoiding the stdio request size limit.
6. Remeasure the edited scene with zero rounds. Run `review` on neighbouring frames and check a separate time interval if one is available. A window controls evidence, while dimensions and animation keys can change the shot outside that window. Use [match](matching.md) for materials, lighting and colour after the shape holds up. Save only the reviewed scene. Keep the original until you have compared the full shot.

## Choose the constraint

- `tracked` estimates centre motion, orientation, dimensions of boxes and ellipsoids, and uniform size for other shapes. It accounts for the camera and parent transforms. Specify `floor` to reject more than 2 mm of penetration on supported shapes, or `max_accel` to reject excessive world-space acceleration. This mode has no automatic collision response.
- `grounded` keeps the object on a horizontal plane at each shutter centre. It tries both vertical placement and camera-ray intersection. Automatic proposals preserve authored orientation and fit a smooth drift to the authored path. Boxes, spheres, ellipsoids and undeformed inline meshes are supported. The default floor is Z = 0 m and the default peak centre acceleration ceiling is one gravity (9.81 m/s²). Set `max_accel` for your scene. Contact alone says nothing about grip or balance.
- `ballistic` fits a single unparented, constant-scale sphere with no children and a static scene camera. It estimates the release, radius, velocity and candidate surface response and uses [rigid motion](physics.md) to bake the trajectory. Positive `gravity` means down along world Z, default 9.81 m/s². The floor defaults to zero. Use the original real-time rate and calibrated camera. Spinning, rolling, blur and missing impacts can make physical coefficients ambiguous. Rebound frames are sampled reversals. They can straddle a contact between frames.

In ballistic mode, a source at or above 24 fps can have uneven sample times on the 24 fps timeline. The solver uses the decoded exposure times relative to the first sample. When the grids differ, `capture_frames` lists their fractional scene frames. For measurement and the comparison proof the isolated ball's 3D centre is interpolated between authored poses at those times, clamped to the scene endpoints. When the incoming and outgoing ballistic arcs meet at the specified floor, the proof uses those two arcs across the bounce. Multiple impacts within one frame can still be misrepresented. The scene, regular preview and production export keep the original 24 fps clock.

For a rigid box, `carve=true` adds a final search over volume estimates from the tracked silhouettes and the fitted camera and poses. It needs at least four sufficiently large, unclipped training views and a change in viewing direction. Each proposal replaces the box with one closed indexed mesh made of star-shaped sections around the longest axis. A single view cannot recover hidden detail. The outline cannot tell you which parts are wheels, articulate a body, see behind an occluder or infer an interior. Supply those parts and constraints separately. Use [IK](ik.md) for limb targets and [buoyancy](buoyancy.md) for the supported floating-body model.

## Selection and limits

- A search uses 0–6 rounds, default 3, with early stopping. To test your own hypotheses supply up to six first-round scene merge `patches` that only change the named object. Ballistic fits use the solver alone. Each proposal is traced with depth and occlusion using the object-ID pass.
- At least 75% of observations must be usable, including both ends, with no gap longer than two dropped frames and at least three withheld observations. The confidence threshold of 0.21 is a heuristic. Foreground tracking sees the video burst. Alternating reliable observations and the endpoints drive fitting. Other reliable times are withheld from parameter search, not independent recordings.
- Lower loss combines centred outline, area and aspect, position, intersection over union (IoU), image velocity, acceleration and velocity-change timing. Higher IoU is better. No score measures photorealism. The worker rechecks checkpoints at measurement resolution on fitting times before checking one finalist on withheld times and the full sequence. Lack of improvement, a major cue regression or loss of visibility retains the original. `needs_review` stays true. Repeated checks on the same clip eventually expose all of its data to the reviewing agent.
- `stabilize=true` compensates for mild camera jitter during segmentation, then restores the observed masks to the camera view. It needs a textured background and rejects unstable alignments. It cannot recover a moving 3D camera. Large pans, changing identity, crowds, cuts, transparent surfaces, rolling shutter, downsampling to 24 fps and contact blur can give unreliable motion cues.
- Default processing limits the reference burst to 42 million pixels at up to 1080 pixels high. `full=true` allows 100 million pixels for 1080p analysis. Large targets use a reduced tracking pass and a full-size boundary refinement where motion supports it. Small targets can use the full grid. Allow several hundred MiB of free RAM. A session reuses one reference mask burst and up to 32 MiB of packed 3D masks. No image sequence is written.

## Local comparison and replay

The CLI uses new filenames. The optional `--proof-video` uses FFmpeg with libx264 and includes source footage, original render, proposed render and a moving overlap crop at 24 fps. The 360-pixel-high render tiles are inspection proxies. Keep this silent comparison private when the footage is for reference only. Omit all output flags to return the JSON report without writing any proof.

```sh
pupilforge --backend native --scene model.json --reference motion.mp4 conform --subject crate --window 1 36 --roi .22 .48 .14 .21 --mode grounded --carve --full --out check.jpg --report fit.json --proof-video compare.mp4
pupilforge --backend native --scene model.json apply --from-report fit.json --out revised.json
```

Inspect the proof and report before replay. Keep the same input scene, backend and renderer version. For scenes with external assets, use the worker and retain the edited document alongside the original assets.
