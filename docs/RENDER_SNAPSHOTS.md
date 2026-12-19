# View-only model and sliced-toolpath snapshots

`cura_render_snapshot` adds an offscreen virtual camera to the MCP surface in
server source 0.1.18 with companion plugin 0.1.16. Server 0.1.20 and plugin
0.1.17 add a separate `sliced_toolpath` representation. It returns a PNG and the exact
resolved view parameters. It does not attach a camera to the live scene, change
the active view, transform a model, slice, upload or contact the printer.

The authenticated loopback command is `POST /v1/commands/render_snapshot`;
use the existing bridge connection/token transport. The MCP tool wraps it as
a read-only image operation. Existing `cura_snapshot` remains fixed isometric;
`cura_screenshot` still captures the displayed Cura window.

## Camera controls

All vectors use **Cura scene/world XYZ in millimeters, with Y up**. For the
configured S5 scene the bed center is `[0, 0, 0]`. These are not G-code XYZ;
convert printer/camera coordinates explicitly before supplying them.

| Parameter | Meaning |
|---|---|
| `representation` | `model_geometry` (default) or `sliced_toolpath` (plugin 0.1.17). |
| `layer`, `minimum_layer` | Inclusive native layer markers for sliced mode; default whole slice, including raft. |
| `target_mm` | Reference/look-at point. Defaults to model-bounds center. |
| `azimuth_deg` | Orbit around Y: 0 from +Z, 90 from +X; default 45. |
| `elevation_deg` | Angle above bed plane: +90 top-down, -90 below; default 30. |
| `roll_deg` | Rotate camera up toward its right axis; default 0. |
| `distance_mm` | Camera-to-target orbit distance; defaults to fit at zoom 1. |
| `camera_position_mm` | Exact virtual camera location instead of orbit angles/distance. |
| `projection` | `perspective` (default) or `orthographic`. |
| `zoom` | Magnification, 0.05–20, default 1; does not scale the model. |
| `fov_y_deg` | Perspective vertical FOV before zoom, 5–120 degrees; default 45. |
| `ortho_height_mm` | Orthographic vertical span before zoom; default fits bounds. |
| `width`, `height` | Integer PNG dimensions, 64–2048 each; default 640 x 480. |

In perspective mode zoom changes field of view at a fixed requested distance.
Orthographic zoom changes view span; distance alone does not change apparent
size. Do not combine exact camera position with azimuth/elevation/distance, or
projection-specific parameters with the wrong projection. Invalid/nonfinite,
unknown or oversized requests are rejected by both the MCP and plugin.

Example orbit around the center of a sphere whose center is 23 mm above bed:

```json
{
  "target_mm": [0, 23, 0],
  "azimuth_deg": 135,
  "elevation_deg": 20,
  "roll_deg": 0,
  "distance_mm": 120,
  "projection": "perspective",
  "fov_y_deg": 45,
  "zoom": 1.5,
  "width": 800,
  "height": 600
}
```

For exact camera placement, supply `camera_position_mm`, `target_mm` and optional
roll/FOV without orbit angle/distance fields. Top/bottom pole views are supported
without a singular up vector. Images are not automatically cropped/recentered,
so a deliberate target/zoom can leave geometry outside the frame.

## Color references (server 0.1.21 / plugin 0.1.18)

Sliced-toolpath mode offers three independent color schemes:

| `color_scheme` | Reference |
|---|---|
| `feature_type` | Cura line-type colors distinguish supports, walls, skin, infill and adhesion. Default. |
| `extruder` | Per-extruder tones, including each tool's supports and other deposition. Uses Cura display colors unless an intended palette is supplied. |
| `uniform` | One shared tone across the part and all helpers, for silhouette/growth comparison. |

An explicit intended two-color palette looks like:

```json
{
  "representation": "sliced_toolpath",
  "color_scheme": "extruder",
  "extruder_colors": ["#FF0000", "#008000"],
  "layer": 60
}
```

Index 0 is printer position 1; index 1 is position 2. Every deposited tool must
be covered by an explicit palette; unknown colors are not silently invented.
For a single-tone reference use `color_scheme: uniform` and optionally
`uniform_color: #B0B0B0`. Color arguments require sliced-toolpath mode. These
rendering choices never change tool assignments, material profiles or G-code.

Metadata records the scheme, supplied palette/source and used extruder indices.
An intended palette is not proof of loaded filament; generic Cura materials may
have misleading display colors. Manual same-tool color changes at a pause are
not inferred automatically. Compare expected color **regions/contrast**, allowing
for illumination, shadows, translucent filament, camera exposure and white
balance. Uniform mode remains useful when color identity is unknown. Feature
colors are diagnostic labels and must not be mistaken for actual filament.

## Comparison limits and validation

Choose the reference explicitly:

- `model_geometry`: the bare full model, using Cura display colors, without
  generated support or other toolpaths.
- `sliced_toolpath`: all deposited paths in the selected layer range, including
  walls, skin, infill, support, support interfaces, brim/raft and prime tower
  **where the slice contains them**. Uses Cura's native 3D bead shader and line-
  type colors. Travel moves, the live head and permanent bed hardware are omitted.
  GUI visibility filters cannot silently hide support in this mode.

For example, after a finished slice and loading Preview:

```json
{
  "representation": "sliced_toolpath",
  "minimum_layer": 0,
  "layer": 60,
  "azimuth_deg": 135,
  "elevation_deg": 20,
  "distance_mm": 120,
  "width": 800,
  "height": 600
}
```

Omit both layer fields for the complete slice; default first layer preserves
negative raft markers. Use the verified native marker, not a percentage-derived
layer guess. If Preview data is not loaded, select `cura_navigate` with `view:
preview`, allow it to load, then retry. Missing/stale slices or invalid ranges are
rejected instead of falling back to a bare model. Legacy OpenGL or slices beyond
the bounded renderer limit require the native Preview screenshot fallback.

The response includes the slice SHA-256, active build plate, inclusive layer
range, feature segment counts and whether support is actually present. This
hash describes Cura's current slice **before export post-processing**. A script
that changes deposition paths can invalidate the reference; match the actual
job/toolpath before making physical comparisons. This is a visualization of
planned deposition, not an exact physical extrusion simulation or a parser of
arbitrary final G-code. Missing support in the job is not invented by rendering.
The default camera fit uses model bounds; a large brim/tower can require a wider
view or an explicit target/distance. Report clipping rather than treating it as
missing deposition.

For support-heavy prints use `sliced_toolpath` as the primary expected outline.
The bare model remains useful as a separate view of the intended part. If support
obscures the actual part, report that surface as unobservable. Native GUI Preview
plus `cura_screenshot` remains a fallback; check its feature filters explicitly.

A matching view also needs real camera calibration/pose, bed height, model
transform and current job/layer alignment. This endpoint does not estimate them,
correct lens distortion or expose an arbitrary off-center principal point. A
chosen camera pose is not automatically certified as physically calibrated.
Verify the workspace matches the active job before comparing images.

Offline checks cover orbit math, pole/roll stability, zoom, exact positions,
parameter validation, numeric projection clip planes/FOV, a mocked detached-camera
render and authenticated MCP transport. On December 18, server 0.1.19 and plugin
0.1.16 were installed and checked against Windows Cura 5.14.0. Three live PNG
captures passed foreground-pixel checks: orbit perspective (44,342 pixels), rolled
orthographic (99,856), and exact-position perspective (18,032), at 640 by 480.
The scene and configuration revisions stayed unchanged. The model's display color
is not physical filament verification.

The initial live check caught blank/tiny output despite successful transport.
Uranium 5.14's projection helpers place depth translation in the last row; the
endpoint now builds explicit row-major OpenGL matrices for Qt instead, without
patching Cura. Numeric tests check near/far clipping and the requested field of
view. This is why HTTP/MCP success alone is insufficient rendering validation.

Linux/macOS live OpenGL checks for this endpoint remain unverified. Reconnect the
MCP client to discover new tools, and restart Cura after plugin installation.
Installation refuses a running Cura instance and backs up the previous plugin.

The final installed 0.1.20/0.1.17 check also passed full-slice and through-layer-60
arbitrary-camera renders with support/interface/adhesion present, at 47,131 and
38,957 foreground pixels. An unsliced request was rejected. Offline range checks
cover inclusive upper bounds, index offsets, negative raft markers and missing/
reversed selections. The current sphere has no prime tower or infill; live
rendering of those features and other platforms remains unverified.

Live Windows 5.14 color validation used a temporary two-extruder slice: red/green
regions appeared, swapped palette regions exchanged, uniform mode was achromatic,
and incomplete tool palettes were rejected. The model and configuration revisions
stayed unchanged across captures. The original single-sphere project was restored.
Other-platform color rendering remains unverified.
