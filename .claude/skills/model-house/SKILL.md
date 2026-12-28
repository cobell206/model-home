---
name: model-house
description: Build or revise a private procedural house model from phone depth scans, drawings, measurements and photos. Set up the computer and guide a non-technical owner from first questions to sharing. Compare current and proposed floors, test furniture and finish choices, bake lighting, verify the static viewer and prepare a privacy-reviewed release.
---

# Model a house

Work in small pieces. Start with one measured room, one opening and a walkable view. Prove the scale and placement before detailing the rest of the house.

When someone is new, go in this order: set up the computer, have the first conversation, coach the capture, then model, check and share. Talk in plain words, one step at a time, and do the technical work for them.

## Set up the computer for them

Say first that this is a one-time setup, usually 20 to 40 minutes, mostly waiting for downloads. All times here are rough and depend on the computer and connection.

1. Check what they have: `uname -sm`, `sw_vers -productVersion`, free space with `df -h .`, then `git --version`, `uv --version`, `python3.11 --version`, `node --version` and `ls "/Applications/Google Chrome.app"`. Allow several gigabytes of free space.
2. The tested setup is a Mac with Apple silicon (`Darwin arm64`). See [other computers](#other-computers) for anything else.
3. Tell them what is missing and ask before each install. Some installers need their password or a click, which they do themselves. Never ask them to type a password into the chat.

| Missing | How | Rough time |
| --- | --- | --- |
| git | `xcode-select --install`, then they confirm the dialog | 5 to 15 minutes |
| uv | The official installer from [uv's documentation](https://docs.astral.sh/uv/getting-started/installation/) | 1 minute |
| Python 3.11 | `uv python install 3.11` | 1 minute |
| Node 22 or newer | The official installer from [nodejs.org](https://nodejs.org) | 3 minutes |
| Chrome | Its official download page; they drag it to Applications | 3 minutes |

4. Follow [Install once](../../../docs/setup.md#install-once) from the repository root (5 to 15 minutes). If `python3.11` is not on the PATH, use `"$(uv python find 3.11)" -m venv .venv` and the same for `.venv-render`. Each new shell may forget an activated environment, so call `.venv/bin/python` directly.
5. Prove it works with the demo. Building takes seconds, baking (computing the light) a minute or two, packing and testing under a minute each.

```sh
for step in build bake pack test; do
  .venv/bin/python -I -m housekit "$step" --project projects/demo || break
done
.venv/bin/python -I -m housekit serve --project projects/demo
```

6. Run `serve` in the background, open `http://127.0.0.1:8000/` for them (`open` on a Mac) and give a short tour: walk through a room, switch to Plan, tap a blue marker, open a door, measure a wall. Ask what they would like their own home to do. Stop the server afterwards.

### Other computers

Windows and Linux are untested. Say so before starting. The differences to expect are the environment paths (`.venv\Scripts\python.exe` on Windows), the `BLENDER` line in `.env`, how Chrome and Node are installed and found, and the battery command. An Intel Mac is also untested, and the lighting package may have no build for it. Check that both environments install before asking the person to spend time capturing their home.

## First conversation

Keep it friendly and short. Ask a couple of questions at a time and skip what they have already told you.

- **Purpose:** selling or renting (a listing), planning a remodel, or keeping a record?
- **The home:** house or condo, which floors, roughly how many rooms, and which matter most?
- **What they have:** a floor plan (PDF or a photo of it), measurements, room photos, a phone scan, listing photos? Ask whether they may use pictures someone else took; listing photos usually belong to the photographer.
- **Audience:** only themselves, family and contractors, or anyone with the link?
- **Privacy:** anything that must be left out or disguised, such as a safe, children's rooms, the view or the front of the house?

Then recommend a starting point: the condo template for one floor or a listing, the two-storey template for several floors or before-and-after. Offer a short plan with rough times, for example:

| Stage | Their time | Your time |
| --- | --- | --- |
| Photos and measurements, or a scan | 30 to 90 minutes a floor | |
| First walkable room, to check scale | 10 minutes to review | under an hour |
| All rooms, doors and windows | answering questions | a few hours |
| Furniture and finishes | choosing | a few hours |
| Lighting, checks and sharing | a final review | under an hour |

Say that these are estimates and that a rough version comes early.

## Coach the capture

Read [capture and calibration](../../../docs/capture.md) and walk them through it one room at a time. Most useful first: wall lengths, ceiling height, then the position and size of each door and window. A floor plan still needs a couple of real measurements to set its scale. A scan is optional.

After each batch, look at what they sent and say exactly what is missing or unclear. Store it in their project's `inputs/`, one folder per floor.

## Turn a scan into a mesh

Each capture folder holds `rgb.mp4`, `depth/`, `confidence/`, `odometry.csv` and `camera_matrix.csv`. Do a quick pass first, look at `plan.png`, then run the full one. A full floor can take several minutes and a few gigabytes of memory.

```sh
.venv/bin/python -I tools/fuse_scan.py "$PROJECT/inputs/ground" "$PROJECT/inputs/ground-fused" --stride 10 --voxel 0.03
.venv/bin/python -I tools/fuse_scan.py "$PROJECT/inputs/ground" "$PROJECT/inputs/ground-fused"
```

The results are `scan-full.ply` (metres, Z up, floor at zero, main walls square to X and Y), `plan.png` (a top view with metre ticks) and `scan-alignment.json`. Check the floor height first. With stairs or split levels, pick another value from `floor_candidates` and pass it as `--floor`. Doubled or smeared walls mean the phone lost its place: capture again. Then follow [align before modeling](#align-before-modeling), starting at the plan registration, since the mesh is already leveled.

## Share it

Before anything leaves their computer, run `housekit test`, complete the [release review](#release-review), and ask them to confirm the audience and destination. Then explain the options in plain words, using [sharing](../../../docs/sharing.md): a Claude artifact if their Claude app offers it, GitHub Pages, or another static web host. Share only the contents of the project's `build/site/`.

## Establish scope

1. Read the repository instructions, setup, model contract, change checklist, privacy guidance and project registry. Use the installed commands and file paths they describe. Check each tool's help before relying on a flag.
2. Identify the requested floor, version, design decision, evidence you may read, files you may edit, resource limits and audience. For a revision, start from the existing state and skip unrelated intake.
3. Keep the real project separate from the public demo. Put evidence, derived scans, scratch renders, trace caches, logs and test output in private directories outside the served tree. Use neutral IDs throughout.
4. Confirm the model and render interpreters are separate. Read docs/setup.md and docs/data-format.md. Keep machine paths in .env. Use Python 3.11 and the separate render environment. Check the capture decoder only for video tasks, and the browser and local modules only for viewer tasks. Respect offline, battery and concurrency limits.
5. Use the demo to learn unfamiliar conventions. Never use another household's geometry, choices, people or private files as starter data.

## Start a new project

For a new model, read docs/templates.md. Choose the one-level condo for a listing or the two-storey house for version comparisons. From the kit root run one command with a fresh private destination. For someone else's home, use a folder outside the repository, such as `~/ModelHomeProjects/my-home`, in place of the `projects/` paths below.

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
2. Fuse Stray Scanner captures with `tools/fuse_scan.py`, which filters by confidence and distance. The kit's models start from calibrated dimensions. Save the raw-to-leveled transform. Downsample the mesh before repeated fitting. Inspect a vertical slice and confirm the walking surface is at local zero.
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
