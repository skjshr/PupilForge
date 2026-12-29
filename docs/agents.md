# Use from Codex or Claude Code

The stdio server works with the same Python environment as the CLI. Run `pupilforge doctor` first. The two CPU examples use the simple procedural track. For the expressway, use the flags under **Use the 3D expressway** below. Use an absolute path to the installed executable. The examples below use the local checkout entry point instead, with an absolute Python path. Replace both paths. Put global flags before `serve`.

### Codex

Use this entry in your Codex MCP config (TOML).

```toml
[mcp_servers.pupilforge]
command = "/absolute/path/to/python"
args = ["-B", "/absolute/path/to/PupilForge/run.py", "--backend", "cpu", "serve"]
tool_timeout_sec = 180
```

### Claude Code

Use a local MCP config file with this entry.

```json
{
  "mcpServers": {
    "pupilforge": {
      "command": "/absolute/path/to/python",
      "args": ["-B", "/absolute/path/to/PupilForge/run.py", "--backend", "cpu", "serve"]
    }
  }
}
```

For example, start Claude Code with `claude --mcp-config /absolute/path/to/mcp.json`. Use forward slashes for Windows paths, including the drive letter. Approve only the tools you intend to run.

For both clients, **export is off by default**. To enable it, append `"--output-dir", "/absolute/path/to/takes"` to the args array after `"serve"`. Choose a dedicated trusted directory. Set `"--plate", "/absolute/path/to/street.mp4"` before `"serve"` for another scene. For the earlier footage demo, add `"--dashcam"` before `"serve"`.

### Use the 3D expressway

On a supported Windows RX 9070 XT with ROCm 7, replace `"--backend", "cpu", "serve"` with `"--backend", "hip", "--city", "clear", "serve"`. This shows the 3D road and vehicles through clear glass. Choose `"wet"` for moving wipers and refractive droplets. Set the client timeout above 300 seconds, for example `tool_timeout_sec = 360` in Codex. For CPU geometry use [the native build](native.md) and `--backend native --city clear`. A full CPU export can exceed the worker timeout. Use short previews in MCP and the CLI for long takes. Neither city mode substitutes the demo clip.

For Japanese lettering install the optional `signs` extra with `python -m pip install ".[signs]"` from the checkout and use local Japanese fonts. The fallback uses English lettering. The [standalone geometry inspection script](city.md) runs from a source checkout. Both CLI and MCP work from the installed package using `python -B -m pupilforge` in place of `python -B /absolute/path/to/PupilForge/run.py`.

### Give the agent a review task

> Call preview with frames [9, 32, 58] in the city or [5, 13, 21] on the short track and hold true. Read the JPEG. Is the vehicle silhouette still legible? Call optimize with count 512, focus road and the preview revision. Check the lower row against the upper row for lost reflections and clipping. Call preview again with compare true, the original frames, the returned options as values and the same revision. If the result is worse, keep the earlier values. Tell me which frame drove your choice. If export is enabled and requested, pass the reviewed values and revision to export at height 640 first.

- `preview` accepts 1–6 frames numbered 1–72 in the 3D city and 1–24 in the other scenes, quality `fast` or `full`, optional crop [x,y,width,height] at 1080 × 1920. A comparison requires an identical layout. Only one baseline is held.
- `optimize` accepts count 64–4096 and focus `glass`, `road` or `balanced`. Read `status`, `checks` and `full`. With `scout: true` you only get an unverified proposal. The CLI rejects scout reports for export. Manual values can always be supplied separately.
- `export` starts at frame 1 and defaults to the full take, 72 frames in the city and 24 elsewhere. Supply a smaller positive `frames` value for a short test. Heights are 640, 1280 and 1920. The worker streams frames into a temporary folder inside the output directory, checks the decoded frame count, size and rate, then publishes a unique filename on the same volume. Check the reported SHA-256. A hard interruption can leave a hidden `.pupilforge-*` folder. Use a local filesystem with hard-link support on Linux or macOS.
- `values` contains any of film, sparkle, reflection, density and road (0–3, default 1) and ev (−2 to 3, default 0). Road affects the test track and 3D asphalt and stays fixed during optimization. The 3D clear view ignores windshield controls. Pass the complete chosen options to reproduce a take.
- A revision identifies the renderer sources, backend and decoded input. It is a consistency check, not authentication. Restart after changing code or footage.

### Boundaries

The local MCP worker receives a closed set of numeric controls, no paths or code. Host command, SDK, input media, FFmpeg and destination must be trusted. Never run unreviewed projects or feed unknown media to native codecs. The worker isolates native crashes. It provides no security sandbox. Requests run serially with a 64 KiB line limit. The worker deadline is 300 seconds for the 3D city and 150 seconds elsewhere. On worker loss, repeat the held preview. Limit exports in your client to avoid filling the disk. A connected model provider may receive images and reports from your client. Use only media you may share.

Codex CLI was exercised through preview, optimize and a short MP4 export. Claude Code configuration is supplied for testing. Its signed-in end-to-end run is still unverified.
