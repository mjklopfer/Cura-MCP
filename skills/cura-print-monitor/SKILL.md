---
name: cura-print-monitor
description: Assess a requested S5 print visually using existing Cura MCP camera snapshots, job status and sliced-model references. Use for an operator-requested print check or enabled monitoring session, including single-camera operation and recovery from a shifted camera.
---

# Cura print monitoring

Orchestrate existing MCP routines and the host assistant's image understanding.
This is a skill, not a separate application, printer service or vision daemon.
Its instructions do not establish a validated automatic failure detector.

## Choose the requested mode

- **On demand:** answer a user query with a fresh bounded status/snapshot check,
  or identify unavailable sources and the age of the last good evidence.
- **Timed checks:** invoke this workflow at an explicitly configured interval
  or print milestone, retaining job-bound observations between invocations.
- **Progress watch:** compare observations over a meaningful interval to flag
  a suspected build stall, missing deposition or loss of expected motion. Keep
  responding to user queries using the same evidence history.

Use existing host automation only when the user actually requests timed or
unattended operation. This skill does not create its own background process or
claim to keep running after the host stops invoking it. Record mode, interval,
scope and stopping condition; do not silently enable monitoring of future jobs.

## Start from the actual job

- Discover the available Cura MCP tools and verify the connected Cura version.
  Use `printer_print_status` or `printer_status` for the active printer job;
  `cura_status` alone does not establish what the physical printer is printing.
- Bind observations to job identity, time, phase and, when accessible, the exact
  exported toolpath hash. Do not assume Cura's current workspace still matches
  the running job. If it differs, obtain the matching saved project/toolpath
  without replacing the user's workspace just to make a comparison.
- Establish expected objects, support, brim/raft and prime tower from that job's
  project/toolpath. A tower is expected only when actually sliced. Keep reported
  materials, operator-confirmed colors and camera-observed colors distinct.
- Use `printer_progress_details` when available for native `layer_nr`,
  `layer_total`, `first_layer`, job identity, timing and reported XYZ. It uses
  the optional existing pinned SSH transport, not a new firmware endpoint.
  Retain the sample timestamp and exact job identity; layer is parser/queue
  progress, not guaranteed physical execution. Cross-check reported Z and the
  exact file's `;TIME_ELAPSED:` table when useful. If this source is unavailable,
  continue with REST progress/cameras and label layer unknown rather than
  treating it as a printer failure. Percentage is not a linear layer index.

## Select the matching Cura layer for camera comparison

1. Read `printer_progress_details`. Require `available` and
   `layer_values_available`; retain native job UUID/name and `checked_at`.
   Verify Cura's loaded project/toolpath belongs to that job using the retained
   upload receipt/toolpath hash and `cura_inspect`. Do not overwrite/reload a
   different user workspace merely to make a comparison without authorization.
2. For ordinary zero-based jobs use `cura_preview_layer` directly, not the
   one-based `layer_number_display`. Read `cura_layers` around that marker to
   verify it is present in the matching slice. If the returned preview mapping
   is null (for example negative raft markers), establish the raw-marker to
   preview-index mapping from the slice; do not clamp to zero or guess.
3. Call `cura_navigate` with `view: preview`, `layer: cura_preview_layer`,
   `minimum_layer: 0`, then `cura_screenshot` to capture the expected build so far,
   including generated support. Prefer `cura_render_snapshot` with
   `representation: sliced_toolpath`, the same native layer marker and a rough
   camera-matched pose when server 0.1.20/plugin 0.1.17 is available. It includes
   support/interface, adhesion, infill and tower paths regardless of GUI filters.
   Retain its slice hash and verify final-job equivalence; export post-processing
   can change paths. If unavailable, use the native Preview screenshot.
   Verify that support/interface, adhesion and any
   prime-tower paths are visible in the preview, not hidden by its line-type
   filters; otherwise label the reference incomplete. When supports surround a
   part, use this sliced reference as the primary expected silhouette. Occluded
   model surfaces remain unassessable, not failed. A bare-model render cannot
   establish missing/extra material in regions occupied by expected support.
   This changes only display state, not the model
   or physical printer. Record the selected marker and capture time.
4. Capture the available printer-camera stills in the same short observation
   window. Recheck native progress afterward; discard a comparison if the job
   changed. Label any layer advancement during capture and allow a small nearby
   layer range when queue lag/occlusion makes the comparison ambiguous. Do not
   pause the printer to synchronize snapshots.
5. Compare visible geometry and growth at this stage, with head occlusion and
   approximate viewpoint accounted for. Cura line-type/display colors are not
   physical filament colors. In server 0.1.21/plugin 0.1.18 use sliced
   `color_scheme: extruder` with an operator-confirmed intended `extruder_colors`
   palette to compare color regions; record zero-based tool-to-position mapping.
   Use `uniform` for a single-tone shape comparison, or `feature_type` to identify
   supports. None of these verifies physically loaded filament; allow lighting/
   white-balance differences, and do not infer same-tool manual color swaps.
   `cura_render_snapshot` is useful for a model's
   matched viewing angle; model_geometry alone cannot replace a sliced reference.

When no verified layer mapping or matching slice is available, report that
limitation and perform only the checks supported by available evidence. Label
finished/cleanup-phase references as the last reported build stage, not evidence
that extrusion is currently occurring.

## Capture references and observations

- When the user enables this workflow at run start, capture a baseline from
  each useful available camera before deposition when possible. At a later
  invocation, label the baseline with its actual mid-print phase; do not call
  it an empty bed. Keep the original references throughout the job.
- Use `printer_camera_snapshot` for one view or `printer_camera_snapshots` for
  selected views. Inventory endpoints with `printer_camera_inventory` when
  needed. Camera 0 is the intended built-in feed in this project's fixed mapping;
  verify available identities rather than assuming every S5 uses that mapping.
- One useful camera is sufficient to attempt an assessment. Add a second only
  when it meaningfully shows the object or areas hidden from the first. A missing
  or irrelevant second view must not disable the single-camera workflow.
- Collect a short sequence during normal head movement to distinguish the head
  from deposited material. Never jog, pause, restart or resend an active print
  merely to obtain different head positions. Account for bed movement as well.
- Reuse `cura_snapshot` for a model reference and `cura_navigate` preview plus
  `cura_screenshot` for sliced-layer references when the workspace matches and
  navigation is within scope. A Cura snapshot is not a physical-bed image.
  Label full-model versus current-stage references; early layers should not
  resemble a completed object. Do not derive layer number linearly from time
  percentage or pretend that these tools provide calibrated camera projections.
- When the connected server/plugin supports `cura_render_snapshot`, use its
  virtual camera target/angle/distance/zoom to obtain view-matched model references.
  Server 0.1.20 with companion plugin 0.1.17 supports both `model_geometry` and
  `sliced_toolpath`; verify installed availability, not just repository version.
  Select sliced_toolpath for the actual planned build through the verified layer,
  including supports/interfaces, adhesion, infill and towers. A missing/stale
  slice is an unavailable reference, never permission to silently substitute a
  bare model. Neither mode estimates camera calibration.
  For gross build checks, start with a rough visually estimated azimuth,
  elevation, roll and scale from bed orientation and visible printer landmarks;
  high-precision calibration is not a prerequisite. Adjust the virtual viewpoint
  to make silhouette, placement and visible construction comparable, optionally
  checking a few nearby views when the angle is uncertain. Label this alignment
  approximate and use it for gross shape/progress assessment, not measurement
  or confident conclusions about small discrepancies. Account for expected
  partial build height and occlusion; a full-model render alone is insufficient
  to label an unfinished print defective. Exact calibration remains optional
  future work for more demanding comparisons.
  `cura_snapshot` remains fixed isometric, not a camera-pose endpoint. Never rotate the actual Cura object to
  imitate the camera angle. Reuse per-camera registration when valid, accounting
  for the S5 bed's changing vertical position and the object's saved transform.
- Save images/receipts to the authorized workspace when persistence is requested
  and supported. Record camera, timestamp, job/phase, reference source and capture
  failures. Images from multiple camera calls are sequential, not synchronized.
- Use short, bounded still requests, normally one per useful camera per check.
  Finish reading or cancel the response promptly. Do not open persistent
  MJPEG/video/audio transfers for routine monitoring. A brief extra
  pair for occlusion recovery is different from continuous capture; keep its
  size and frequency bounded and reduce the sampling rate if capture is slow.

## Optional short audio checks

Treat audio as **unavailable by default**. The base S5 does not provide this
project's added microphone endpoint. A webcam video feed, a second camera or
an advertised MCP audio tool does not establish microphone capability. Require
an identified microphone-equipped webcam and a verified, available capture
integration before offering audio as usable. Do not assume camera 0 has audio
or automatically install/enable an endpoint to make monitoring work. Without
that optional capability, skip audio and continue normal visual monitoring.

Audio is separately opt-in; enabling visual monitoring does not enable the mic.
Before the first requested audio burst, disclose: **The microphone records actual
audio and may capture nearby speech and other ambient sound, not just printer
motion.** Obtain authorization for the capture scope and any retention/sharing.
This skill's availability does not authorize recording or cloud audio upload.

Reuse `printer_microphone_status` to inspect availability without opening the
microphone, and `printer_audio_capture` for a brief bounded sample when enabled.
Prefer a few seconds, within the tool's supported duration, at selected normal
motions; do not leave an audio stream open or create a parallel recorder. Record
source, timestamp, duration and job/phase. Missing audio must not disable visual
checks. Capture completion/disconnect should release this listener; another
independently active listener may still keep the microphone source open.

Before using audio as monitoring evidence, apply this readiness gate:

1. Check the microphone status endpoint with a bounded request. Verify the
   identified webcam/source and supported capture integration, not just HTTP
   success or a listed MCP tool. An on-demand source may legitimately be idle
   before capture; `not recording` alone is not a failed microphone.
2. Once recording is authorized, request a short test burst during known normal
   printer activity. Check that it contains a complete supported audio payload,
   rather than an empty response, stalled connection or malformed data.
3. For a saved MCP WAV, run `python scripts/check_audio_sample.py <sample.wav>`
   from this skill folder. This offline helper never opens a microphone or
   network endpoint. It checks completeness, format, DC-adjusted signal energy
   and clipping. Exit 0 means signal is present for review; exit 2 excludes it.
   Its default quiet threshold is a conservative configurable check, not a
   calibrated motion detector or proof that a microphone is broken.
4. If the endpoint fails, data is absent/invalid, or the sample is silent,
   effectively stuck or badly clipped, mark audio unavailable/unverified and
   leave it out of inference. Continue visual monitoring. Report the source,
   last check and reason; a quiet printer is not a print failure.
5. Do not repeatedly record unusable audio. Wait for a reported source/access/
   gain correction or recovery indication; recheck bounded endpoint status and,
   within the authorized scope, a fresh test sample. Resume audio assessment
   only after the check passes. Do not silently alter services, gain or device
   permissions to obtain a signal.

A passing sample can still be ambient noise or speech. Correlating it with
printer motion remains a separate evidentiary step, not a property of the gate.

Correlate motion-like sounds or spectral changes with camera observations and
the expected job stage. Fans, feeders, resonance and ambient noise overlap;
silence alone does not prove a stopped head and motor sound does not prove
successful movement or extrusion. Do not jog the head to elicit a sound during
an active print. Use a known comparison recording only when its source and
operating context are appropriate; automatic motion-signature recognition is
not validated. If synchronized evidence is explicitly requested, the existing
`printer_av_capture` is separate and only approximately aligned, not hardware
synchronized.

For experimental acoustic correlation, associate short bursts with observed
head position, approximate head-to-microphone geometry, direction/speed when
known, and identifiable job actions such as travel, extrusion or priming.
Preserve source/gain/automatic-gain information when available. Compare like
conditions; amplitude or spectrum alone is not a reliable distance measurement.
A moved webcam/microphone invalidates its positional sound reference until
re-established. Correlation and motion classification remain unvalidated.

## Handle missing cameras and printer connectivity

Maintain independent camera availability, printer-link availability and print
assessment. A failed request establishes unavailable evidence, not a stopped or
failed print. An S5 can continue an already-started local print without the
monitor's network connection. Never resend/start/restart/resume a job to recover
monitoring, and never report last-known status as fresh.

Retain the last successful evidence and its timestamp. Continue using a working
camera when the other fails; if printer status alone is offline, camera images
may still support limited visual observations but not verified current job/layer.
If all sources fail, report `connection_unavailable` and print outcome `unknown`.

Retry unavailable sources on later invocations with bounded timeouts and backoff,
not tight loops. An example policy is one attempt at 15, 30 and 60 seconds, then
no more often than every few minutes while the requested watch remains active;
adapt it to the configured check interval. Do not delay a working camera behind
repeated failures from another. On reconnection, verify job identity and phase,
check whether a view changed, and resume evidence collection without assuming
continuous progress during the missing interval.

## Assess visibility, movement and print evidence separately

Use stable printer features and temporal context to interpret differing camera
positions/orientations. Identify the head, rods and known hardware before judging
new material. Compare visible growth and gross shape against expected stage,
not raw pixel differences. Use approximate color judgments with lighting and
white-balance uncertainty; images do not prove polymer type or dimensional fit.

If a camera shifts, retain its original baseline and mark `view_changed`.
Attempt best-effort realignment from stable landmarks and overlapping content;
record a revised view reference without declaring the current print known-good.
Reduce confidence while `realigning`. Continue with the other useful camera or
usable partial evidence if recovery fails; mark that view `degraded` or
`unavailable`. Never interpret a camera bump, darkness, or an occluded object
alone as a print failure. Arbitrary views without overlap may be unrecoverable.

Assess expected object/support/tower presence, plausible growth, intended color,
and visible gross defects separately. Do not equate the printer's `printing`
state with observed extrusion or successful adhesion. Return insufficient
visibility when the available evidence cannot support a conclusion.

In progress-watch mode, use expected toolpath stage and multiple usable samples
before flagging a stall. Lack of visible growth may reflect a tiny layer change,
occlusion, an expected pause or a region outside the view. Still images also
cannot prove motion stopped: repeated head positions may be sampling aliasing
or an unchanged/stale frame. Cross-check fresh captures and available status or
motion/progress evidence. A suspected filament/feed problem or motion stall is
a hypothesis with supporting observations, not a diagnosis from network loss.

## Report and stop within scope

Give the job/phase, camera health, observations, uncertainty and linked evidence.
Distinguish visible, inferred and unknown findings. For a one-time check, finish
after that check. For a requested sequence, use a bounded sampling interval and
stopping condition; stop/rebind if job identity changes. Skill availability does
not silently enable ongoing captures or unattended monitoring between turns.

This workflow is advisory. Do not pause/abort a print, clear a bed message,
accept a substitution or change settings based solely on a visual assessment.
Those actions require their own user authorization and existing MCP guards;
camera health degradation alone is not a reason to intervene. Do not bypass
tokens or infer physical bed clearance from a partially visible plate.

Cross-unit S5 portability is an objective. Per-run references and discovered
capabilities accommodate differences, but broad S5 compatibility, automatic
registration, head segmentation and failure-detection accuracy need validation.
