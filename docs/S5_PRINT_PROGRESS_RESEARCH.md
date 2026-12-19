# S5 print progress and layer references

Read-only inspection of S5 R1 firmware 9.0.3.0, December 18, 2026. Native source
and a running job were inspected over existing authenticated SSH. No firmware,
feature flags, services, network settings or printer motion were changed.

## Confirmed sources

| Source | Values / meaning | Validation |
|---|---|---|
| Public `/api/v1/print_job` | Elapsed time, adjusted total time, progress and job state | Live reads and `interface/http/um3server.py` |
| Public head-position GET | Reported X/Y/Z, useful for approximate layer-height cross-check | Live read; not an independent mechanical-motion measurement |
| Internal printer D-Bus `getProcedureMetaData("PRINT")` | `layer_nr`, `layer_total`, `first_layer`, `active_step`, progress and remaining/elapsed/total time | Live read confirmed these fields |
| Management console percentage | Rounded elapsed/total time multiplied by 100, capped at 100 | Located `getPrintProgress` in the installed frontend bundle |
| Original source file line numbers | Preserved while queueing parsed G-code and in internal telemetry structures | Source verified, not exposed as a tested public current-line endpoint |

The public `/print_job/gcode` endpoint downloads the job file; it does not return
the current execution line. The inspected public API schema has no current-layer
or current-line property, although internal D-Bus metadata does contain layer.
The ordinary MCP REST progress tool does not include the D-Bus layer fields.
Server 0.1.19 adds the separate bounded read-only
[`printer_progress_details` adapter](NATIVE_PRINT_PROGRESS.md), live-verified
against a running job and used to select a matching Cura preview layer.

## Native layer metadata

Service `nl.ultimaker.printer`, object `/nl/ultimaker/printer`, interface
`nl.ultimaker`, read-only method `getProcedureMetaData("PRINT")` returned the
following sanitized fields during a print:

```json
{
  "active_step": "PRINTING",
  "first_layer": 0,
  "layer_nr": 502,
  "layer_total": 537,
  "progress": 0.93,
  "time_elapsed": 7063,
  "time_remaining": 569,
  "time_total": 7631
}
```

`printer/fileHandlers/charonFileHandler.py` parses the `;LAYER:` marker directly
into its active-layer variable and `;LAYER_COUNT:` into total count. The layer
signal feeds `PrintProcedureMetadataHelper.update_layer_count`, which stores
these values in the PRINT metadata. For this ordinary no-raft job, layer 502 is
the zero-based marker, meaning the 503rd layer out of 537. For other jobs retain
the exact marker/first-layer context, including negative raft layers.

Comments are processed while reading/queueing the file. This is a useful native
layer reference, not a guaranteed instantaneous physical execution position.
Commands can be buffered, a Z hop can affect position, and an occluded or failed
extrusion can still have advancing controller state. Record timestamps, bind
the exact job and cross-check layer with reported Z and visible construction.

## Percentage and remaining time

`printer/fileHandlers/timeEstimators/timeEstimator.py` reads Cura's
`;TIME_ELAPSED:` comments and adjusts the total estimate using observed timing
at those markers. Progress is elapsed/adjusted-total, clamped to 0–1. Remaining
is adjusted-total minus elapsed, bounded at zero. PRINT metadata rounds progress
to two decimals. The web console independently rounds elapsed/total to a whole
percent for its progress bar. Neither percentage is a layer count or proof that
filament is being deposited. Do not multiply percentage by total layer count.

For a rough fallback, map elapsed time into the exact job's per-layer
`;TIME_ELAPSED:` table, allowing for pauses, timing correction and buffer lag.
One live cross-check at Z 26.12 mm and elapsed 4651 seconds mapped both the Z
position and slicer timing to zero-based layer 323 in the exported toolpath.
That agreement is an example, not a general accuracy guarantee.

## Line numbers and optional telemetry

The file handler enumerates original toolpath lines and passes their numbers
through G-code queueing. The Marlin transport keeps protocol sequence numbers
separate from associated source-file line numbers. Internal PPR telemetry
structures include `line_number`, `timestamp` and `is_extruding`; publishing is
conditional on firmware feature flags.

A bounded subscribe-only attempt to the two known PPR temperature topics at the
printer's loopback MQTT broker was refused. No broker was enabled and no settings
were changed. Therefore the code's line-number fields are not claimed as a live
available endpoint on this unit. Prefer the confirmed D-Bus layer metadata for
near-term visual alignment; avoid enabling additional telemetry during a print.

## Monitoring integration direction

Prefer native layer marker + total + first-layer context + job identity + sample
time when available through a supported read-only integration. Select the
matching sliced-layer preview without modifying/re-slicing the running job.
Use reported Z and per-layer timing as cross-checks/fallbacks and compare a small
nearby range if sources disagree. Then use approximate camera matching and
actual views to assess shape and growth. Loss of telemetry or advancing timing
alone must not create a confident print-failure or success verdict.

The first broad frontend inspection exceeded its read timeout; follow-up work
used bounded source reads and an HTTP range request. No inspection helper was
left running on the printer. Firmware source is not copied into this repository;
this note records findings and interfaces, not vendor implementation files.
