# Printer prompt readback and acknowledgement

Server 0.1.17 adds `printer_prompts`, `confirm_printer_prompt` and
`printer_acknowledge_prompt`. The existing `clear_bed` action remains available
through the UltiTuner tools and now uses the same verified cleanup-step policy.
Both bed-clear and material substitution require explicit user approval before
execution. Applications choose their UI, but must not infer approval merely
from obtaining a token or inspecting a prompt.

The optional existing pinned SSH transport must be configured as described in
[extended controls](ULTITUNER_AND_AUDIO.md). No credentials are included, and no
new printer daemon, listener, firmware patch or Cura plugin update is needed.
Reconnect the MCP client to discover the new tools.

## Firmware verification in 0.1.22

The S5 R1 returned 9.0.3 from local REST and the same version with a fourth zero component from Cura Connect.
An exact supported full version still works directly. For the short spelling
the adapter also requires one local S5 host with the exact supported build
and up_to_date status from the loopback cluster inventory. Offline, ambiguous
or conflicting inventory leaves the short spelling unsupported. The same
check runs when re-reading state for execution. This does not grant approval.

## Read the current prompt and its parameters

`printer_prompts` makes no acknowledgement. It returns the job name/identity,
printer and job phase, recognized prompt IDs, affected nozzle position, reported
and required material types, required confirmation fields and any blockers.
An unsupported or unrelated prompt is not treated as a generic OK button.

Readback and confirmation plans include `snapshot_option`, pointing to
`printer_camera_snapshot` (built-in camera 0) or `printer_camera_snapshots`
(cameras 0 and 1). Offer the user a fresh image of the actual bed before either
approval. Viewing it is optional; declining it or a camera failure must be
reported explicitly, never treated as proof that the bed is empty.
`cura_snapshot` is a model preview, not a printer-bed image.

`cura_configuration` reports Cura's configured materials and cores at
printer-facing positions 1/2. Show these alongside the printer-reported and
job-required material. Cura's configuration is not physical verification and
may differ from the uploaded job. Missing Cura readback is labeled unavailable
and must be disclosed before asking for approval.

Native protocol inspection was performed on S5 R1 firmware 9.0.3.0. This initial
adapter enables acknowledgements only for that verified firmware version.
Other versions remain unverified and are refused by the adapter.

## Acknowledge a physically cleared bed

Read `printer_prompts`, select the `bed_clear` prompt and pass its `prompt_id`
with `bed_is_clear: true` to `confirm_printer_prompt`. Execute the matching
`printer_acknowledge_prompt` request with the returned token and identical fields,
plus `approval_confirmed: true` and `snapshot_choice` set to `viewed`, `declined`
or `unavailable`. Supply those only after offering the snapshot and obtaining
explicit approval for the exact action. Preparation makes no printer write.
These execution fields are also required for the legacy `ultituner_operation`
action `clear_bed`.

This acknowledges the sensor/UI message; it does not remove a print or detect
objects on the plate. The consumer must decide how it obtains the physical
bed-clear assertion. **Acknowledgement may release the next queued job.**
An old bed-clear assertion from before a different print is not evidence that
the current finished print was removed.

The built-in adapter requires `wait_cleanup` and the native PRINT procedure's
`WAIT_FOR_CLEANUP` or `WAIT_FOR_PRE_PRINT_ABORTED_CLEANUP` step. It refuses active
printing, pre-print, cooldown/post-print and unrecognized steps. It sends only
the native `PRINT / PRINTER_CLEANED` acknowledgement. The old abort/reprint
fallback is no longer used. No restart is necessary.

## Accept material substitution, including a wrong printer report

The consumer should show these values before approval:

| Parameter | Meaning |
|---|---|
| `required_material` | Type the job was prepared for |
| `loaded_material` in readback | Type reported by the printer's warning |
| `loaded_material` in the acknowledgement request | Actual type confirmed by the operator/application |
| `position` | Printer-facing nozzle position 1 or 2 |
| `mismatch_warning` | Explicit description of a reported, required or operator-confirmed type mismatch |

For an ordinary substitution, confirm `material_is_loaded: true` and the actual
`loaded_material`. When the types differ, or the printer has identified the
material incorrectly, **the user can still override**: provide
`allow_material_type_mismatch: true`. The plan and action result explicitly show
the mismatch and whether the override was selected. A mismatch is not an
unconditional prohibition. This acknowledgement does not rewrite temperatures,
material profiles or G-code; those remain the job's settings.

The native adapter handles the material-identity warning `GUID_MISMATCH` at
warning level, in the recognized pre-print CHECK or paused material-change
context. It refuses ambiguous duplicates, missing job/warning identities and
other active warnings/errors. It does not clear nozzle, temperature, leveling,
door, loading or emergency faults under a generic substitution command.

## Built-in request guards and caller policy

Tokens are one-use and expire after five minutes. They bind the exact host,
prompt ID and confirmation values, including the mismatch override flag.
Immediately before acknowledgement, the adapter rechecks the job identity,
phase, active native procedures and warning fingerprint. A replacement job or
warning invalidates the request. The result reports `acknowledged` separately
from `requested` and `still_pending`; there are no automatic write retries.
The prompt-tool path also binds Cura readback to its token: a change requires
fresh review and approval. Missing/false explicit approval or a missing snapshot
choice prevents execution, including through the legacy bed-clear path.

The firmware's material-clear method addresses level/code rather than a warning
UUID. The adapter narrows the command to the one recognized warning, rejects
duplicates and rechecks its identity immediately before calling it; it is not
an atomic firmware compare-and-swap API. Applications should serialize their
acknowledgements and re-read results if another operator may act concurrently.

Confirmation booleans and snapshot choices are caller assertions, not physical
sensors or proof that a human saw a dialog. Applications must truthfully collect
explicit approval, show the review and offer the snapshot. The endpoint cannot
authenticate a human decision by inspecting a boolean. See
[integration guidance](APPLICATION_CONTROL_GUIDANCE.md).
