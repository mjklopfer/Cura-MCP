# Cura MCP

Control **UltiMaker Cura** from an MCP client. Load models, arrange a build plate,
configure materials and print cores, slice, inspect the result and send a job
to a connected printer.

This project also includes testing, interfacing and integration documentation
for the **UltiMaker S5 R1**. Independent community project. Not affiliated with
or supported by UltiMaker.

## Get started

1. Follow the [Windows](docs/WINDOWS.md), [macOS](docs/MACOS.md) or [Linux](docs/LINUX.md) guide and [deployment instructions](docs/DEPLOYMENT.md). Close Cura before installing the plugin.
2. Configure the local connection and staging folder. For printer access, set `CURA_PRINTER_BASE_URL`.
3. Open Cura and configure your MCP client to run `node src/server.mjs` over stdio.
4. Check the [running Cura version](docs/CURA_RUNTIME_VERSION.md) with `cura_status`. Use `cura_inspect` to check the selected machine and build plate.

The dependency-free Node server connects to the Cura plugin over loopback.
The reference setup uses Cura **5.14.0** and an S5 R1 running firmware **9.0.3.0**.
See [tested versions](docs/TESTED.md) and [known issues](docs/KNOWN_ISSUES.md).

## Work in Cura

- [Load and arrange models](docs/CURA_SCENE_OPERATIONS.md), assign extruders and save reusable 3MF projects.
- [Configure printers, cores, materials and profiles](docs/CURA_CONFIGURATION.md).
- Slice and compare settings, review estimates and export G-code or UFP. Try the [sample model](examples/comparison-sample.stl).
- [Preview the model or sliced paths](docs/RENDER_SNAPSHOTS.md) with supports and per-extruder colors.
- [Navigate Cura and discover extensions](docs/CURA_NAVIGATION_AND_EXTENSIONS.md).

## Connect an S5

Printer writes require approval for the specific action and a matching short-lived
confirmation token. **Uploading a job can start it automatically on an idle printer.**
Confirm the bed is physically clear before acknowledging removal or sending a job.

- [Inspect printer status and cameras](docs/PRINTER_MONITORING.md) and [track layer progress](docs/NATIVE_PRINT_PROGRESS.md).
- [Review prompts](docs/PRINTER_ACKNOWLEDGEMENTS.md) and [guard printer actions](docs/APPLICATION_CONTROL_GUIDANCE.md).
- [Manage cloud printing](docs/CLOUD_PRINTING.md) with a configured printer.
- [Calibrate XY offsets](docs/XY_CALIBRATION.md) with the native wizard (experimental).
- Explore optional [visual monitoring](docs/OPTIONAL_PRINT_VISION_MONITOR.md), [extended controls and audio](docs/ULTITUNER_AND_AUDIO.md).

## Documentation

- [MCP tools](docs/TOOLS.md) | [API catalog](docs/ENDPOINTS.csv) | [Security and privacy](SECURITY.md) | [Changelog](CHANGELOG.md)
- [S5 R1 hardware interfaces](hardware/S5_R1_INTERFACES.md) | [Research notes](docs/UPSTREAM_RESEARCH.md) | [Accessory controller draft](hardware/umb-controller/README.md)
- [Developer SSH](docs/SSH_ACCESS.md) | [Touchscreen access](docs/DEVELOPER_TOUCHSCREEN.md) | [Media integration](contrib/s5-media/README.md)

## Development

Requires Node.js 20+ and Python 3.10+. See [platform configuration](docs/PLATFORM_CONFIGURATIONS.md)
and [Cura version differences](docs/CURA_VERSION_DIFFERENCES.md) for platform-specific requirements.

Run the offline checks from the repository root.

```sh
node --test
python -m unittest discover -s tests -p 'test_*.py'
python scripts/privacy_check.py
```

## License and attribution

The optional S5 adapter draws on [UltiTuner by Christian Schmied](https://github.com/SmithyAT/UltiTuner).
See the [upstream MIT notice](THIRD_PARTY_NOTICES/UltiTuner-LICENSE),
[project license](LICENSE), [notices](NOTICE.md), [sources](hardware/SOURCES.md)
and [publication policy](docs/SANITIZATION.md).
