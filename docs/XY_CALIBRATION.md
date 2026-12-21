# Guarded two-core XY calibration

Server 0.1.23 uses the existing pinned SSH transport and the S5 R1 native
calibration wizard. No printer installation or Cura slicing is needed. Use a
glass plate and two suitable loaded cores. Both colors can be identical.
Contrast helps when reading the pattern. Material Station selection is currently
left to the printer UI. This procedure changes XY for the ordered installed
core pair only. It does not tune Z or send arbitrary G-code.

## Operator sequence

1. Call `printer_xy_calibration_status`. Review identity, readiness, blockers,
   current indexes, active and saved millimeters. Show each position, side,
   core/nozzle, printer material and operator-reported color. Compare the
   returned Cura configuration from the planning call with the printer.
   Resolve missing or inconsistent material information before starting.
2. Ask for physical clearance, both loaded materials and a secured glass plate.
   The reference sheet stays **outside**. The wizard heats, moves, prints its
   own pattern and temporarily zeros the offsets. Keep the original readings.
3. For **each** action below, call `confirm_xy_calibration` with action and
   its exact fields. This only prepares a review. Show the action, effects,
   current and proposed values, offer a fresh physical camera snapshot and
   obtain explicit human approval. Repeat the same action and fields in
   `printer_xy_calibration_execute` with the one-use confirmation_token,
   approval_confirmed true and snapshot_choice viewed, declined or unavailable.
   Tokens expire in five minutes. Never infer approval from a previous step.
4. Read status after each action. During printing and cooldown the host can call
   status with wait_seconds up to 30 and repeat while monitoring. Relay
   operator_notification when the step changes. This is a client-driven
   notification, with no background daemon. Never advance on timeout.
   A dropped connection means unknown state. Inspect again before acting.

| Action | Required fields besides action | Native stage and effect |
|---|---|---|
| start | bed_is_clear=true, both_materials_loaded=true | Idle, no pending jobs or warnings. Start native pattern. |
| removed | glass_removed=true | REMOVE_GLASS_PLATE after cooldown. Confirm actual removal. |
| on_sheet | glass_on_sheet=true | PLACE_PLATE_ON_SHEET. Confirm physical comparison setup. |
| apply | x and y | X_OFFSET enters X then Y only after verified X. At Y_OFFSET it requires matching X and sends only Y. |
| finish | x, y, clean_glass_installed=true | XY_OFFSET_CALIBRATED. Verify readings, clean glass and reinstall with clips secured before approval. |
| abort | none | Request native abort of the active XY wizard before the final step. No general print abort. |

At the removal prompt tell the user **The pattern is complete. Follow the
printer prompt to remove the cooled glass with the printed lines still attached.
Lay it on the XY calibration sheet outside the printer. Report the best-aligned
signed X and Y line numbers.** A scan is unnecessary. See
[UltiMaker's reference instructions](https://support.ultimaker.com/s/article/1667411154180).

## Verification and recovery

Readings range from -20 to +20 in steps of 0.5. Show both readings and
proposed millimeters before approving the pair. The native scale is 3/41 mm
per index unit. The wizard receives signed decimal index values. Compare
the wizard indexes, active right-core offsets and the on-disk preference
values keyed by left serial, right serial and slot 1. Never edit the file.
Supply both expected x and y on a fresh status call after finishing. Require
saved_verified true and both verified_axes true. This confirms the current
stored values, not physical alignment or persistence across a future reboot.

The latest pre-start baseline is saved locally under ~/.cura-mcp/xy/ by
host, ordered pair and boot identity. It is historical context, including
when a start attempt failed. A manually started wizard may lack a baseline.
Normal cancellation can restore the old values only at supported native
steps. Check status against the recorded baseline after abort. Never assume
rollback on a disconnect or force a write to restore a missing value.

Changes are sequential. A timeout, false transition_verified, warning,
changed printer state or missing disk match needs inspection. Never replay
the pair blindly. If X was saved, review both readings again before sending
only Y. Do not operate the touchscreen concurrently with MCP writes. The
native interface has no atomic compare-and-send or multi-axis transaction.
If a step is unavailable remotely use the native screen after inspecting it.

Live S5 checks covered idle status and comparison of existing saved values.
Wizard motion, printing, correction and abort were tested with fixtures only.
