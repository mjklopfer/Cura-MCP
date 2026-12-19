# Optional extended S5 controls and audio

Server 0.1.14 exposes seven additional tools. They are available after reconnecting
or restarting the MCP server. Merely installing this bridge does not deploy a
printer service or change firmware, material, temperatures, motion or networking.

Server 0.1.17 adds dedicated [prompt readback/acknowledgement tools](PRINTER_ACKNOWLEDGEMENTS.md).
The existing `clear_bed` action is retained and now checks the exact native
cleanup waiting step. It acknowledges an already cleared bed; it does not
physically remove anything and may release the next queued job. Third-party
confirmation UI and policy recommendations are documented in
[application control guidance](APPLICATION_CONTROL_GUIDANCE.md).

## Dependencies and private configuration

The Node server remains dependency-free. SSH features additionally need a Python
runtime and a private module exporting `printer_connection(host)` as a context
manager yielding a Paramiko-compatible client. It must verify a pinned host key
and obtain credentials securely. Never embed a default password or accept unknown
host keys. Install Paramiko separately if your transport uses it.

Server/helper 0.1.16 discovers `ultituner-mcp.json` in the user's Cura configuration
directory on all desktop platforms:

| Platform | Default location, relative to home unless stated otherwise |
|---|---|
| Windows | `%APPDATA%/cura/5.14/ultituner-mcp.json`; home `AppData/Roaming` if APPDATA is unset |
| macOS | `Library/Application Support/cura/5.14/ultituner-mcp.json` |
| Linux | `$XDG_CONFIG_HOME/cura/5.14/ultituner-mcp.json`; home `.config` if XDG_CONFIG_HOME is unset or relative |

`CURA_ULTITUNER_CONFIG` overrides discovery with an existing absolute filename;
an invalid explicit selection fails without searching elsewhere. Otherwise an
explicit `CURA_MCP_BRIDGE_CONNECTION_PATH` selects the adjacent configuration
file. Without those path overrides, `CURA_MCP_CURA_VERSION` selects a single
profile; if unset, lookup checks 5.14 then 5.13. The helper never searches the
project's working directory or creates a private transport configuration.

The file contains absolute local paths (replace these placeholders):

```json
{
  "transport_module": "<private pinned SSH transport Python file>",
  "capture_script": "<optional combined AV helper Python file>",
  "capture_root": "<private output directory>"
}
```

The transport module is user-supplied; no credentials or environment-specific
configuration are shipped. The optional AV helper must expose
`record(output_directory, duration_seconds, sample_rate, mode)` and honor the
configured pinned transport. Raw WAV/JPEGs and optional MP4 outputs remain local.
The included `remote_capture.py` is the printer-side framed capture component,
not a complete local AV orchestrator. Without your local orchestrator configured,
`printer_av_capture` reports a configuration error rather than inventing results.

## Operation behavior

- `ultituner_catalog`: no SSH, lists upstream attribution and supported families.
- `ultituner_inspect`: reads firmware layout, leveling, cooldown, SSH startup,
  webcam rules, and current printer/job state through the private transport.
- `confirm_ultituner_operation`: validates exact action/values and idle state,
  returning a one-use five-minute token bound to the firmware/file fingerprint.
- `ultituner_operation`: rechecks state immediately before writing, saves original
  bytes/modes in `/root/ultituner-mcp-backups`, and performs only the allowlisted action.
- `printer_microphone_status`: reads same-origin `/microphone/status`, no capture.
- `printer_audio_capture`: 1–30 seconds, inline finite WAV from shared HTTP PCM.
- `printer_av_capture`: separate 1–60 second local combined capture action.

Temperature/cooldown edits can allow release while the bed is hot. Bed-clear may
release the next queued job; it requires cleanup state and `bed_is_clear: true`.
No setting edit implicitly restarts or reboots. Restart/reboot are distinct,
explicit operations requiring idle. Firmware patterns not recognized are rejected.
These are supported patterns and command semantics, not blanket compatibility
claims for every S-series printer or firmware revision.

## Media and runtime limits

The optional service uses exactly C310 USB identity 046d:081b; absent or ambiguous
hardware fails rather than silently selecting another microphone. First listener
opens capture and last disconnect closes it; client queues and browser buffering
are bounded. PCM is mono signed 16-bit little-endian at 48 kHz. Streaming WAV has
an unknown-length header; finite MCP audio capture creates a proper bounded WAV.
The listening browser may discard stale audio to return near live; combined AV
recording is a separate action and does not use that listening buffer.

Initial PCM lifecycle/browser tests and offline tests passed. The later browser
buffering revision still needs an extended live test, and the newly shared AV
path needs a live smoke test. Timestamp alignment is approximate. Final tested
mixer value was 15/16 (+28.5 dB), enabled/unmuted; reboot persistence is unverified.

Do not add CPUQuota or CPUAccounting to these services on the tested legacy S5 R1
kernel. CPU controller activation caused the vendor SCHED_RR service to fail at
SETSCHEDULER; removing the quota and rebooting restored normal startup. Preserve
the vendor scheduling policy. See the [updated camera field notes](field-notes/S5_R1_USB_CAMERAS.md).

## Attribution

Based on command semantics in [UltiTuner](https://github.com/SmithyAT/UltiTuner),
Copyright (c) 2022 Christian Schmied, MIT. Full license:
[UltiTuner-LICENSE](../THIRD_PARTY_NOTICES/UltiTuner-LICENSE).

## Confirmed native project loading

Plugin 0.1.14 supports the earlier persistent-dialog reader and Cura 5.14's
lazy dialog-factory reader. It scopes the explicit project-import policy to
one read job, preserves native parsing, checks the active printer definition,
rejects selective UCP import and unavailable target machines, and restores the
original hook on success or failure. Missing packages are not automatically
installed. Model insertion must finish before the operation reports complete.
This does not authorize a physical print.
