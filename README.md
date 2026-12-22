# Cura MCP

A local **Model Context Protocol (MCP) server for controlling UltiMaker Cura**,
with testing, interfacing, and integration documentation for the
**UltiMaker S5 R1**. The project includes a loopback Cura plugin, a dependency-free
Node stdio server, and S5 R1 hardware/protocol research.

Independent community project. Not affiliated with or supported by UltiMaker.

## What you can do

Work in the Cura window you already use. An MCP client can inspect the current
build plate, change a project and ask Cura to slice it. You can review the
result in Cura, save a reusable 3MF project or send the job to a printer.

For example, when preparing a two-color print, you can ask the client to
check which parts use each extruder, compare the selected materials with
the installed print cores, and show the support and prime tower in the
sliced preview before uploading.

- **Prepare a build plate.** [Load and arrange models](docs/CURA_SCENE_OPERATIONS.md), assign extruders and apply per-model settings.
- **Compare slices.** Choose [profiles and materials](docs/CURA_CONFIGURATION.md), inspect layers and compare print time and material estimates.
- **Save and print.** Save the full Cura workspace, export G-code or UFP, and submit jobs over the local network or through [cloud printing](docs/CLOUD_PRINTING.md).
- **Monitor the S5.** Check the queue, temperatures, [print progress](docs/PRINTER_MONITORING.md) and [operator prompts](docs/PRINTER_ACKNOWLEDGEMENTS.md).

## How it works

```text
MCP client --stdio--> Node MCP server --loopback token--> Cura plugin --> Cura
                              |
                              +--configured LAN HTTP API--> S5
```

The MCP client starts a local Node.js server. The server talks to the
Cura plugin on the same computer and uses the printer's LAN API for job and
status requests. Some optional S5 tools use [developer-mode SSH](docs/SSH_ACCESS.md).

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

### Try a slice without printing

Copy the [sample STL](examples/comparison-sample.stl) into your staging folder.
With an empty Cura build plate, try this request in your MCP client.

> Load comparison-sample.stl in Cura. Compare 0.15 mm and 0.20 mm layers
> using the current printer profile. Show me the time and material estimates
> for each and leave the printer queue untouched.

**Before printing**, check the physical bed and loaded materials. Printer
writes require confirmation for the specific action. Upload and start are
separate commands, but an idle printer can start an uploaded job automatically.
See [control and approval guidance](docs/APPLICATION_CONTROL_GUIDANCE.md).

## Optional features

- [Render the model or sliced toolpath](docs/RENDER_SNAPSHOTS.md) from different angles, including supports and material colors.
- [Inspect a print with one or more cameras](docs/OPTIONAL_PRINT_VISION_MONITOR.md) and compare snapshots with [layer progress](docs/NATIVE_PRINT_PROGRESS.md). Autonomous visual or audio evaluation is a research goal.
- Use the [S5 XY calibration wizard](docs/XY_CALIBRATION.md) and verify saved offsets. Remote corrections are experimental.
- Enable [UltiTuner-derived controls and on-demand audio](docs/ULTITUNER_AND_AUDIO.md).

## Documentation and research

The [MCP tool reference](docs/TOOLS.md) describes the client commands.
The [printer API catalog](docs/ENDPOINTS.csv) lists the underlying HTTP operations.
For contributions, see [development and offline tests](docs/DEVELOPMENT.md),
[security and privacy](SECURITY.md) and the [changelog](CHANGELOG.md).

The S5 R1 research covers [hardware interfaces](hardware/S5_R1_INTERFACES.md),
[upstream projects](docs/UPSTREAM_RESEARCH.md) and an experimental
[accessory controller](hardware/umb-controller/README.md).

## License and attribution

The optional S5 adapter draws on [UltiTuner by Christian Schmied](https://github.com/SmithyAT/UltiTuner).
See the [upstream MIT notice](THIRD_PARTY_NOTICES/UltiTuner-LICENSE),
[project license](LICENSE), [notices](NOTICE.md), [sources](hardware/SOURCES.md)
and [publication policy](docs/SANITIZATION.md).
