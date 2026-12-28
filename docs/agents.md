# Use from Codex or Claude Code

The stdio server works with the same Python environment as the CLI. Run `pupilforge doctor` first. Use an absolute path to the installed executable. The examples below use the local checkout entry point instead, with an absolute Python path. Replace both paths. Put global flags before `serve`.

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

For both clients, **export is off by default**. To enable it, append `"--output-dir", "/absolute/path/to/takes"` to the args array after `"serve"`. Choose a dedicated trusted directory. Set `"--plate", "/absolute/path/to/street.mp4"` before `"serve"` for another scene. To use a supported GPU change `"cpu"` to `"hip"`.

### Give the agent a review task

> Call preview with frames [5, 13, 21] and hold true. Read the JPEG. Is the vehicle silhouette still legible? Call optimize with count 512, focus glass and the preview revision. Check the lower row against the upper row for lost reflections and clipping. Call preview again with compare true, the original frames, the returned options as values and the same revision. If the result is worse, keep the earlier values. Tell me which frame drove your choice. If export is enabled and requested, pass the reviewed values and revision to export at height 640 first.

- `preview` accepts 1–6 frames numbered 1–24, quality `fast` or `full`, optional crop [x,y,width,height] at 1080 × 1920. A comparison requires an identical layout. Only one baseline is held.
- `optimize` accepts count 64–4096 and focus `glass`, `road` or `balanced`. Read `status`, `checks` and `full`. With `scout: true` you only get an unverified proposal. The CLI rejects scout reports for export. Manual values can always be supplied separately.
- `export` accepts 1–24 frames starting at frame 1 and height 640, 1280 or 1920. The worker writes a new UUID filename and reopens the video to count decoded frames. Check the reported SHA-256. A failed export can leave a partial file.
- `values` contains any of film, sparkle, reflection, density and road (0–3, default 1) and ev (−2 to 3, default 0). Road is intended for the procedural fixture. It stays fixed during optimization. Pass the complete chosen options to reproduce a take.
- A revision identifies the renderer sources, backend and decoded input. It is a consistency check, not authentication. Restart after changing code or footage.

### Boundaries

The local MCP worker receives a closed set of numeric controls, no paths or code. Host command, SDK, input media, FFmpeg and destination must be trusted. Never run unreviewed projects or feed unknown media to native codecs. The worker is a crash boundary, not a security sandbox. Requests run serially with a 64 KiB line limit and a 150-second worker deadline. On worker loss, repeat the held preview. Limit exports in your client to avoid filling the disk. A connected model provider may receive images and reports from your client. Use only media you may share.

Codex CLI was exercised through preview, optimize and a short MP4 export. Claude Code configuration is supplied for testing. Its signed-in end-to-end run is still unverified.
