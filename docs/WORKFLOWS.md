# Cura workflow examples

These requests assume a connected Cura instance and an MCP client. See the
[deployment guide](DEPLOYMENT.md) for file staging and setup. Each example
stops before upload.

## Try a slice without printing

Copy the [sample STL](../examples/comparison-sample.stl) into your staging folder.
Start with an empty build plate.

> Load comparison-sample.stl and compare 0.15 mm and 0.20 mm layers using the
> current printer profile. Show the print time and material estimates side by
> side. Leave the printer queue untouched.

Check that both slices produced usable toolpaths and nonzero estimates. Compare
the same region in each [rendered preview](RENDER_SNAPSHOTS.md) to judge whether
the finer layers justify the extra time.

## Check a two-color job before printing

Open a project with parts assigned to two extruders.

> List the parts assigned to each extruder. Compare the configured cores and
> materials with the S5 report. Show the sliced paths with extruder 1 in red
> and extruder 2 in green, including the supports and prime tower. Flag any
> mismatches and stop before upload.

Preview colors identify the intended assignments. Check the physical spools
when the printer reports a generic material or omits the color.

## Reprint selected parts from a saved assembly

Use a copy of a multi-part project with individually selectable objects.
Substitute the names and quantities from your assembly.

> Keep two brackets and four spacers on one plate. Preserve their orientation
> and per-part settings. Check for overlaps, slice and save as
> replacement-parts.3mf. Leave the original file and printer queue untouched.

Check the saved part count and review the first layer before printing.
