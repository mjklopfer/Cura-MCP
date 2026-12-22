# Optional visual print monitoring skill

The [print monitoring skill](../skills/cura-print-monitor/SKILL.md) lets an
assistant inspect a running job using snapshots from one or more cameras,
[native layer progress](NATIVE_PRINT_PROGRESS.md) and [Cura reference views](RENDER_SNAPSHOTS.md).
A second viewpoint can help when the print head obscures the part.

Autonomous evaluation of print progress from visual or acoustic signals is a
research goal. The current workflow is advisory. It cannot reliably diagnose
a failed print or authorize intervention. Audio is off by default. Optional
[audio capture](ULTITUNER_AND_AUDIO.md) requires a compatible microphone,
a configured endpoint and explicit consent because it may record nearby speech.

## Invocation modes and low-bandwidth operation

The same skill supports a user-requested check, scheduled checks, and an opt-in
progress-watch mode. A host scheduler can invoke the skill at configured times
or milestones and retain the job-bound evidence history. A skill is not itself
an always-running process: unattended operation requires explicitly configured
host scheduling, and is not enabled by adding the skill to the repository.

During progress watch, compare expected versus observed construction over time
and flag suspected lack of growth/deposition or stopped motion. Account for
planned pauses, small layer changes, occlusion and stale/aliased images. A few
similar snapshots do not establish a motion or filament failure. Report the
evidence and confidence and remain available for on-demand queries.

Use individual short still-image requests, normally one per useful camera per
check. Each request has a size limit and timeout and completes or cancels its
response promptly. Do not use persistent video/audio streams for this workflow.
Capture rate, optional short retry pairs and retained evidence are configurable;
reduce frequency when transfers are slow rather than accumulating requests.

Track printer connectivity, each camera's health and the print assessment
separately. The printer may continue autonomously when the controlling computer
cannot reach it. Network loss alone means the current state is unknown, not
that printing stopped, and must never trigger duplicate upload or job restart.
Keep last-good timestamps; stale values must remain visibly labeled as stale.

Retry failed sources later with bounded attempts/backoff while the requested
watch remains active. Use a working camera independently; on reconnection verify
the exact job and phase and re-establish any changed view. Missing intervals
remain gaps in evidence, not assumed failures or assumed success. If all sources
are unavailable, report lost monitoring and an unknown print outcome. No printer
intervention is authorized solely by a camera or network outage.

## Intended checks

Use the available printer camera views at selected print stages to assess whether the
expected structures are appearing and growing: the object itself, support
structures and a prime tower only when that job actually includes one. Compare
the apparent colors against the intended per-extruder color assignments.
Server 0.1.21/plugin 0.1.18 can render intended per-tool colors with an explicit
operator palette, diagnostic feature colors, or one uniform tone. Use per-tool
color regions/contrast when meaningful, and uniform mode for shape when color
is unknown. Lighting/white balance and same-tool manual swaps remain limitations.
Flag gross lifting, detached parts, missing extrusion and substantial misplaced
filament when visible. Report uncertainty rather than treating poor visibility
or a failed camera as a failed print.

The current single-color sphere test expects a small cradle, a hollow spherical
shell and a brim, all in the operator-confirmed red PLA. It has **no prime
tower**. A cylinder would be an appropriate expectation for some tower designs,
not a universal requirement. G-code and Cura project data define expected
features; camera observations do not invent them.

## One-camera baseline, optional second view and S5 portability

The skill must support useful monitoring with **one camera**, normally
the stock internal S5 camera. A second camera is preferred when available but
must not be a prerequisite for starting monitoring, collecting references or
providing an assessment. Single-camera analysis combines normal head movement,
observations over time and the expected sliced geometry; it must report areas
it cannot see rather than assume they printed correctly.

The stock internal-camera layout is the starting point for a reusable S5
profile and broad deployment. Do not assume identical optics, framing, firmware
behavior or usable field of view across every S5 revision and unit without
testing. Discover available camera endpoints, record capabilities and establish
a per-run reference; prefer compatible profiles rather than hard-coded pixel
coordinates or the developer's camera mounting. Cross-unit compatibility is a
goal, not a verified universal claim.

Use a second view when it meaningfully covers the current object's footprint
and height or reveals areas hidden from the first. A connected camera pointing
elsewhere is not additional evidence. Evaluate usefulness per object/region and
stage, including visibility, blur and overlap. Complementary views can improve
coverage without requiring stereo depth reconstruction or synchronized capture.
Do not mechanically increase confidence merely because two cameras responded.

Register and assess each camera independently. If one disappears or is knocked
out of position, continue the single-camera path using the remaining useful
view and temporal history. If neither provides sufficient evidence, monitoring
can remain connected while reporting insufficient visibility; do not fabricate
a successful or failed print assessment. Baselines and head observations are
collected from all useful available cameras, not an assumed fixed pair.

## Evidence pipeline

Read-only [firmware progress research](S5_PRINT_PROGRESS_RESEARCH.md) confirmed
native PRINT metadata includes layer marker and total count. Server 0.1.19 adds
the bounded [`printer_progress_details`](NATIVE_PRINT_PROGRESS.md) adapter.
The skill uses its verified preview index to select a corresponding Cura layer
before camera comparison, allowing for parser/queue lag. Reported Z and exact-job
per-layer timing are cross-checks, not percentage-to-layer conversion.

1. Bind every session to the exact printer job and toolpath SHA-256, with its
   settings, object transforms, support/adhesion/tower paths and intended colors.
   Retain the distinction between printer-reported material and operator color.
2. Capture an operator-confirmed clear-bed baseline from each available camera.
   Collect additional head appearances/poses during normal startup and printing,
   with timestamps and phase. Do not jog an active print to create references.
3. Capture Cura's native model rendering and layer-preview reference. The whole
   model alone is insufficient: derive expected geometry up to the current
   layer from the actual sliced toolpath, including temporary support structures.
   Verify support/interface and adhesion/tower line types are visible in Preview.
   For support-heavy prints, use this as the primary silhouette reference, and
   mark model surfaces concealed by supports as unobservable. Do not use a bare-
   model outline to declare expected support material a defect. The arbitrary-
   angle offscreen endpoint offers a separate `sliced_toolpath` representation
   in server 0.1.20/plugin 0.1.17. Use its verified native layer range, slice hash
   and support/interface/adhesion/tower feature counts. Match the actual job and
   account for export post-processing. Native preview screenshots remain a fallback.
   Do not infer current layer as a linear function of elapsed-time percentage.
4. Register each camera view to the printer coordinates. A bed-plane homography
   helps locate bases but is insufficient for tall objects and occluding heads;
   a full comparison needs camera geometry or tested view-specific projections.
   Retain native reference images, camera identity and calibration version.
5. Identify/mask the print head, rods and known permanent printer features.
   Use a short time history in one-camera mode to distinguish actual growth
   from a head covering/uncovering an object; add complementary views when
   useful. If all available views are obstructed, return insufficient visibility
   rather than a confident verdict.
6. Run image/vision-model analysis on the controlling computer or another
   explicitly configured inference host through the host assistant. Keep capture load modest; avoid
   placing heavy inference on the S5's controller. Use bounded existing snapshot
   endpoints; preserve partial success when one camera is missing.
7. Return observations with linked camera images, expected-stage reference,
   visibility, timestamp, confidence and reasons. Separate shape-present,
   plausible-growth, color-match and potential-defect assessments.

Useful checkpoints include clear bed, startup/priming, first deposition, first
few layers, end of a support region, meaningful height milestones, material
changes and completion. The sampling policy is opt-in, bounded and configurable;
it should stop or rebind when the job identity changes. No persistent capture
service or automatic rescheduling is implied by an evidence capture.

## Camera position, orientation and mid-print displacement

The initial target is **rough view matching for gross build assessment**, not
high-precision camera calibration. Estimate side/azimuth, elevation, roll and
apparent scale from bed orientation and stable visible features, then adjust
the virtual camera until silhouette and placement are reasonably comparable.
A few nearby candidate views can help when the estimate is uncertain. Label
this approximate; do not infer dimensional accuracy or tiny defects from it.
Keep current build stage and head occlusion in the comparison. Precise lens/
pose calibration is optional later refinement, not a requirement for attempting
useful visual checks. The skill can instruct this process, but an automated
pose-estimation pipeline is not implemented by documenting it.

For a view-matched reference, estimate camera position/orientation relative to
known bed/printer landmarks and render the expected sliced geometry using that
virtual camera, including focal length/field of view and perspective. Bed corners
support initial planar registration; metric 3D pose additionally needs known
geometry and camera intrinsics/distortion information or a tested estimation
procedure. OpenCV's [PnP pose documentation](https://docs.opencv.org/4.13.0/d5/d1f/calib3d_solvePnP.html)
describes that distinction. Do not claim precise camera angles from an
uncalibrated rectangle alone.

A mechanically fixed camera should provide a reusable orientation/profile when
image format, crop and mounting remain unchanged. The S5 bed moves vertically,
so the camera-to-bed transform changes during the print even when camera-to-frame
pose is constant. Include current bed height and part placement/rotation in the
projection; refresh registration if the camera moves or the image format changes.
Spherical symmetry alone cannot reveal an object's rotation; use bed landmarks
and the known Cura model transform for orientation.

`cura_snapshot` calls a fixed 400 x 400 isometric snapshot; `cura_screenshot`
captures the displayed view. Server source 0.1.18 / companion plugin 0.1.16 adds
[`cura_render_snapshot`](RENDER_SNAPSHOTS.md) for an offscreen virtual camera
with target, orbit/exact position, roll, distance, projection and zoom. Server 0.1.20/plugin 0.1.17 adds the separate `sliced_toolpath` option, including
generated support and partial-stage deposition. Use it as the primary reference
for support-heavy builds, while keeping bare-model references separately. Neither
mode estimates camera calibration. Check actual
installed availability before using it. Never rotate or move the live print
model merely to obtain a reference image, since that changes the design/workspace.

Required behavior when this optional feature is enabled:

- Capture a fresh baseline from each camera at the beginning of every run,
  before deposition when possible. Bind it to the job and capture phase. If
  monitoring starts late, label the baseline as mid-print, not an empty bed.
  Do not require the user to reproduce an exact previous camera mounting pose.
- Handle different image orientations and camera positions through per-run
  registration. Use stable printer/bed landmarks, rotations, perspective and
  field-of-view estimates; distinguish bed-height changes from camera motion.
  Plane registration is useful for locating bases but does not provide reliable
  full 3D correspondence for arbitrary views or elevated parts by itself.
- Assess camera health independently from print health. Detect broad background
  shifts, rotation, blur, blocked lens, missing frames and loss of the build area.
  A moved camera is not, on its own, evidence that the object moved or failed.
- After displacement, attempt best-effort registration to stable visible printer
  features and the retained baseline. If sufficient overlap remains, continue
  with a new versioned view transform and reduced confidence while it settles.
  Re-evaluate visibility and expected-object projections for that view.
- Preserve the original baseline, displaced-view evidence and registration
  history. A new camera view is not a new known-good print: never erase a prior
  defect observation or normalize a visibly failed object into the baseline.
- When registration is unreliable, use the other camera and any useful partial
  evidence from the shifted view. Report what remains observable and what is
  degraded. If a camera points outside the printer or becomes dark, label it
  unusable instead of claiming that absent pixels prove missing extrusion.
- Do not interrupt the print or demand camera repositioning merely because
  monitoring degraded. Continue best effort and report insufficient evidence
  when necessary. Any future intervention still needs its separate opt-in
  policy and must not trigger solely on a camera-view change.

Initial camera registration must be tolerant, not an unconditional promise:
arbitrary perspectives with little overlap or an entirely hidden bed cannot
reliably recover dimensions, occlusion or object pose from one image. The UI
should distinguish `reference_ready`, `view_changed`, `realigning`, `degraded`
and `unavailable` per camera, separately from the print assessment.

Acceptance should include different initial mounts and rotations; a mid-print
camera bump; changed crop/zoom; exposure changes; head/rod occlusion; bed Z
motion; one missing camera; both cameras obstructed; and a real detached part
at the same time as a camera move. Verify that camera motion does not generate
a confident false print-failure verdict and that re-referencing does not hide
an actual print failure.
Also test a stock single-camera S5 configuration, a useful second camera, a
connected but irrelevant second view, loss of either camera, and multiple S5
units/revisions before declaring broad compatibility.

## Optional acoustic motion evidence and recording notice

Audio is **unavailable by default**, not a standard base-printer capability.
The microphone endpoints discussed here are this project's optional integration
for a microphone-equipped webcam, not endpoints supplied by an unmodified S5.
Neither successful video capture nor the presence of an MCP audio tool proves
that a usable mic/source endpoint exists on a particular printer. Discover and
verify the source capability first; only then offer separately opt-in recording.
Without it, skip audio and continue the single-/two-camera workflow. No service
installation or microphone activation is implicit in enabling the skill.

Before incorporating audio, verify both endpoint readiness and meaningful data
flow. Inspect the status without recording; after audio authorization, obtain a
brief test sample during known normal activity and verify complete format/data,
nontrivial signal and excessive clipping. The skill includes an offline
`scripts/check_audio_sample.py` helper for the existing MCP PCM16 WAV contract;
it never records or connects to the printer. Signal presence is not proof of
printer-motion content. A healthy on-demand source can be idle before a capture,
so idle status alone must not fail the readiness check.

Endpoint errors, no data, invalid payloads and unusable signal exclude audio
from the assessment until a later readiness test verifies recovery. Record why
it is excluded, continue visual monitoring and avoid repeated recording of an
unusable source. A correction/recovery can prompt a bounded status recheck and
an authorized new test burst. No automatic permissions/service/gain changes are
part of this gate. Silence may be environmental or low gain; it is not evidence
that the printer or microphone hardware failed.

Short microphone samples may complement the camera views when assessing normal
motion or a suspected stall. Reuse the existing microphone status and bounded
audio-capture endpoints; do not add a recorder service or continuous audio feed.
Select brief bursts around relevant normal motions and correlate timestamps,
job phase and images. Audio sampling is separately disabled unless the user
explicitly enables it; visual monitoring alone must not activate the microphone.

**Recording notice: this endpoint captures real microphone audio during each
requested burst. It may record nearby conversations and other ambient sound,
not only the print head or motors.** Present this notice before audio is enabled
and state the intended burst duration, sampling policy and retention/sharing.
Stop requesting samples when audio monitoring is disabled. Do not persist or
send recordings to an external analysis service without authorization. Each
bounded capture releases its listener on completion/disconnect; a separate live
listener can independently keep the shared mic source active.

`printer_microphone_status` inspects availability without opening capture.
`printer_audio_capture` supports a bounded duration; prefer a few seconds for a
motion check. `printer_av_capture` can provide separate combined evidence when
requested, but alignment is approximate rather than hardware synchronization.
Existing capture mechanics do not establish a trained motion classifier.

Fan noise, feeder activity, enclosure resonances, material and printer speed
affect the spectrum. Quiet audio cannot by itself establish that the head
stopped, and motor noise cannot prove actual travel, deposition or adhesion.
Use acoustic observations as supporting evidence with uncertainty, not as an
independent trigger for printer intervention. Test motion-signature analysis
against known normal/fault cases before claiming reliable detection.

Experimental analysis can associate spectral features and sound events with
head location, approximate distance from the webcam's microphone, movement
direction/speed and particular actions such as travel, extrusion and priming.
Use timestamped images and available motion/job evidence as context, not sound
alone to infer an action. Preserve capture source, gain/automatic-gain behavior
and printer/camera geometry when known. Reflections, enclosure transmission and
automatic gain prevent treating loudness as a simple distance sensor. Rebuild
the positional sound reference after the webcam/microphone moves. Reliable
action recognition or acoustic localization is a research goal, not an existing
validated capability of the skill.

## Visual interpretation limits

Visible color is affected by lighting, exposure and white balance; use calibrated
reference colors and a tolerance, not exact RGB equality. A camera cannot
establish polymer type, internal wall quality or dimensional perfection. Rolling
shutter, blur, reflections and transparent materials can reduce confidence.
Visible progress and the printer's reported printing state are separate evidence.

Begin with observations and user-visible warnings. Any later automatic pause or
stop policy requires separate explicit opt-in, documented thresholds, stale-data
handling and exact-job guarded controls. Never clear a material/bed warning or
accept substitution merely because a model judged a frame satisfactory. The
acknowledgement approval requirements remain in force.

## Existing pieces and remaining work

Available building blocks: bounded single/multiple camera snapshots, current
job state, Cura model/window snapshots, layer preview, saved native projects,
exported toolpaths and guarded printer control. A local sphere test has archived
two-camera startup images, phase receipts and Cura references as development
evidence. These are not a validated vision detector or a camera calibration.

Remaining: structured expected-feature manifests, reliable current-layer
alignment, per-camera projection calibration, head masks/occlusion handling,
inference adapter and credentials/configuration policy, retained evidence,
evaluation against labeled successful/failed prints, false-alarm testing and
optional UI integration. A later guarded intervention policy is separate work.
