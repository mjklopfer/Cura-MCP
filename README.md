# Cura MCP

Cura MCP gives AI assistants and other MCP clients programmatic control of
**UltiMaker Cura** through the Model Context Protocol. Its project preparation
and slicing tools apply to the full range of 3D printers supported by Cura.

The **UltiMaker S5 R1** serves as a reference implementation for extending
Cura MCP with direct printer control and monitoring. The repository documents
the [printer interfaces](docs/ENDPOINTS.csv), [integration](docs/DEPLOYMENT.md)
and [testing](docs/TESTED.md) in detail.

Cura MCP is an independent community project. It is not affiliated with or supported by UltiMaker.

[Quick start](#quick-start) | [Tool reference](docs/TOOLS.md) | [Compatibility](docs/TESTED.md) | [Changelog](CHANGELOG.md)

## Capabilities

| Area | What an MCP client can do |
| --- | --- |
| [Project preparation](docs/CURA_SCENE_OPERATIONS.md) | Load models and 3MF projects, arrange parts on the build plate, assign extruders and save editable projects. |
| [Print configuration](docs/CURA_CONFIGURATION.md) | Select machine and material profiles, inspect print cores and apply settings to the entire plate or individual parts. |
| [Slicing and analysis](docs/RENDER_SNAPSHOTS.md) | Compare slice estimates, inspect layers and toolpaths, preview supports and material colors, and export G-code or UFP files. |
| [S5 printer control](docs/PRINTER_ACKNOWLEDGEMENTS.md) | Submit jobs, manage the queue, review printer prompts and confirm actions such as pause, resume and abort. |
| [S5 monitoring](docs/PRINTER_MONITORING.md) | Check temperatures, track print progress and inspect the build plate through one or more cameras. |

## Architecture

The MCP client launches a dependency-free Node.js server. A plugin running
inside Cura handles desktop operations over an authenticated loopback
connection. The optional S5 integration communicates with the printer over the local network.

```text
MCP client --stdio--> Cura MCP server --loopback--> Cura plugin
                            |
                            +------LAN API--------> UltiMaker S5
```

## Applications

**Comparing print profiles.** Slice the same part at two layer heights and compare
print time, material use and surface detail before committing to a long run.

**Dual-extrusion printing.** Compare the project's extruder assignments with
the cores and materials reported by the S5. Use a color-coded toolpath preview
to check the boundaries between materials and the placement of the prime tower.

**Replacement parts.** Start from a saved assembly, select the parts that need
replacing and build a new plate with the required quantities. Save it as a
separate 3MF so the original assembly stays intact.

[See example requests and a sample model](docs/WORKFLOWS.md)

## Reference configuration

| Component | Version |
|---|---|
| MCP server | 0.1.23 |
| Cura MCP Bridge plugin | 0.1.18 |
| UltiMaker Cura | 5.14.0 |
| UltiMaker S5 R1 firmware | 9.0.3.0 |

See [tested versions](docs/TESTED.md) for platform coverage and [known issues](docs/KNOWN_ISSUES.md) for limitations.

## Quick start

You need an MCP client that supports local stdio servers, Node.js 20+ and
Python 3.10+. Choose your platform for installation paths and an example
client configuration.

| Platform | Installation | Client configuration |
|---|---|---|
| Windows | [Windows guide](docs/WINDOWS.md) | [Example JSON](examples/mcp-client-windows.json) |
| macOS | [macOS guide](docs/MACOS.md) | [Example JSON](examples/mcp-client-macos.json) |
| Linux | [Linux guide](docs/LINUX.md) | [Example JSON](examples/mcp-client-linux.json) |

1. Download or clone this repository. Close Cura, copy [CuraMcpBridge](cura_plugin/CuraMcpBridge) into your version's plugin directory, then reopen Cura.
2. Create a staging folder that both Cura and the server can access. Copy the example configuration into your MCP client and replace the paths and printer address. See [deployment and pairing](docs/DEPLOYMENT.md).
3. Connect the client and run `cura_status` to verify the running Cura version. Use `cura_inspect` to check the active machine, cores and models.

For a first test, [slice the included sample model](docs/WORKFLOWS.md#try-a-slice-without-printing) without submitting a job.

**Before printing**, check the physical bed and loaded materials. Printer
writes require confirmation for the specific action. Upload and start are
separate commands, but an idle printer can start an uploaded job automatically.
See [control and approval guidance](docs/APPLICATION_CONTROL_GUIDANCE.md).

## Optional integrations

- [Multi-camera print inspection](docs/OPTIONAL_PRINT_VISION_MONITOR.md) pairs snapshots with [layer progress](docs/NATIVE_PRINT_PROGRESS.md). Autonomous assessment using images or audio remains a research goal.
- [S5 XY calibration](docs/XY_CALIBRATION.md) runs the native wizard and verifies stored offsets. Remote corrections are experimental.
- [UltiTuner-derived controls and audio capture](docs/ULTITUNER_AND_AUDIO.md) use optional [developer SSH access](docs/SSH_ACCESS.md).
- [Cloud printing](docs/CLOUD_PRINTING.md) uses printers already configured in Cura.

## S5 R1 integration and development

- [Printer API catalog](docs/ENDPOINTS.csv)
- [Hardware interfaces](hardware/S5_R1_INTERFACES.md), [accessory controller research](hardware/umb-controller/README.md) and [upstream references](docs/UPSTREAM_RESEARCH.md)
- [Development and testing](docs/DEVELOPMENT.md), [security and privacy](SECURITY.md) and [publication policy](docs/SANITIZATION.md)

## License and attribution

Cura MCP is available under the [MIT license](LICENSE). The optional S5 adapter
draws on [UltiTuner by Christian Schmied](https://github.com/SmithyAT/UltiTuner).
See the [UltiTuner license](THIRD_PARTY_NOTICES/UltiTuner-LICENSE),
[third-party notices](NOTICE.md) and [hardware sources](hardware/SOURCES.md).
