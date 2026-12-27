---
name: model-house
description: Build or revise a private procedural house model from phone depth scans, drawings, measurements and photos. Compare current and proposed floors, test furniture and finish choices, bake lighting, verify the static viewer and prepare a privacy-reviewed release.
---

# Model a house

Work in small pieces. Start with one measured room, one opening and a walkable view. Prove the scale and placement before detailing the rest of the house.

## Establish scope

1. Read the repository instructions, setup, model contract, change checklist, privacy guidance and project registry. Use the installed commands and file paths they describe. Check each tool's help before relying on a flag.
2. Identify the requested floor, version, design decision, evidence you may read, files you may edit, resource limits and audience. For a revision, start from the existing state and skip unrelated intake.
3. Keep the real project separate from the public demo. Put evidence, derived scans, scratch renders, trace caches, logs and test output in private directories outside the served tree. Use neutral IDs throughout.
4. Confirm the model and render interpreters are separate. Read docs/setup.md and docs/data-format.md. Keep machine paths in .env. Use Python 3.11 and the separate render environment. Check the capture decoder only for video tasks, and the browser and local modules only for viewer tasks. Respect offline, battery and concurrency limits.
5. Use the demo to learn unfamiliar conventions. Never use another household's geometry, choices, people or private files as starter data.

## Start a new project

For a new model, read docs/templates.md. Choose the one-level condo for a listing or the two-storey house for version comparisons. From the kit root run one command with a fresh private destination.

```sh
python -I -m housekit new --from templates/condo projects/my-flat
python -I -m housekit new --from templates/house-2storey projects/my-house
```

Set PROJECT to the copy. Keep its generated ID and empty inputs directory. Work only in the copy. Replace the title, floor registry, measurements, openings and initial eye first. Reconcile the options and footprints when changing the plan. Remove fictional details unsupported by the evidence. For one level and one state, verify both selectors stay hidden. For a remodel, verify each choice in its active state.

## Collect and reconcile evidence

- Inventory drawings by floor, revision, current or proposed state, units, scale and crop. Use a labeled dimension for calibration and an independent dimension for validation. Record uncertain wall thicknesses privately.
- For each phone capture check `rgb.mp4`, `depth/`, `confidence/`, `odometry.csv` and `camera_matrix.csv` or the documented equivalents. Confirm frame pairing, timebase, depth units, image orientation and intrinsics before fusion.
- Use authorized photos as local references for materials, fixture shape and placement. Avoid exporting pixels from reference pictures. Keep a short private table of measured, inferred and unknown dimensions.
- For current conditions prefer recent, registered measurements over outdated images. For proposed positions follow the approved drawing revision. Use specifications for finishes. Resolve discrepancies by checking another independent feature. Ask about conflicts that would materially change the design.
- If scans are absent, trace calibrated plans and use measured heights. If plans are absent, build from aligned wall planes and known dimensions. Without reliable scale, mark the model provisional and avoid precise clearance claims.

## Align before modeling

1. Inspect a sparse plan projection, height histogram and camera path. Look for tracking jumps, missing coverage and multiple floor peaks. Select the intended floor explicitly when stairs or split levels confuse the fit.
2. Use separate private tools to fuse with confidence and distance filters. The kit starts from calibrated dimensions. Save the raw-to-leveled transform. Downsample the mesh before repeated fitting. Inspect a vertical slice and confirm the walking surface is at local zero.
3. Use metres with X right and Y up on the plan, Z vertical. Set the origin and orientation for this project. Keep each storey's finished floor at local Z = 0 and store its stacking elevation separately.
4. Calibrate every sheet independently. Convert feet using 0.3048 metres per foot and account for image rows increasing downwards. Record a separate leveled-mesh-to-plan matrix. Apply it once to an already fused mesh.
5. Register two nonparallel wall runs and an asymmetric landmark such as a stair corner. Check another doorway and a distant wall that were excluded from the fit. Look for a quarter turn, reflection, scale drift or vertical offset.
6. Open the plan overlay and a section. Record residuals in metres and weak areas. Resolve systematic errors before moving individual rooms. Preserve the original evidence.

## Build floors and rooms

- Register each floor in project.toml. Provide floors/<id>.py with build(state) returning a fresh floor. Share the unchanged room code across versions. Keep project dimensions in floor and room modules. Give matching features stable IDs across variants.
- Draw the outside outline and closed interior `Room` polygons with heights, materials and labels. Leave wall thickness between room polygons. Use the space between rooms and outline for walls.
- Create an `Opening` per door, window or passage. For axis `x`, the span runs along X and `at` is Y. Specify sill, head and depth. Check both wall faces are cut where required.
- Construct `Floor(outline, rooms, openings)` before attaching a swinging leaf with `F.leaf(opening, hinge, swing, angle)`. Verify the pivot, opening side, closed fit, handle clearance and maximum swing.
- Model stairs, voids, soffits and sloping ceilings explicitly. Set the storey elevations in the registry. Select floors independently. Block stair footprints and voids. Set safe eye positions and inspect `F.walk()` against `F.obst`.
- Attach fixtures with `F.put`. Add lights with `F.light` or the project's light-only API. Check directional window portals, daylight orientation and room exposure. Avoid duplicate lights behind fittings.
- Keep outward normals, shared edges and clean joins. Separate overlapping surfaces by at least a millimetre. Use the top layer for features hidden in cut view. Make a mirror one flat inward-facing reflective surface and put glazing on the glass layer.
- Run `build` and inspect each state's walk-region count for unexpected disconnections. Check polygons, openings, normals, materials and triangle counts.
- For a draft, record the original `[bake]` values in the private copy's `project.toml`. Try lowering `density` to 14 and `samples` to 12. Run the normal bake, pack and test commands. Bake processes all states and has no draft or single-state flag. Inspect Plan, Walk and 3D against the evidence. Fix reversed faces, floating objects and blocked passages. Restore the original settings and repeat bake, pack and test for final lighting.

## Furniture, options and finishes

Build each design in its own module. Work in metres, centered laterally, back at Y = 0, front toward +Y and feet at Z = 0. A compact example follows the project's item registry convention.

```python
def bench(m, w=1.2, d=0.40):
    m.box(-w/2, 0, 0.40, w/2, d, 0.45, "seat")
    for x in (-w/2 + 0.05, w/2 - 0.10):
        m.box(x, 0.03, 0, x + 0.05, d - 0.03, 0.40, "support")

ITEMS = {"bench": ("bench", {})}
FOOT = {"bench": (-0.60, 0, 0.60, 0.40)}
```

- Register both materials in mats/*.json and the design in furniture/*.py. Update `FOOT` if dimensions change. In `furniture.json`, place the entry under the floor's key. Give it a unique lowercase ID, design key, X, Y, rotation and applicable states. Check that the transformed footprint matches the visible piece.
- For a wall facing +Y use 0 degrees, for −Y use 180, for +X use −90 and for −X use 90. Allow walking across rugs. Block solid furniture once.
- Give each material a unique key in its module palette. Specify texture key or empty string, hex tint, gloss and metal flag. Set repeat size in metres and align UV origins across tiles. Use only the procedural surface keys in the model contract.
- Define each option with an ID, label, floor, states, default and choices. Tag each alternative placement with its group and choice. For built-in geometry use `with option(F, group, choice) as draw` and guard the drawing with `if draw`. Include only that choice's obstacles.
- For a finish use `kind: material`, add a `mats` mapping per choice and wrap fixed surfaces in `with finish(F.m, group)` before the finish resolver runs. Keep geometry and walk footprints unchanged.
- The build command checks each pick and the export model. The bake command includes every alternative. Check the default, every alternate, return to default, invalid saved choices, door clearance and walking. Confirm irrelevant states hide the controls.

For example, this placement disappears when the user selects the empty choice. Merge these entries into the existing lists. Register the floor and state first.

```json
{
  "options": [
    {"id": "seating", "label": "Seating", "floor": "lower", "states": ["remodel"],
     "default": "bench", "choices": [{"id": "bench", "label": "Bench"}, {"id": "empty", "label": "Empty"}]}
  ],
  "lower": [
    {"id": "entry_seat", "draw": "bench", "x": 2.0, "y": 0.2, "rot": 0,
     "states": {"current": false, "remodel": true}, "option": {"group": "seating", "choice": "bench"}}
  ]
}
```


## Rebuild and verify

From the kit root with the model environment activated, set PROJECT to the trusted project directory. Run one heavy job at a time.

```sh
python -I -m housekit build --project "$PROJECT"
python -I -m housekit bake --project "$PROJECT"
python -I -m housekit pack --project "$PROJECT"
python -I -m housekit test --project "$PROJECT"
python -I -m housekit serve --project "$PROJECT"
```

Build validates the registry and geometry. Bake creates the textures, sky, raw state data, atlases and shade grids. All declared states are lit serially. Pack creates a fresh build/site with raw and PKB1 state data. Run pack and test after every bake. Viewer-only edits need pack and test. Runtime picks need only interaction checks. Read docs/change-checklist.md for details.

For the original templates use the browser commands in docs/templates.md. For the fictional demo, use the grouped browser runner with CHROME set in the shell. For another project replace the synthetic coordinates and expected controls in a private test fixture.

```sh
python -I -m unittest discover -s tests -v
node tests/browser/interact.mjs projects/demo/build/site projects/demo/build/shots floors doors walk
```

Other groups include options, finishes, measure, hover, access and phone. Run the relevant groups, open the screenshots and inspect layout, lighting, collisions, units, errors and unexpected requests. Verify raw and packed files agree.

## Release review

Follow docs/privacy.md. Review every staged file and alternative, including decoded data. Exclude identifying details, scans, private documents, brands, personal images, likenesses, scratch files and local paths. Confirm the audience may see the layout. With explicit authorization publish only the approved site with its dependency notices. Preserve the previous release. Otherwise stop at a local candidate.

## Delegate with a written brief

Use helpers when authorized. Give each one disjoint write access and the minimum approved inputs. Keep shared registry edits, heavy jobs, integration and publication with one coordinator unless explicitly assigned. Do not send private evidence to external services.

```text
Goal and state     Build one bench design for the lower-level option.
Read               Model contract, approved dimensions and palette.
Write              One design module, its palette and a private preview folder.
Contract           Back-center origin, metres, ITEMS, FOOT, unique material keys.
Budget             Agreed triangle cap, one preview at a time, no bake or publish.
Checks             Open two preview views, verify dimensions and footprint.
Return             Changed paths, triangle count, evidence, guesses and blockers.
```

For a floor brief include the coordinate transform, openings and shared wall boundaries. For a viewer brief include the manifest fields, expected interactions and assigned test groups. For a verification brief give read-only inputs and a private report path. Review the combined result and run the affected checks once.

Finish with changed paths, states rebuilt, tests and images inspected, assumptions, unresolved conflicts and publication status.
