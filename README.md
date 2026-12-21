# Cura MCP

A local **Model Context Protocol (MCP) server for controlling UltiMaker Cura**,
with testing, interfacing, and integration documentation for the
**UltiMaker S5 R1**. The project includes a loopback Cura plugin, a dependency-free
Node stdio server, and S5 R1 hardware/protocol research.

Independent community project; not affiliated with or supported by UltiMaker.

Current source: MCP server **0.1.23** (**59 tools**), companion Cura plugin
**0.1.18**. Separate bare-model and support-inclusive sliced-toolpath reference
options share the arbitrary virtual camera, with feature, per-extruder or uniform
tones for sliced references. Live Windows Cura 5.14 checks passed for the offscreen camera,
native progress and existing camera reads; see [tested versions](docs/TESTED.md)
and [render snapshots](docs/RENDER_SNAPSHOTS.md).

[Guarded S5 XY calibration](docs/XY_CALIBRATION.md) uses the native wizard,
manual sheet readings and per-core-pair saved offset verification.
**No firmware modification is required for XY calibration.** The tools run
through the MCP server using [developer-mode SSH](docs/SSH_ACCESS.md) with
host-key verification. They use the printer's existing D-Bus interface and
require no new printer service, network port or reboot. Live status
and existing offset readback passed. Calibration writes remain experimental.

## Reference configuration

| Component | Version |
|---|---|
| Printer | UltiMaker S5 R1 |
| Printer firmware | **9.0.3.0** |
| UltiMaker Cura | **5.14.0** |

These are the versions used for the documented integration. Other versions
require validation; see [tested versions](docs/TESTED.md).

## What it provides

- Inspect Cura's machine, extruders, settings, scene and slicer state.
- Read native S5 layer markers, timing and job identity through the optional
  pinned SSH transport for [layer-matched visual inspection](docs/NATIVE_PRINT_PROGRESS.md).
- Render model snapshots from a configurable virtual camera angle, target,
  distance and zoom without modifying models; see [view-only rendering](docs/RENDER_SNAPSHOTS.md).
- Load models/projects, change settings, request slicing and export G-code.
- Place and transform models, set per-model overrides, select profiles, inspect
  layers, capture previews, and compare slicing variants using the
  [sample STL](examples/comparison-sample.stl).
- Discover native extension menus and queue local Cura package operations.
- Save a native full-workspace 3MF project: Save, Save As with a new filename,
  Save As in another folder, and asynchronous completion/status.
- Inspect a catalog of **130 local API paths / 161 HTTP operations**, including
  queue/status, temperatures, materials, diagnostics and system configuration.
- Read bounded printer endpoints and perform explicitly confirmed writes through
  the catalog. Upload and start are separate actions; uploading may still trigger
  the printer's own queue policy when idle.
- Read native cleanup/material prompts and acknowledge a specifically selected
  prompt; explicit material-type overrides are available. Read current versus
  incoming Cura project parameters before choosing whether to import overrides.
  See [prompt controls](docs/PRINTER_ACKNOWLEDGEMENTS.md) and
  [application integration guidance](docs/APPLICATION_CONTROL_GUIDANCE.md).
- Optional [print-monitoring skill](skills/cura-print-monitor/SKILL.md) reuses
  MCP camera/status and Cura reference routines for assistant-led visual checks.
  One camera is sufficient to attempt a check; a useful second view improves
  coverage. See the [design and limits](docs/OPTIONAL_PRINT_VISION_MONITOR.md);
  automated registration, detector accuracy and intervention are not validated.
- Review original S5 R1 PCB/serial/GPIO notes and a disabled-by-default two-STM32
  UMB accessory-controller draft with separate Air Manager and Material Station roles.
- Follow optional developer SSH procedures for Linux/service/device inspection,
  D-Bus diagnostics and actual printer-touchscreen capture.

Configure your printer address during deployment. See the
[deployment guide](docs/DEPLOYMENT.md) for setup and connection requirements.

```text
MCP client --stdio--> Node MCP server --loopback token--> Cura plugin --> Cura
                              |
                              +--configured LAN HTTP API--> S5
```

## Start here

1. Read the [Windows/Mac configuration comparison](docs/PLATFORM_CONFIGURATIONS.md),
   [macOS guide](docs/MACOS.md), [Windows guide](docs/WINDOWS.md), [Linux guide](docs/LINUX.md) and [deployment](docs/DEPLOYMENT.md) and install the plugin while Cura is closed.
2. Set `CURA_PRINTER_BASE_URL`, the staging folder and connection-file path.
3. Start `node src/server.mjs` through your MCP client's stdio configuration.
4. Begin with `cura_status` and `printer_api_catalog`. Writes require exact-action
   authorization and a matching short-lived confirmation token.

See the [50-tool reference](docs/TOOLS.md), [tested versions](docs/TESTED.md),
[known shortcomings and TODOs](docs/KNOWN_ISSUES.md), and [security/privacy](SECURITY.md).
These upstream repositories are particularly relevant to extending the bridge
and investigating the printer hardware:

| Repository | Why it is useful |
|---|---|
| [Cura](https://github.com/Ultimaker/Cura/tree/5.13.0) / [Uranium](https://github.com/Ultimaker/Uranium/tree/5.13.0) | Native APIs for object movement/undo, profile selection, slicing and printer-upload workflows; foundations for additional bridge endpoints. |
| [CuraLiveScriptingPlugin](https://github.com/Ultimaker/CuraLiveScriptingPlugin) | Examples of accessing Cura settings and application internals. Older SDK/QML and background script execution require review before reuse. |
| [um-kernel](https://github.com/Ultimaker/um-kernel/tree/master/sun7i) | A20-era device trees, board identification, boot and recovery handling. A separate newer-board UMB drive-enable fix offers a tracing clue, not an R1 pinout. |
| [UltimakerMarlin](https://github.com/Ultimaker/UltimakerMarlin/tree/S-line) | Motion/heater interfaces and print-core EEPROM command handlers; upstream code must be checked against installed firmware. |
| [nfc_test](https://github.com/Ultimaker/nfc_test) / [m2m_certificates](https://github.com/Ultimaker/m2m_certificates) | Direct-reader NFC test configuration and NDEF certificate formats; neither establishes the complete Material Station UMB implementation. |
| [oib_testbench](https://github.com/Ultimaker/oib_testbench) / [Ultimaker3 hardware](https://github.com/Ultimaker/Ultimaker3) | Older interface-board GPIO/loopback and hardware references for tracing related circuitry; not a verified S5 R1 schematic. |
| [ulticontroller_interface_tester](https://github.com/Ultimaker/ulticontroller_interface_tester) / [framebuffer-vncserver](https://github.com/Ultimaker/framebuffer-vncserver) | Touchscreen diagnostics and remote display/input references; actual S5 UI routing and compatibility still need validation. |

See the [upstream research map](docs/UPSTREAM_RESEARCH.md) for inspected files,
version references and unresolved questions. These are research references;
their features are not all implemented or validated by this project.
Hardware notes start at [S5 R1 interfaces](hardware/S5_R1_INTERFACES.md);
the [UMB controller](hardware/umb-controller/README.md) is a separate offline draft.
See [miscellaneous notes](hardware/MISC_NOTES.md) for print-core identity versus
Cura settings, source-observed EEPROM commands and the older UM2 board reference.
For optional printer-side screen capture and experimental UI input, see
[developer-mode touchscreen access](docs/DEVELOPER_TOUCHSCREEN.md).
The [SSH access and capabilities guide](docs/SSH_ACCESS.md) explains the broader
Linux troubleshooting/maintenance access and its limits; SSH is not an additional
implemented MCP tool.

## Requirements and checks

- Cura **5.14.0** is the live test target for this release. For a 5.13 installation, set `CURA_MCP_CURA_VERSION=5.13` for the installer and MCP runtime. An explicit `CURA_MCP_BRIDGE_CONNECTION_PATH` overrides the runtime default.
- See [version differences](docs/CURA_VERSION_DIFFERENCES.md) for the 5.13 and 5.14 deployment requirements. The [scene operations](docs/CURA_SCENE_OPERATIONS.md), [configuration and profiles](docs/CURA_CONFIGURATION.md), and [navigation and extensions](docs/CURA_NAVIGATION_AND_EXTENSIONS.md) notes cover the desktop tools and their parameters.
- Node.js 20+ and Python 3.10+; Cura supplies its own Qt/Python plugin runtime.
- macOS Keychain, Windows Credential Manager or a Linux Secret Service keyring
  for printer Digest pairing.
- A C++11 compiler is needed only for the optional offline controller tests.

From the repository root:

```sh
node --test
python -m unittest discover -s tests -p 'test_*.py'
python scripts/privacy_check.py
```

From `hardware/umb-controller`, run `python tools/run_tests.py` for native/stub
controller checks. These tests do not connect to a real printer. Never treat
offline tests, an accepted request or a sliced file as proof of a successful print.

## Release and attribution

Release **0.1.12** adds [native camera discovery, multi-camera stills and print progress](docs/PRINTER_MONITORING.md)
alongside [preinstalled cloud printer selection and native cloud printing](docs/CLOUD_PRINTING.md) to the
Cura 5.14.0 platform and includes an original STL sample for
testing slice comparisons.
The repository also includes the two-STM32 controller draft and hardware/NFC research.
See [changelog](CHANGELOG.md), [sanitization policy](docs/SANITIZATION.md),
[source references](hardware/SOURCES.md), [notices](NOTICE.md) and [MIT license](LICENSE).
Vendor firmware, recovery images, service source dumps, raw device captures,
third-party model files and proprietary schematics are not redistributed.


## UltiTuner-derived controls and on-demand audio (0.1.14)

Optional SSH integration adds `ultituner_catalog`, `ultituner_inspect`,
`confirm_ultituner_operation` and `ultituner_operation`. Supported families are
leveling, safe-to-touch/cooldown, SSH startup, additional webcam ports, cleanup
acknowledgement, service restart, reboot and restoration of the adapter's backups.
Writes bind a one-use five-minute confirmation to exact arguments, current state
and firmware/file fingerprints; setting changes never restart the printer
implicitly. Bed-clear requires cleanup state and explicit physical-clear input.
See [extended control setup and limits](docs/ULTITUNER_AND_AUDIO.md).

`printer_microphone_status` is read-only and never starts recording.
`printer_audio_capture` captures a bounded 1–30 second WAV. The separate
`printer_av_capture` action saves 1–60 seconds of combined video/audio through a
user-configured capture helper. Synchronization is approximate, not hardware
synchronized. No microphone service is installed on the printer automatically.
Optional original [S5 media source and deployment contract](contrib/s5-media/README.md)
is provided; private firmware/web bundles and binary libraries are not included.

This adapter draws on [UltiTuner by Christian Schmied](https://github.com/SmithyAT/UltiTuner).
The full upstream MIT copyright and permission notice is retained in
[THIRD_PARTY_NOTICES/UltiTuner-LICENSE](THIRD_PARTY_NOTICES/UltiTuner-LICENSE).
It uses a user-configured, host-key-verifying SSH transport; it does not adopt
upstream default-password or unknown-host acceptance behavior.

## Runtime version check

Confirm the actual running Cura version and PID when connecting. The default expected version is 5.14; mismatches block Cura commands. See [runtime version checks](docs/CURA_RUNTIME_VERSION.md).
