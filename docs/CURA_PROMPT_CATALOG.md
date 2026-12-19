# Cura prompts versus printer acknowledgements

Source audit: installed Cura 5.14.0, December 18, 2026. No dialog was accepted
and no job was forced or restarted during this audit.

| Prompt | Readback and choices | Current MCP coverage |
|---|---|---|
| Cura Monitor: Configuration Changes | Change type, nozzle index, origin name, target name, canOverride; Cancel / Override | Native implementation identified. Dedicated live-dialog handler not implemented yet; documented printer API exposes the underlying job update separately. |
| Cura native project import | Saved printer, material and profile choices; keep existing or override | `cura_project_review` compares staged native project values before confirmed loading; does not enumerate every open Qt dialog or bind the existing load token to the review. |
| Cura support/model-assistant recommendation | Depends on originating plugin/version | `cura_diagnostics` reads visible message text; targeted plugin response and modal-dialog coverage remain pending. |
| Printer material GUID warning | Required/reported material, position, job and warning identity | New guarded prompt adapter; does not click Cura's Configuration Changes dialog. |
| Printer finished-print removal | Cleanup phase, job identity, physical clearance assertion | New guarded prompt path and legacy bed-clear action; separate from Cura project dialogs. |

## Verified native configuration dialog

Installed `UM3NetworkPrinting/resources/qml/MonitorConfigOverrideDialog.qml`
uses the title **Configuration Changes**, with **Cancel** and **Override**.
It renders the active job's `configurationChanges`: `typeOfChange`, `index`,
`originName`, `targetName` and `canOverride`. The displayed nozzle is `index + 1`.

The native UI hides Override if any change cannot be overridden. Its model
marks `material_insert` and `buildplate_change` as blocking types. Preserve
that distinction: a reported material-type mismatch is eligible for deliberate
override; an absent material is different.

Override calls `forceSendJob(activePrintJob.key)`. The local cluster API client's
`forcePrintJob` updates that job with `force: true`. This can release a print;
it is not a harmless dismissal or the printer's native warning acknowledgement.

A dedicated handler must bind review/approval to the device, exact job, change
list and state; expose old/new values; offer a fresh bed snapshot; obtain
explicit approval; and recheck immediately before execution. Do not reuse an
approval for a replacement job. Distinguish Cura's current configuration from
the uploaded job's actual requirements and printer-reported configuration.

## Support recommendations and unknown prompts

Identify the plugin/message and actual action IDs and parameter changes before
responding. Do not infer a response from a window title. For an explicit
no-support print, normally decline the recommendation and verify supports stay
disabled. Unreadable or unrecognized dialogs remain pending rather than being
routed to generic OK or unrelated error clearing.

`cura_navigate` has `dismiss_messages`, which affects all visible messages. It
is not a targeted Decline action. `cura_diagnostics` reads visible Uranium
messages; Qt modal dialogs are separate. Future handlers need exact readback
and guarded choices before claiming support for those dialogs.

Live read-only verification confirmed Cura 5.14.0 with no visible diagnostic
messages. Both configured extruders reported AA 0.4 and PLA; actual physical
filament and color were not verified by that configuration read.
