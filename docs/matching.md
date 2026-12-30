# Match a render against a photo or video

For shape, motion and floor contact, run [conform](conform.md) before grading the shot.

Use a trusted local reference you have permission to share with the reviewing client. Start the worker with `--scene` and `--reference` **before** `serve`. The client can change the 3D scene and propose alternatives. Only the host selects the media path. The reference is never composited into the scene.

**Privacy.** The comparison image includes pixels from the reference. A connected agent may send that image to its model provider. Run from the CLI without an agent for local-only comparison. Keep the proof and the JSON report private if the reference or scene is private. The report contains reference metadata, a short content identifier and proposed edits, including any geometry they introduce.

## A repeatable session

Use the [CPU tracer or the supported HIP backend](studio.md). Installations upgrading from 0.26 need to rebuild the native scene tracer into a new file. A host with a scene and a photograph can start an MCP worker like this.

```sh
pupilforge --backend native --scene model.json --reference photo.jpg serve
```

In a [Codex or Claude Code configuration](studio.md#direct-a-shot-with-an-agent), use the same flags in the argument array. Choosing `--scene new` allows the agent to construct the scene from scratch. A host-supplied scene can also preload local meshes and textures. Omit `--reference` to remove the `match` tool entirely.

An example instruction for an agent follows.

> Call describe with document enabled. Keep the baseline. Identify the subject, materials, camera and key times. Compare against the reference using match with zero rounds. Inspect the four rows. Decide whether the framing corresponds closely enough for aligned mode. Locate the largest difference and inspect the material and geometry of the named object in the ID, clay and beauty passes. Test alternatives that address that cause. Keep the camera path and story beats intact. Check held-out times, contact, reflections and fine texture before adopting a patch. Inspect a preview at the intended delivery resolution. Review the whole shot after each accepted edit. Stop if the checks disagree, the image plateaus, or three passes have run. Report remaining defects and any reverted edits.

1. `describe` returns the working revision and reference duration. With video, choose overlapping times. The first frame is 1.
2. Run `match` with `{"rounds":0}` to measure without searching. Each column is one time. Read the rows as reference, original scene, retained proposal and residual over the retained proposal. Red marks contributions to the difference. The first row repeats for a single photo.
3. Inspect `diagnosis.frame`, `region` (normalized left, top, width, height), `largest_term` and `contributors`. Object names come from the first visible surface of the 3D scene. Null indicates background. A glass surface may be listed even when the problem lies behind it.
4. Call `match` with `{"rounds":4}` for an automatic search. Add `"aligned":true` only when the same subject, layout and times correspond. For the [workbench](../pupilforge/scenes/workbench.json), an agent could also propose changes such as `{"patches":[{"camera":{"aperture":0.0018}},{"camera":{"fov":40}}],"rounds":3}`. Up to six independent JSON merge patches may alter geometry, motion or other scene properties while preserving duration and aspect. The first round compares them against automatic edits. Use `materials` to limit automatic surface edits to named materials. An empty array disables automatic surface edits.
5. `history` lists attempts and `verification` lists the rechecks. `validation` records up to two additional times that were excluded from the search. A null validation means the renderer could not check an independent time or did not have an improving candidate to check. A single photo supplies no new visual evidence across time.
6. `match` never commits an edit. If the proposed image survives inspection, call `edit` with the returned `revision` and `patch`. Confirm the new revision equals `candidate_revision`. Re-run `match` with zero rounds and use `review` to look for new problems between samples. Retain the earlier document so you can restore it with `edit` using the current revision. For additional rounds after adoption, vary the check times to reduce overfitting.

## CLI

These commands use a POSIX shell. Use a different filename for each selected proof and report.

```sh
pupilforge --backend native --scene model.json --reference photo.jpg match --rounds 4 --out comparison.jpg --report decision.json
pupilforge --backend native --scene model.json preview --from-report decision.json --frames 1 --height 720 --samples 32 --out check.jpg
pupilforge --backend native --scene model.json apply --from-report decision.json --out selected.json
```

`apply` writes self-contained documents. For a scene with external assets, keep the original folder structure and use the report to preview or export the selected revision. Replay does not require the photo. The report and its revisions are tied to the source scene and renderer. If either changed, compare again.

## What the score means

- With different compositions the renderer compares distributions of brightness, colour, detail at multiple scales, local contrast and highlights. It uses a one-dimensional transport distance for each feature. Matching these distributions does not establish that two objects have the same shape or identity.
- With aligned views, corresponding locations, local structure and distributed edge matches guide conservative camera orientation and focal length edits. Each edit is retraced in 3D. The fit cannot recover an occluded subject or infer an arbitrary 3D model.
- For video the change in RGB between sampled times contributes to the score. This measures the amount of change. It cannot identify a wrong direction, gait or pose. Use a fixed-frame-rate MP4 with matching start time. The decoder samples the source at 24 fps and stops at the shorter duration. It never loops the reference.
- Inputs are centre-cropped to the scene aspect. `reference_upscaled` warns when the 288-pixel comparison needs enlargement. Avoid judging fine detail in undersized or heavily compressed sources.
- By default three rounds test exposure, static lighting, environment and material properties on 112-pixel previews at four samples per pixel. The algorithm stops on a plateau. It renders the best checkpoint again at 288 pixels high and 12 samples. A loss of texture, highlight clipping, a regression on a sampled frame or a worse motion score can trigger a rollback to an earlier checkpoint. Failure on held-out times restores the original. A report's lower loss is evidence about these features only.
- The 32 MiB reference cache and 64 MiB preview cache are independent of geometry, decoded source frames and temporary buffers. Keep one worker open. No trial image sequences are saved.
