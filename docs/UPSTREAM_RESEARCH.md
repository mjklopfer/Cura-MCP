# UltiMaker public-source research map

Reviewed 2026-10-19: metadata for 149 public organization repositories, followed
by selected files in relevant projects. This is a bounded review, not a claim
that every source file or branch was examined. Nothing was installed or run on
Cura or the printer. Only authored descriptions and links are published here.

This page records that historical source review. For current implemented tools
and acceptance results, see [MCP tools](TOOLS.md) and [tested versions](TESTED.md).

## Cura Live Scripting: useful reference, not the bridge runtime

[CuraLiveScriptingPlugin](https://github.com/Ultimaker/CuraLiveScriptingPlugin/tree/39ca0089e7c0023343ee0984e13f553b2f158819)
demonstrates importing Cura internals, obtaining the global/extruder settings
stacks and reading effective setting values. Its sample also reads print
information and displays messages. This supports the same native-container
approach already used by the bridge; it does not supply a documented HTTP/MCP API.

The inspected `plugin.json` declares SDK 7.0.0; QML imports QtQuick Controls 1.2.
`LiveScripting.py` runs arbitrary Python through `exec` on a background thread,
and can rerun on script edits. It persists a script using a backslash-containing
path. These are compatibility/threading/platform review points, not evidence of
Cura 5.13 compatibility. It has not been installed or tested here. Do not turn
its unrestricted script execution into a remotely exposed bridge endpoint.
Continue building explicit native wrappers with main-thread execution,
exact-action confirmation and observable completion.

## Concrete Cura/Uranium 5.13 wrapper leads

| Open feature | Source inspected at tag 5.13.0 | Useful contract / remaining implementation |
|---|---|---|
| Object movement with undo | [TranslateTool](https://github.com/Ultimaker/Uranium/blob/5.13.0/plugins/Tools/TranslateTool/TranslateTool.py), [TranslateOperation](https://github.com/Ultimaker/Uranium/blob/5.13.0/UM/Operations/TranslateOperation.py), [GroupedOperation](https://github.com/Ultimaker/Uranium/blob/5.13.0/UM/Operations/GroupedOperation.py) | Existing tool pushes undoable operations, groups multi-object moves and preserves selection-relative placement. Need stable scene identities, explicit units/coordinates and stale-selection checks |
| Named machine/core/material/quality/intent selection | [MachineManager](https://github.com/Ultimaker/Cura/blob/5.13.0/cura/Settings/MachineManager.py) | `setActiveMachine`, `setMaterialById`, `setVariantByName`, `setQualityGroupByQualityType`, `setIntentByCategory`; wrappers must resolve valid choices and preserve profile/conflict handling |
| Slice cancellation / lifecycle | [CuraEngineBackend](https://github.com/Ultimaker/Cura/blob/5.13.0/plugins/CuraEngineBackend/CuraEngineBackend.py) | `stopSlicing`, `forceSlice`, lifecycle signals and processing jobs; need operation identity, cancellation state and stale-result protection |
| Local printer selection / upload lifecycle | [LocalClusterOutputDevice](https://github.com/Ultimaker/Cura/blob/5.13.0/plugins/UM3NetworkPrinting/src/Network/LocalClusterOutputDevice.py) | Native target selection, upload progress/completion/error and job-state actions exist; using them is not authorization to bypass printer write confirmations |

These methods were read, not added as MCP endpoints. Additional rotate/scale,
arrangement, per-object settings and multi-plate behavior still need targeted
source review and desktop acceptance tests. The external MCP HTTP 429 issue is
not resolved by this scripting plugin or these internal methods.

## Hardware, NFC and boot leads

The last two columns separate platform/usage constraints from missing evidence.
Reading a source file does not establish that it matches the installed printer.

| Repository / source | Observed in the source | Scope / usage constraints | Validation still needed |
|---|---|---|---|
| [um-kernel sun7i](https://github.com/Ultimaker/um-kernel/tree/master/sun7i) | A20-era boot scripts, initramfs and board device trees | A20/sun7i sources are the relevant starting point for R1; default i.MX8 sources describe a different platform | Match the installed scripts and selected DTB before asserting exact R1 wiring or boot behavior |
| [UMBus drive-enable fix](https://github.com/Ultimaker/um-kernel/commit/3590ec1a02d6bae1dad8d9ba356ece33f11ddcbd) | UMB drive-enable line interacts with UART flow-control/pin-mux; patch holds the line high | Patch targets i.MX8MM / Ultimainboard 5 | R1 pad, connector pinout and electrical standard remain unidentified by this patch |
| [oib_testbench](https://github.com/Ultimaker/oib_testbench/tree/a813139284392f247f8f5d6a8cb050444a7780cb) | Older 2005-F GPIO/loopback map; comment identifies a level translator on PC23 | Active factory fixture drives GPIO and ADC registers; do not run it on an assembled printer as a passive inspection tool | Applicability of this older board map to S5 R1 is unverified |
| [nfc_test](https://github.com/Ultimaker/nfc_test/tree/560deb709b0241b5e267116a1a69463a5ab47bd2) | Uses `pn532_i2c:/dev/i2c-2` for direct-Linux NFC | Separate from Material Station NFC over UMB; scripts install persistent tests and change lighting; old authentication examples should not be adopted | Scripts were not run; this review does not establish current S5 R1 compatibility |
| [m2m_certificates](https://github.com/Ultimaker/m2m_certificates/tree/8137ad12f508c80d22c5e97dd6916b70a51a48ab) | NFC NDEF M2M certificate parser/generator and ASN.1 definition | Describes certificate representation, not the complete spool material/usage schema | Full spool schema and any accessory-authentication requirement remain unestablished |
| [UltimakerMarlin S-line](https://github.com/Ultimaker/UltimakerMarlin/tree/S-line) | Motion-controller interfaces and print-core EEPROM handlers | Describes the stock controller source; keep replacement-controller designs distinct | Equivalence to the installed binary has not been verified |
| [ulticontroller_interface_tester](https://github.com/Ultimaker/ulticontroller_interface_tester/tree/000d59e5b74ce246c9af3d3e747e9a583065d3c5) and [framebuffer-vncserver](https://github.com/Ultimaker/framebuffer-vncserver/tree/07401a8ef43325e288d3f8e5cb60bc4e9ace2d8e) | Touch/framebuffer diagnostics and remote display/input implementation references | A framebuffer can contain a stale boot image | This review did not demonstrate S5 live-UI capture or install these test services/listeners |

Other candidates for targeted follow-up are `fdm_materials`, `libnfc`, `nfcpy`,
`Ultimaker3` hardware, and platform-specific `linux` branches. Their names alone
do not settle the remaining protocol/electrical questions. No complete Material
Station/Air Manager accessory application source or R1 external UMB pinout was
established by this review.

### Provisioning and the earlier microSD question

The inspected `sun7i/scripts/bootscript.cmd` selects U-Boot I2C bus 1 and reads
eight bytes from I2C device address `0x51`. The byte offsets are **0 through 7,
inclusive**; `0..7` is a range of eight byte positions, not bit numbers or eight
I2C device addresses.

| Value consumed by the script | Byte offsets supplied to `i2c read` | Byte count |
|---|---|---|
| Article number | 0, 1, 2, 3 | 4 |
| Article revision | 4, 5, 6, 7 | 4 |

The script reads each byte separately and reverses its placement in RAM before
`setexpr.l` loads the two 32-bit values. It then uses those values to select
device trees. These offsets describe accesses at the selected U-Boot address;
they have not been mapped to absolute offsets in the separate full Linux EEPROM
dump. U-Boot bus numbering also must not be assumed to match Linux bus numbering.
This establishes how that script consumes the fields, not a complete factory
provisioning format or permission to write those bytes.

The inspected `sun7i/initramfs/init.sh` scans MMC partitions for an exact update
filename `um-update.swu` and recognizes a `recovery_data` partition label for
restore mode. The U-Boot source also contains MMC boot-target scanning. These
are reasons not to promise that inserting arbitrary media cannot affect boot.
They must be compared with the installed versions before use.

A deliberately non-bootable, data-only microSD is a plausible Linux storage
option, but successful unchanged boot, detection and mounting were not tested.
It does not automatically enlarge Cura Connect's job spool: the observed spool
is a separate internal eMMC filesystem mounted at `/var/spool/cluster`.
Application-supported relocation or a carefully tested mount migration would be
needed to use another filesystem for jobs. No fstab, boot script, storage layout
or job-storage configuration was changed. A separate removable-card boot test
and recovery plan remain required before relying on it.

## Related repositories

| Repository | Why it is useful |
|---|---|
| [Cura](https://github.com/Ultimaker/Cura/tree/5.13.0) / [Uranium](https://github.com/Ultimaker/Uranium/tree/5.13.0) | Native APIs for object movement/undo, profile selection, slicing and printer-upload workflows; foundations for additional bridge endpoints. |
| [CuraLiveScriptingPlugin](https://github.com/Ultimaker/CuraLiveScriptingPlugin) | Examples of accessing Cura settings and application internals. Older SDK/QML and background script execution require review before reuse. |
| [um-kernel](https://github.com/Ultimaker/um-kernel/tree/master/sun7i) | A20-era device trees, board identification, boot and recovery handling. A separate newer-board UMB drive-enable fix offers a tracing clue, not an R1 pinout. |
| [UltimakerMarlin](https://github.com/Ultimaker/UltimakerMarlin/tree/S-line) | Motion/heater interfaces and print-core EEPROM command handlers; upstream code must be checked against installed firmware. |
| [nfc_test](https://github.com/Ultimaker/nfc_test) / [m2m_certificates](https://github.com/Ultimaker/m2m_certificates) | Direct-reader NFC test configuration and NDEF certificate formats; neither establishes the complete Material Station UMB implementation. |
| [oib_testbench](https://github.com/Ultimaker/oib_testbench) / [Ultimaker3 hardware](https://github.com/Ultimaker/Ultimaker3) | Older interface-board GPIO/loopback and hardware references for tracing related circuitry; not a verified S5 R1 schematic. |
| [ulticontroller_interface_tester](https://github.com/Ultimaker/ulticontroller_interface_tester) / [framebuffer-vncserver](https://github.com/Ultimaker/framebuffer-vncserver) | Touchscreen diagnostics and remote display/input references; actual S5 UI routing and compatibility still need validation. |
