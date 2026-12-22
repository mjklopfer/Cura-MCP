# Cura MCP

A local **Model Context Protocol (MCP) server for controlling UltiMaker Cura**,
with testing, interfacing, and integration documentation for the
**UltiMaker S5 R1**. The project includes a loopback Cura plugin, a dependency-free
Node stdio server, and S5 R1 hardware/protocol research.

Independent community project. No affiliation with or support from UltiMaker.

## What it provides

- [Load and arrange models](docs/CURA_SCENE_OPERATIONS.md), assign extruders and save Cura projects.
- [Configure printers, materials, print cores and profiles](docs/CURA_CONFIGURATION.md).
- Slice, inspect layers, compare estimates and export G-code or UFP.
- [Send jobs and monitor print progress](docs/PRINTER_MONITORING.md) locally or through [cloud printing](docs/CLOUD_PRINTING.md).
- [Review printer prompts and confirm actions](docs/PRINTER_ACKNOWLEDGEMENTS.md) before they run.
- [Preview models and sliced toolpaths](docs/RENDER_SNAPSHOTS.md) with supports and material colors.
- [Inspect prints with one or more cameras](docs/OPTIONAL_PRINT_VISION_MONITOR.md). Autonomous evaluation using images or audio remains a research goal.
- [Check S5 XY calibration](docs/XY_CALIBRATION.md) and verify saved offsets.
- Access optional [UltiTuner controls and audio capture](docs/ULTITUNER_AND_AUDIO.md).

## Start here

Follow the [deployment guide](docs/DEPLOYMENT.md) for [Windows](docs/WINDOWS.md),
[macOS](docs/MACOS.md) or [Linux](docs/LINUX.md). Check the connected Cura version
with `cura_status` and inspect the build plate with `cura_inspect`.

**Uploading a job can start an idle printer.** Confirm the bed is clear and
[review the action](docs/APPLICATION_CONTROL_GUIDANCE.md) before sending it.

## Documentation

- [Tool reference](docs/TOOLS.md) | [Tested versions](docs/TESTED.md) | [Known issues](docs/KNOWN_ISSUES.md) | [Changelog](CHANGELOG.md)
- [S5 R1 hardware](hardware/S5_R1_INTERFACES.md) | [API catalog](docs/ENDPOINTS.csv) | [Research notes](docs/UPSTREAM_RESEARCH.md)
- [Development and tests](docs/DEVELOPMENT.md) | [Security and privacy](SECURITY.md)

## License and attribution

The optional S5 adapter draws on [UltiTuner by Christian Schmied](https://github.com/SmithyAT/UltiTuner).
See the [upstream MIT notice](THIRD_PARTY_NOTICES/UltiTuner-LICENSE),
[project license](LICENSE), [notices](NOTICE.md), [sources](hardware/SOURCES.md)
and [publication policy](docs/SANITIZATION.md).
