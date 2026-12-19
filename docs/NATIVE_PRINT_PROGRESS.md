# Read-only native layer progress

Server 0.1.19 adds `printer_progress_details`. It takes no arguments and returns
the native PRINT layer marker and total, first-layer marker, exact native job
identity, phase, timing, timestamp and optional reported XYZ. It uses the existing
private pinned SSH transport to call the printer's read-only D-Bus metadata
method and bounded local HTTP GETs. No printer daemon, firmware edit, MQTT
subscription, acknowledgement or motion command is involved. This endpoint
does not require a Cura plugin update/restart; reconnect the MCP client after
updating the server/helper files.

The optional transport configuration is described in
[extended controls](ULTITUNER_AND_AUDIO.md). Do not expose SSH credentials or the
internal D-Bus interface on an unauthenticated network listener.

Important result fields:

| Field | Meaning |
|---|---|
| `available` | Sampling succeeded and did not cross a job change. |
| `job_uuid`, `job_name`, `job_state` | Native printer job identity and phase, not cluster queue UUID. |
| `checked_at` | UTC sample timestamp. |
| `layer_values_available` | Native layer/first/total values are initialized, consistent and bound to the current job. |
| `layer_nr`, `first_layer`, `layer_total` | Raw firmware markers/count; preserve negative raft-layer context. |
| `cura_preview_layer` | Direct preview index only for verified ordinary first-layer-zero jobs; otherwise null. |
| `layer_number_display` | One-based human label for the ordinary zero-based case. Do not pass it to `cura_navigate`. |
| `time_elapsed`, `time_remaining`, `time_total` | Native timing in seconds; estimates, not deadlines. |
| `progress` | Time-based fraction, not layer fraction. |
| `reported_position_mm` | Optional reported printer XYZ, not Cura Y-up coordinates or independent mechanical feedback. |

The helper samples the native job before and after metadata/position reads and
requires matching job UUIDs, including the metadata's job UUID. A replaced job,
missing metadata or invalid layer never yields a guessed preview index. Idle,
transport failure and uninitialized/unknown values are explicit and do not mean
the printer failed. Each request has bounded response sizes/timeouts and ends
its SSH connection. No repeated polling is activated by installing this tool.
Rounded progress can reach 1 while the job still reports `printing`; use the
job phase to distinguish completion/cleanup rather than interpreting 100% alone
as finished or authorizing a bed-clear acknowledgement.

Use the [inspection skill](../skills/cura-print-monitor/SKILL.md) to verify the
matching saved project/toolpath, check the slice marker, select the preview
layer, capture the Cura layer view and camera stills, then recheck job identity.
Do not estimate layer as percentage times layer count. Allow parser/buffer lag
and stage movement during sequential snapshots; do not halt the print to align
images. A final layer retained in cleanup is not evidence of ongoing extrusion.

Live read verification on S5 R1 firmware 9.0.3.0 returned a consistent current
job, raw layer 519, total 537, display layer 520 and reported Z 41.72 mm. These
were values at the check, not current-status promises. Source and live reads
show the layer comes from parsed/queued comments rather than a physical-motion
completion signal. See [firmware findings](S5_PRINT_PROGRESS_RESEARCH.md).
