# Contributing to PupilForge

Start from a trusted checkout. The portable renderer uses Python, NumPy and OpenCV. See the [setup](README.md#try-it), [native CPU build](docs/native.md) and [agent protocol](docs/agents.md). Prefer a small change that can be exercised on the portable path where possible.

## Reproduce the issue

Include the version or commit, operating system, backend, scene, frame numbers, input controls and one command or tool request. Include a reduced synthetic example if the original contains private footage. Remove credentials, machine paths and private media from logs. Report suspected vulnerabilities privately to the repository owner.

## Verify your change

Run `python -B -m unittest discover -s tests -v` from the checkout. Optional native tests use [`PUPILFORGE_TRACER`](docs/studio.md) for general scenes or `PUPILFORGE_NATIVE` for the cities. Set both to cover both renderers. GPU tests run only with `PUPILFORGE_TEST_HIP=1` on a supported machine. Indicate which paths were skipped.

- For renderer changes, compare the same frames, projection and sample count. Check an interval with `review` and inspect the event frames at full size.
- For agent changes, verify a fresh stdio session, a rejected request, the following valid request and read-only operation. Keep file paths under host control.
- For performance changes, include hardware, resolution, samples, cold startup and repeat timings. Separate simulation, ray tracing and encoding. Preserve comparable output.
- For new assets, include origin, redistribution terms and credits. Do not submit local builds, trial sequences, credentials or recordings you cannot redistribute.

The Linux workflow builds the source distribution and builds its wheel from that archive. It runs installed commands and the distributed tests outside the checkout. When changing package contents, check both archives. Include a concise summary, a reproduction and the verification results in the pull request.
