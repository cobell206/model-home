# Capture and calibration

Use a private directory per storey inside the owner's `inputs/`. Obtain permission before scanning. Remove readable papers, screens, portraits and personal effects from view. Make a field sketch of door swings, stairs, ceiling changes and two independent measured lengths. Include wall thickness and sill heights.

## Phone depth data

Walk slowly around the perimeter with overlap and return to a known corner. Capture stairs separately when possible. Check that `rgb.mp4`, `depth/`, `confidence/`, `odometry.csv` and `camera_matrix.csv` belong to the same session. Check timestamps, frame count, intrinsics, image rotation, depth units and invalid-depth codes. Look for jumps in camera poses and regions of missing depth, especially glass.

Use a private fusion tool to combine valid depth, aligned color and poses. Discard distant and low-confidence points. Inspect a downsampled plan projection, a vertical slice and a height histogram. Choose the intended walking surface if there are multiple peaks. Save the raw-to-level transform with the fused mesh. Record a second transform from the leveled mesh to the plan using two nonparallel walls and a distinctive corner. Apply only that second transform to a leveled mesh. Check a withheld doorway and a far wall for scale drift, reflection and vertical offset. Record residuals privately.

## Drawings and manual measurements

Record revision, floor, units, crop and orientation independently for each drawing. For a horizontal reference of length L metres from pixels a to b, set scale to L / |b − a|. With origin (u₀,v₀) on an upright raster, convert pixels using x = (u − u₀) × scale and y = (v₀ − v) × scale. Rotate into project axes as needed. One foot is 0.3048 m. Check another dimension perpendicular to the first. Overlay room polygons and inspect the section before tracing details.

With plans alone, measure ceiling heights, openings and any undocumented changes. With scans alone, use wall planes and at least one independent length check. Prefer recent measured evidence for current conditions and approved drawings for proposed conditions. Label guesses privately.

Phase one starts at calibrated dimensions. Trace the result into project Python modules. Fusion, drawing extraction and automatic registration are separate tasks. An optional private comparison accepts an already registered self-contained, uncompressed, Y-up GLB in local viewer coordinates (x, z, −y). See [the data format](data-format.md).
