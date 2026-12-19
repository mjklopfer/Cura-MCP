# Guidance for applications controlling Cura and the printer

The MCP exposes readback and action capabilities. A third-party application
should guard those controls before using them, with the end user deciding which
confirmation or automation policy to enable. The recommendations below concern
the application's handling and user interface; they are not a requirement to
copy one particular dialog or always interrupt an authorized workflow.
Built-in request/state checks are described separately below.

See the [audited Cura prompt catalog](CURA_PROMPT_CATALOG.md) for native job
overrides, saved-project overrides, support recommendations and printer-side
acknowledgements, including current coverage limits.

Bed-clear and material-substitution acknowledgements specifically require
explicit user approval before execution. The application chooses its interface,
but these two actions must not silently execute under a general automation
preference. Offer a fresh printer-bed camera snapshot for either review; viewing
is optional. Execution requires `approval_confirmed: true` and `snapshot_choice`
(`viewed`, `declined`, or `unavailable`) in addition to the exact one-use token.

For future dialog-control endpoints, provide a read-only inspection operation
before the action operation. Return the dialog identity, message, available
choices, and named parameters with current and proposed values where applicable.
The application should use that readback to inform the user before applying its
chosen confirmation policy. Document unavailable parameters explicitly rather
than implying that a generic OK acknowledgement includes a parameter review.
These are implementation requirements for future dialog controls, not a claim
that every Cura or printer dialog is currently exposed through the MCP.

## Show current and proposed values before applying overrides

Cura's native project override summary is a useful model: show the current
value and the incoming/proposed value, then offer a deliberate choice to apply
the override or keep the current setup. Include the affected printer/nozzle,
materials, profiles, temperatures and support settings when they change.
Do not present only an opaque action name or a generic OK button.

`cura_project_review` reads a staged native 3MF project without importing it.
It reports current and incoming configurations, changed settings with
`current_value`/`incoming_value`, support changes, the source SHA-256 and current
configuration revision. Use `offset`/`limit` and `next_offset` for additional
pages. Saved formulas are labeled as expressions and are **not evaluated** by
the review helper; do not present them as verified effective numeric values.

The consuming application can show that comparison, then use existing staged
file loading controls. `open_as_project` imports the saved native setup;
`open_as_model` loads geometry while retaining the current printer/profile
settings. A read-only review is not itself approval to import. If an application
uses the review as a guard, it should check that the source hash/current
configuration still match before acting. The review detects configuration or
scene changes while it is collecting values; it does not automatically bind
an existing load token to that review or force the application to use it.

## Report material mismatches, preserve deliberate user override

The printer can report the wrong loaded material even when the operator has
selected the correct type on its screen. Show the job's required type, the
printer-reported type and the operator-confirmed actual type side by side.
Call out a mismatch specifically and explain that accepting it does not adjust
the job's temperature/profile. Allow the user to proceed deliberately instead
of making material-type equality an unconditional prohibition.

`printer_prompts` provides readback for recognized material warnings. The
acknowledgement capability exposes `allow_material_type_mismatch: true` for
that deliberate override, alongside the actual loaded-material assertion.
The application chooses how to obtain explicit approval and must also show
`cura_configuration` material/core readback alongside the printer's report.
The endpoint does not independently verify the physical spool or mandate a
particular UI. Missing Cura information must be disclosed, not guessed.

## Honor explicit no-support intent

When the user explicitly requests no supports, a Smart Support/3D Model
Assistant recommendation should normally be declined or dismissed. It is a
recommendation, not permission to enable support. Do not silently turn support
on because a model has overhangs. Explain the tradeoff for a deliberately
support-free experiment and verify the final toolpath contains no support.

An application can read `cura_diagnostics` and `cura_settings`; approved
`set_settings` controls are available when the user chooses a change. The
existing `cura_navigate` `dismiss_messages` action closes visible messages;
read them first because this action is not limited to a support recommendation.
There is no new generic dialog-clicking or blanket-warning-dismissal endpoint
in this release. A future targeted dialog control should expose its text and
parameters and apply the same explicit-intent handling.

## Treat bed-clear as an acknowledgement with a physical precondition

The endpoint clears a workflow message after the plate was physically cleared;
it cannot clear the plate itself. The application's selected guarding policy
should establish that the finished print and debris are removed before passing
`bed_is_clear: true`, and should make clear that the next queued print may start.
This is especially relevant to a false/stale cleanup message.

## What is enforced by this implementation

| Check | Location |
|---|---|
| Staged paths, short-lived exact-request tokens and one-use acknowledgement | MCP implementation |
| Recognized native prompt, job/step/warning identity and last-moment recheck | Printer acknowledgement adapter |
| Explicit execution approval and snapshot-choice assertions for both acknowledgements, including legacy bed-clear | MCP implementation |
| Material/core readback from Cura; invalidation when that review changes | Prompt tools |
| Explicit flag for a material-type mismatch, with mismatch details in the result | Prompt plan/action protocol |
| Current/incoming project parameter readback without importing or evaluating formulas | Project review endpoint |
| Confirmation UI and whether to use project-review readback as a guard; explicit user approval remains required for these two printer acknowledgements | Third-party application/end user |
| Actual spool identity, physical plate clearance and acceptable print settings | Operator/application assertion; not independently sensed by these endpoints |

When extending these controls, preserve readback before action, allow informed
user decisions, avoid broad unrelated-error clearing and document which guards
are built into the endpoint versus recommended to the integrating application.
