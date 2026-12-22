# Tested versions and evidence boundaries

## S5 R1 calibration follow-up, December 21

The MCP started the native XY pattern on an S5 R1 running firmware 9.0.3.0.
The printer printed both colors and reached the glass removal prompt after
cooldown. The operator completed the wizard on the touchscreen. A subsequent
MCP read confirmed both active offsets matched the saved values for that core
pair. Remote entry of corrections and abort remain experimental and have
only been tested with fixtures. See [XY calibration](XY_CALIBRATION.md).

## S5 R1 XY calibration readback in 0.1.23

A fresh MCP connection listed 59 tools. Read-only checks matched the active
X and Y readings to the saved record for the installed core pair. Supplying
an intentionally incorrect expected X failed verification while Y still
matched. The idle printer returned no pending prompts. No firmware changes
were required. The test used an existing printer with developer SSH enabled.

Local checks passed 35 Node tests and 122 Python tests with five skips across
the two suites. Wizard start, axis writes, finish and abort used fixtures.
No live calibration print or offset write was attempted. See the
[operator guide](XY_CALIBRATION.md) for prerequisites and verification.

## December 18 intended-color reference validation

Server **0.1.21**, companion plugin **0.1.18**, Windows Cura **5.14.0**:
a temporary two-extruder, two-sphere slice passed live captures in feature,
per-extruder and uniform color modes. Explicit red/green yielded 11,908 red
and 10,983 green pixels; swapping the palette exchanged the color regions.
Uniform gray produced no red/green regions and all foreground pixels were
achromatic under the test threshold. An incomplete explicit tool palette was
rejected. Scene and configuration revisions were unchanged across captures.
The test project was not saved over the original, uploaded or printed; the
single-sphere checkpoint was restored afterward.

Local checks: **32 Node tests passed, 2 platform skips; 110 Python tests passed,
3 platform skips**. The earlier support-inclusive implementation commit passed
all hosted bridge/controller jobs; latest commit CI is checked separately.
Color verification demonstrates rendering, not loaded-filament detection,
photometric camera calibration or same-tool manual filament-swap mapping.

## December 18 installed MCP closeout

A fresh stdio session connected to Windows Cura **5.14.0**, companion plugin
**0.1.17**, and server **0.1.20** with **56 tools**. Live checks passed for status,
scene/configuration reads, window capture, three bare-model arbitrary-camera PNG renders and two
support-inclusive sliced-toolpath renders,
native progress, REST progress, prompt readback, project review, both printer
camera snapshots and microphone-status discovery. A false physical bed-clear
assertion was rejected; no positive acknowledgement, printer write, motion,
reboot or microphone recording was performed.

The first renderer check exposed blank perspective and tiny orthographic output.
Explicit OpenGL projection matrices fixed it; the final checks verified meaningful
foreground areas (18,032 to 99,856 pixels), distinct camera images and unchanged
scene/configuration revisions. Full-slice and through-layer-60 toolpath images
contained the expected support (3,282 segments), interface (970) and adhesion
(744), with 47,131 and 38,957 foreground pixels respectively. The unsliced mode
was rejected before slicing. The restored project sliced successfully with a
nonzero 7,635-second estimate; it was not uploaded. Cura was restarted after saving a checkpoint to
activate the plugin; that project was restored. The printer was already finished
and remained in cleanup. Local evidence contains the full receipt and images;
private paths, identifiers and raw captures are excluded from this repository.

Local suites: **32 Node tests passed, 2 platform skips; 107 Python tests passed,
3 platform skips**; four microphone-service fixture tests passed. Skill validation
and privacy checks passed. The unchanged controller harness could not compile
locally without a C++ compiler; its Ubuntu CI job is a separate check.

These results do not establish live positive bed/material acknowledgements,
Linux/macOS rendering, unattended monitoring accuracy or audio motion diagnosis.
The optional skill uses snapshots and advisory analysis, not an automatic safety
interlock. An existing MCP client must reconnect to discover new tools.

## December 18 native progress endpoint

Server 0.1.19: 32 Node tests passed, 2 platform skips; 102 Python tests passed,
3 platform skips. Progress tests cover job replacement, stale native metadata,
uninitialized/invalid values, raft markers, optional XYZ failures, unavailable
transport and the fixed read-only native method/HTTP paths. Skill validation
and privacy scan passed.

Live S5 R1 firmware 9.0.3.0 reads returned consistent job-bound layers. A read
at raw layer 524/537 mapped to the existing matching Cura slice marker. The
preview was selected through `cura_navigate`, and its screenshot and both camera
stills were saved. The post-capture read still identified the same job, now at
layer 527; that advancement is retained in the evidence receipt rather than
claiming simultaneous capture. No printer/Cura restart, motion command, write,
acknowledgement or MQTT subscription was used by the new endpoint.

The arbitrary-angle endpoint was subsequently activated and live-verified as
recorded in the installed closeout above. This native progress endpoint requires only the
updated server/helper and existing private pinned SSH configuration.
The local runtime was backed up and updated with per-file SHA-256 verification.
A fresh stdio MCP session reported version 0.1.19, 56 tools and the read-only
annotation, and successfully called `printer_progress_details` at layer 535/537.
The already-connected client still needs reconnection to discover the new tool.

## December 18 offscreen camera endpoint development

Server 0.1.18 / companion plugin 0.1.16 source: Node tests passed (30 passed,
2 platform skips); Python tests passed (95 passed, 3 skips). New tests cover
camera math, arbitrary target/orbit/exact position, pole/roll stability, zoom,
invalid parameters, a mocked detached-camera render and authenticated transport.
The full deployment check initially caught a missing new helper in the installer
file list; that list was fixed and the full Python suite then passed.
At this development checkpoint live rendering/activation were pending and the
active job was left running. Subsequent installed validation is recorded above.

## December 18 guarded acknowledgement development

Server 0.1.17 source: Node tests passed (28 passed, 2 platform skips);
Python tests passed (84 passed, 3 skips). Privacy scan passed across 154 files.
Tests cover explicit approval and snapshot-choice requirements for both prompt
kinds and legacy bed-clear, one-use/stale approvals, changed Cura readback,
material mismatch override, narrowly scoped native commands and project review.
Positive printer acknowledgements use mocks; no real bed-clear or material
warning was acknowledged for acceptance. Snapshot display uses the existing
bounded camera tools; this update offers them in the review rather than adding
a new camera service. An initial live Cura material-readback attempt was unavailable
and returned the explicit unknown-data warning. A subsequent read succeeded:
Cura 5.14.0 reported both configured cores AA 0.4 and materials PLA, with no
visible diagnostic messages. Physical filament and colors were not verified.
End-to-end human approval UI
and live acknowledgements remain unverified; no printer restart was performed.

## December 8 live macOS validation

- **Intel Mac, macOS 14.8.4, Cura 5.14.0: core workflow tested and passed.** Server 0.1.16 with companion plugin 0.1.15 reports the actual Cura version/PID and exposes 50 tools. A deliberately mismatched expected version was rejected.
- Passed staged STL loading, scene inspection, diagnostics, move/undo/redo, native slicing with usable G-code and a positive estimate, G-code/UFP export, native 3MF Save As and completion wait, project reload and load wait, layer preview, window screenshot and model snapshot. The 40 mm test cube produced a 4,163-second estimate; the exported UFP contained a thumbnail and material definitions.
- Node 25.9.0: 18 tests passed, two Linux-specific skips. Python 3.14.3: all 69 tests passed. These are the installed versions used for this test, not minimum requirements or a recommendation to upgrade existing runtimes.
- Backed up the previous plugin and launcher before updating. Brief main-thread command timeouts during cold startup cleared after Cura finished loading; extended reliability remains unverified.
- **Keychain pairing is not accepted:** a temporary dummy credential write was refused in this test session. The test entry was confirmed absent afterward. Existing printer credentials were not changed. Actual pairing, printer waits/control, cloud submission and optional UltiTuner SSH controls were not tested on this Mac.

## December 7 workflow and Linux integration

- **Ubuntu 26.04.1 LTS, GNOME 50.1, Cura 5.14.0: tested and passed** live scene updates, diagnostics, invalid-setting rejection, undo/redo, screenshots, slice completion with usable output, UFP export, project save/wait and preview layer selection. A clean-start 72 mm sample produced a positive estimate and validated UFP/3MF files. Node 22.23.5: 20 tests passed; Python 3.14: 57 tests passed after credential-store isolation regressions.
- Verified Linux XDG config/data folder placement, staging read/write access, installed-plugin/source match and connection-file mode 0600. A dummy Secret Service credential was stored, retrieved and removed; no real printer credentials were published or transferred.
- Minor caveat: initial small-model runs encountered native engine socket resets. The clean-start larger-model retest passed; extended stability and live printer writes are not claimed.
- **Windows Cura 5.14.0: passed** native workflow smoke test, including UFP completion after the deadline fix. The full dual-color ornament subsequently sliced successfully with both tools and a nonzero estimate. Windows offline Node tests: 18 passed, 2 platform-specific skips; Python: 54 passed, 3 skips.
- Named pause/resume/abort and queue actions were tested against mocks, including changed-job rejection. No destructive live printer action was used for acceptance.
- macOS core workflow was subsequently verified on December 8; Keychain pairing and live printer operations remain separate acceptance items, as detailed above.

## November 30 publication validation

MCP runtime 0.1.14 exposes 44 tools; live `ultituner_catalog` and
`printer_microphone_status` calls succeeded in the connected local runtime.
Companion Cura plugin 0.1.14 adds compatibility with Cura 5.14's lazy workspace
dialog factory while retaining the prior reader path. Regression cases cover
active-machine binding, definition mismatch, missing active machine, hook
restoration, and deferred mesh insertion. No printer tuning writes were made.

A live Cura 5.14 project restoration then completed through the new factory path:
three registered color meshes and their group loaded, both saved PLA material
assignments were restored, and the existing Griffin layer-change pause was present.
The native snapshot matched the ornament geometry. No slicing, upload or printer
start was requested in that restoration check. A rapid Cura restart initially
hit an exclusive loopback-port bind conflict; closing the empty instance and
restarting after the socket cleared restored the bridge. Socket exclusivity was
not weakened.

Local offline checks: 12 Node tests pass; Python suite runs 39 tests with 37
passing and two skips; four fake-device microphone lifecycle tests
pass; privacy scan passes with no findings. Controller tests were not runnable
locally because a C++ compiler is absent; unchanged controller sources remain
covered by the Linux CI job. Cross-platform CI results must be checked for the
published commit rather than inferred from Windows checks.

Follow-up hardware results: both stock camera and C310 returned valid snapshots
and concurrent streams, and fixed logical roles plus saved native AUTO-mode
Wi-Fi survived a reboot. See [sanitized field notes](field-notes/S5_R1_USB_CAMERAS.md).
Initial microphone endpoint/browser lifecycle tests passed. The revised browser
jitter-buffer endurance test, newly shared combined AV live test, gain reboot
persistence and long-duration shared-bus/Wi-Fi stability remain pending.
This repository excludes private operational logs/recordings and vendor
firmware/web application bundles. Offline tests are not a hardware guarantee.

Runtime 0.1.12 multi-camera preparation: fresh stdio discovery advertised
37 tools. Native index 0 returned a JPEG; index 1 returned HTTP 404. Inventory
reported available/not_exposed, and a two-index capture returned the working
image with a separate missing-feed result. No USB camera was added and no
printer service was changed. This was the 0.1.12 checkpoint; later stock+C310 concurrent capture is documented below.
Offline tests cover two available indices, partial/all-missing results,
distinct-index validation, and explicitly allowed versus rejected service ports.

Runtime 0.1.11 monitoring: a fresh stdio MCP process advertised 35 tools.
The local progress tool returned current printing state, elapsed time and a
remaining estimate. The webcam tool followed the printer's native snapshot
redirect and returned a JPEG as an inline MCP image block. No print-control
write was made. Offline tests cover time-source fallback, missing estimates,
read-only HTTP methods, snapshot redirect restrictions, MIME/signature checks
and size limits. The captured image and job details remain private runtime
evidence and are not included here. Cura plugin 0.1.10 is unchanged; this
runtime-only addition does not require Cura restart.

Release 0.1.10 on Windows Cura 5.14.0: live discovery found a previously
configured cloud printer profile. Confirmation and native connection selection
returned `selected` with connected/logged-in/active state while the local-IP
environment variable was unset. No upload or print was invoked. A fresh stdio
runtime advertised 33 tools, including seven cloud tools. Switching to a
different physical printer, expired-login recovery and macOS/5.13 selection
remain unverified. Offline tests cover stale/unknown profile IDs, cross-action
token reuse and refusing selection during uploads.

Release 0.1.9 cloud checks on Windows Cura 5.14.0: updated plugin loaded;
fresh stdio runtime advertised 30 tools, including all four cloud tools.
Native cloud discovery returned a connected, logged-in destination with
cached printing state. Local printer job status was readable through the
updated origin-file configuration. No new cloud write was sent in this
endpoint smoke test, avoiding duplication of an active job. Confirmation,
callback/error and duplicate guards are covered offline, not an end-to-end
new-tool submission result. Existing MCP client sessions must reconnect to
reload the runtime and discover the new tools.

| Component | Baseline | What is established |
|---|---|---|
| Cura | 5.14.0 | Windows desktop smoke tests covered scene edits, slice comparison and cancellation, settings restoration, preview, layers, STL and profile export, extension discovery and package inventory |
| Cura | 5.13.0 | Earlier Windows baseline covered settings, staged load, slice/export and native Save/Save As |
| Printer | UltiMaker S5 R1, firmware 9.0.3.0 | Read-only API/source inspection and printing/recovery research; not every cataloged write tested |
| Node | 20+ required; offline checks on Node 22 | Dependency-free stdio server and mock transport tests |
| Python | 3.10+ recommended | File/archive/transport fixtures and privacy checks; Cura uses bundled Python |
| macOS | Intel Mac, macOS 14.8.4, Cura 5.14.0, Node 25.9.0, Python 3.14.3 | Core live Cura workflow passed; Keychain write was refused and actual printer pairing/control remain unverified |
| Linux | Debian 13, XFCE, GNOME Keyring 48, Cura 5.14.0 AppImage, Node 20, Python 3.13 | Live plugin load, XDG path discovery, Cura status/inspect/settings reads, unpaired printer reads, and pairing through `/auth/request` with the key stored in and read back from the Secret Service (`/auth/check` authorized, `/auth/verify` ok); workspace writes and other printer writes not exercised |
| STM32 controller draft | Portable C++11/native, role-local sensor tests, both role-sketch stub paths and build guards | No real STM32 core compile, timing/memory, electrical or accessory interoperability result |

No raw logs, screenshots, printer UUIDs, firmware dumps, backup metadata, project
files, workstation paths or personal test evidence are included. The repository
includes an original sample STL. Public test
results contain aggregate outcomes only. Test addresses are loopback; fixture
secrets are deterministic dummy strings and are not working credentials.

The offline suites cover exact-request confirmation, one-use/expiry checks,
busy-printer restrictions, staging symlink boundaries, native save planning and
atomic archive validation. They never require the actual printer. Hardware/native
tests model protocol, calibration and control logic; they do not prove physical IO.

For the reproducible setup, see [platform configurations](PLATFORM_CONFIGURATIONS.md),
[macOS](MACOS.md) and [Windows](WINDOWS.md). Hosted runner tests do not establish
a live Cura GUI install or actual Keychain pairing on either Mac architecture.

Published integration commit `aa22a5e` passed all four hosted jobs: Linux,
Windows, macOS bridge checks and the Linux controller build/tests. Evidence:
[GitHub Actions run](https://github.com/mjklopfer/Cura-MCP/actions/runs/46495949552).
Later documentation-only results should be evaluated at their own commit.
