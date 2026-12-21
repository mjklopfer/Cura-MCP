# Changelog

## 0.1.23

- XY calibration uses the S5's existing D-Bus wizard over configured,
  host-key-verified developer SSH. No firmware modification, persistent
  printer service, additional listener or printer reboot is required.
  Server 0.1.23 exposes 59 tools. The Cura companion stays at 0.1.18.

- Treat a missing print job (HTTP 404) as empty only when the printer reports idle.

- Add three guarded XY calibration tools for S5 R1. Check both materials
  independently of color, preserve the pre-start readings and prompt for
  sheet comparison after cooldown. Verify signed half-step input against
  both live axes and the saved record for the ordered core pair.
- Exercise native reads on the printer and writes with fixtures only.
  See [procedure, limitations and recovery](docs/XY_CALIBRATION.md).

## 0.1.22

- Fix false firmware rejection for S5 prompts when local REST omits a trailing
  zero. Verify the full version against the unique local cluster host before
  approval and again at execution. Missing or conflicting evidence blocks the write.
  The change is confined to the MCP host. No printer update is required.

## 0.1.21

- Add sliced-reference color schemes: feature type, per-extruder tones, or one
  uniform tone. Optional intended #RRGGBB palettes cover all deposited tools;
  metadata distinguishes supplied colors from Cura display colors and physical
  filament verification. Color choice never changes assignments or toolpaths.
- Invalidate GPU buffers on detached layer copies so custom colors cannot reuse
  the active GUI's cached colors. Leave the original layer data unchanged.
- Require plugin 0.1.18. Same-tool manual filament changes and camera lighting
  are not inferred; color matching uses regions/contrast with uncertainty.
- Live Windows Cura 5.14 two-tool checks passed: distinct red/green regions,
  palette swap, achromatic uniform rendering, incomplete palette rejection, and
  unchanged scene/configuration. Restore the original project after the fixture.

## 0.1.20

- Add `representation: sliced_toolpath` to `cura_render_snapshot`, separate from
  the existing bare-model option. Render native finished-slice deposition with
  Cura's 3D bead shader, including supports/interfaces, adhesion, infill and tower
  through an inclusive layer range, from the same arbitrary virtual camera.
- Return slice hash, plate, layer range and actual feature counts; ignore GUI
  hide-filters, reject stale/missing slices and invalid markers. Do not invent
  supports or silently fall back to model geometry. No model/view/printer edits.
- Require companion plugin 0.1.17; server retains 56 tools. References describe
  the current native slice before export post-processing, not physical behavior
  or arbitrary final G-code. Update the inspection skill to prefer sliced
  references for support-heavy builds.
- Live Windows Cura 5.14 checks passed for complete and partial-layer renders
  with support/interface/adhesion present; unsliced references were rejected.
  Other platforms and live tower/infill rendering remain unverified.

## 0.1.19

- Add read-only `printer_progress_details`: native layer/first/total markers,
  safe preview index, job identity, phase, timing, timestamp and reported XYZ.
  Reuse pinned SSH with a fixed read operation and bounded sampling; no firmware
  changes or printer/Cura restart. Reject crossed-job or invalid layer references.
- Update the print-monitoring skill to select the matching Cura slice layer,
  capture preview/camera evidence and recheck job identity. Preserve negative
  raft markers and parser/queue-lag uncertainty; unavailable is not print failure.
- Server exposes 56 tools. Companion plugin source remains 0.1.16; the separate
  arbitrary-angle renderer is now installed and live-verified on Windows Cura 5.14.
- Fix offscreen projection matrices: explicit row-major OpenGL depth translation
  and homogeneous W avoid blank perspective and tiny orthographic output. Add
  numeric clip-plane/FOV tests and validate actual live image foreground pixels.

## 0.1.18

- Add read-only `cura_render_snapshot` with offscreen orbit/exact camera
  position, reference point, roll, perspective/orthographic projection, viewing
  distance, FOV, zoom and bounded PNG resolution. Return resolved view metadata.
- Use a detached camera; leave model transforms and the active workspace view
  unchanged. Render model geometry only; generated support/toolpaths and camera
  calibration are not included. Existing fixed-isometric snapshot is unchanged.
- Companion plugin 0.1.16 includes the renderer; add its file to the portable
  installer. Server exposes 55 tools. Initial checks covered offline math, mock
  rendering and transport; installed Windows OpenGL validation completed with
  the 0.1.19 closeout. Linux/macOS renderer GUI checks remain unverified.

## 0.1.17

- Require explicit execution approval and a recorded offer of a current bed
  snapshot for both prompt acknowledgements, including legacy bed-clear.
  Offer camera tools in readback; viewing remains optional. Include Cura's
  configured material/core beside printer/job reports and invalidate prompt
  tokens when the Cura review changes. Configuration is not physical verification.

- Add read-only `printer_prompts`, exact confirmation and acknowledgement tools
  for native material warnings and bed cleanup. Bind approvals to the current
  host, job, prompt and values; recheck before a narrowly allowlisted native action.
- Expose reported, required and operator-confirmed material types. A mismatch
  is explicit and can be deliberately overridden; acknowledgement does not
  change print temperatures or profiles.
- Retain `clear_bed`, but route it through exact cleanup-step verification.
  Remove the broad abort/reprint fallback and refuse pre-print/cooldown states.
- Add read-only `cura_project_review` for current/incoming values and formulas,
  source hash, configuration revision and paginated changes before an application
  chooses whether to import project overrides.
- Document endpoint capabilities separately from third-party confirmation policy,
  including explicit no-support intent and declining support recommendations.
- Server now advertises 54 tools. Companion Cura plugin remains 0.1.15;
  reconnect clients after deployment. No printer service restart or firmware edit.

## 0.1.16

- Discover the private UltiTuner configuration in Linux XDG, macOS Application
  Support and Windows APPDATA Cura folders. An explicit config filename takes
  priority; a custom bridge connection path selects its adjacent config file.
- Honor an explicitly selected Cura version without falling back to a different
  profile. Retain 5.14-then-5.13 lookup when no profile or path override is set.
- Fail clearly for invalid explicit selections; never search project working
  directories or create/copy credentials. Add 12 discovery regression tests.
- This server/helper update requires no Cura plugin update or printer restart.

## 0.1.15

### Workflow review fixes

- **Prevent confirmations from affecting a replacement job.** The proposed pause/resume/abort shortcuts bound approval to the endpoint, payload and printer state, so a replacement job in the same printer state could receive the approved action. Confirmations now also bind the active job UUID and job state. Execution re-reads these values, rejects a changed job, and refuses a named action when no unique job ID is available. Regression tests cover replacement jobs and missing IDs.
- **Reject false slice success.** The proposed slice wait accepted a stable `Done` state even when an engine failure left no usable G-code, matching the zero-minute failure observed during testing. It now requires an available active-plate toolpath and a finite, positive duration estimate before returning `succeeded:true`. Otherwise it returns `succeeded:false` with diagnostics. A regression test covers `Done` without usable output.
- Native UFP export gets a bounded 45-second bridge deadline and 50-second client deadline. Live testing produced a valid UFP after the old six-second handler had already returned 504. Other commands retain their existing deadlines; failed exports are never automatically resent.
- Permit explicitly unauthenticated public reads when a desktop credential store is unavailable, reporting that state; writes and pairing remain blocked. Hosted POSIX HTTP tests use a loopback-only worker without credential-store access.
- Normalize the macOS temporary-folder alias in UFP tests so canonical staging paths are compared correctly.
- Isolate workflow printer-action tests from local printer configuration so they can contact only their mock endpoint.


- Report the actual Cura version and process at connection and reject unintended runtime versions before Cura commands.
- Add slice diagnostics, bounded waits, UFP export, screenshots, undo/redo and named print-job actions. Reinstall the plugin and restart Cura.

### Linux support

- Linux desktop support: XDG configuration/data folder discovery for the server
  and helper scripts, Secret Service pairing storage through libsecret, and a
  Linux walkthrough and client template.
- Let a restarted Cura rebind the loopback port on Linux/macOS (no more
  "address already in use" for a minute after a quick restart).
- Start the UltiTuner helper with `python3` outside Windows and report a missing
  private configuration instead of a bare `APPDATA` error.

## 0.1.14 — November 30, 2026

- Support Cura 5.14 lazy dialog-factory project loading without a summary UI;
  retain same-machine validation and restore per-read hooks on success/failure.
- Publish the locally installed UltiTuner-derived guarded SSH adapter and seven
  added control/audio tools, with upstream MIT attribution.
- Add optional source-only on-demand C310 PCM/WAV service, bounded browser
  jitter buffer and fixed-identity camera launcher; installation remains manual.
- Document verified dual-camera USB topology, port-move recovery, native AUTO
  networking, signal limits, microphone gain and the legacy CPUQuota failure.
- Keep recordings, credentials, operational profiles and vendor assets private.
- Clearly retain pending live AV/buffering, reboot-gain and endurance checks.

## 0.1.13

- Preserve asynchronous native project opening with explicit project/model mode
  and main-thread completion, plus updated scene/settings and camera handling.
- Companion plugin 0.1.13 introduced this project-loading path; 0.1.14 adds the
  Cura 5.14 factory compatibility fix.

## 0.1.12

- Prepare native second-camera discovery and labeled multi-camera snapshots.
- Keep working images when another feed is missing; distinguish unexposed
  camera indices from hardware enumeration or network failures.
- Allow explicitly configured same-printer snapshot-service ports, without
  opening streams or changing printer services.

## 0.1.11

- Add read-only local print progress with elapsed/remaining-time estimates.
- Return bounded webcam stills as inline MCP images with restricted snapshot
  redirects; keep runtime images and job data outside the repository.
- Runtime-only update; no Cura plugin restart required.

## 0.1.10

- Discover preinstalled cloud printer profiles independently of local HTTP
  configuration and select them through native Cura connection management.
- Add guarded connection selection without login automation or print submission.

## 0.1.9

- Add native Cura cloud destination discovery, guarded current-slice submission
  and asynchronous completion/error status with session duplicate protection.
- Re-read an optional user-local printer origin file on each HTTP operation.
- Document connector/plugin restart requirements and cloud verification limits.

## Controller draft 0.2.0

- Separate STM32 Air Manager and Material Station bench targets; suggested Nucleo boards and 3.3 V signal plan.
- Native startup identity, firmware-check/reset requirements and accessory health map.
- Generic UMB/D-Bus extension map, independent probe buses and disabled build guards.
- Physical pin assignments, real STM32 builds, startup and hardware compatibility remain unvalidated.

## 0.1.8

- Target Cura 5.14.0 and document the version-specific setup for 5.13 and 5.14.
- Add native scene editing, per-model overrides, profile management, and STL export.
- Add layer inspection, snapshots, estimates, and cancellable slice comparisons.
- Discover and dispatch native extension menu actions and queue local package changes.
- Include an original STL sample and a repeatable comparison workflow.
- Configure and validate Griffin pauses using Cura 5.14's text layer field.

## 0.1.7

- Reference Cura and printer firmware versions in the setup documentation.
- Developer SSH capabilities, touchscreen capture and experimental UI-input guidance.
- Air Manager register formats, observed ranges, units and status values.

## 0.1.6

- Windows and macOS configuration examples and deployment guides.
- Plugin installer with backup support and local deployment diagnostics.
- macOS launcher integration tests.

## 0.1.5

- Local Cura automation and S5 printer access through 18 MCP tools.
- Model/project loading, settings, slicing, G-code export and native Save/Save As.
- S5 R1 interface documentation and experimental Arduino examples.

See [tested versions](docs/TESTED.md) and [known limitations](docs/KNOWN_ISSUES.md).
Arduino examples are untested on physical hardware.
