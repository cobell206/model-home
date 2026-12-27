# Start from a template

Both projects are fictional. Both use the [furniture and fixtures catalogue](catalog.md) and standard lighting settings of 24 texels per metre, 32 samples and a 1024 pixel atlas limit. The [original demo](../projects/demo) still works at `projects/demo`.

| Template | What to try |
| --- | --- |
| [Two-storey house](../projects/templates/house-2storey/project.toml) | In Today, open the kitchen door from the dining room. Select Proposed to remove the dividing wall and try an island or a wall run. Switch to Upper and choose ocean or terracotta tile in the bath. |
| [Condo](../projects/templates/condo/project.toml) | Start in Walk, open the glazed door to the balcony and look out at the city. Switch between a sofa and two armchairs. One floor and one state keep both selectors hidden. |

Hover over a blue dot to see the item and its current choice. Click or tap the dot to try a change. **Options** lists the choices by room, including items outside the view. Selections stay in this browser.

## Two-storey house

| Version | Item | Choices |
| --- | --- | --- |
| Ground, Today and Proposed | Sofa fabric | Rust or Deep blue |
| Ground, Today and Proposed | Base cabinets along the cooking wall, including the dishwasher panel | Original (walnut in Today, dark green in Proposed), Sage or Ivory |
| Ground, Proposed | Kitchen layout | Island or Wall run |
| Upper, Proposed | Bath tile | Ocean or Terracotta |

| Kitchen | Living room |
| --- | --- |
| [![Kitchen](images/house-2storey-kitchen.webp)](images/house-2storey-kitchen.webp) | [![Living room](images/house-2storey-living.webp)](images/house-2storey-living.webp) |

| Primary bath | Driveway and carport |
| --- | --- |
| [![Primary bath](images/house-2storey-bath.webp)](images/house-2storey-bath.webp) | [![Driveway and carport](images/house-2storey-front.webp)](images/house-2storey-front.webp) |

**In the viewer**

| 3D overview | Plan |
| --- | --- |
| [![3D overview](images/house-2storey-3d.webp)](images/house-2storey-3d.webp) | [![Plan](images/house-2storey-plan.webp)](images/house-2storey-plan.webp) |

[Wall measurement](images/house-2storey-measure.webp) · [On-model picker](images/house-2storey-picker.webp)

[Kitchen in Walk](images/house-2storey-walk-kitchen.webp) · [Living room in Walk](images/house-2storey-walk-living.webp) · [Bath in Walk](images/house-2storey-walk-bath.webp)

| Island | Wall run |
| --- | --- |
| [![Island](images/house-2storey-before.webp)](images/house-2storey-before.webp) | [![Wall run](images/house-2storey-after.webp)](images/house-2storey-after.webp) |

The ground floor has a concrete drive and timber carport beside the entry, a stone fireplace and library beside the stair, and a cooking wall with a six-burner range and built-in refrigeration. From the sidewalk, look for the serviceberry beside the curved bed of boxwood, hydrangeas, grasses, hostas and purple salvia. Follow the walk onto the porch or around the parked vehicle. Proposed removes the dining partition. Choose the stone island with four stools and a prep sink or a wall counter with a microwave. The two layouts share the room lighting. Upstairs the bath has a freestanding tub, floating double vanity, heated towel rail and an open curbless shower. Try the two tile finishes or open the laundry portholes on the landing. Outside combines both storeys under a standing seam roof.

Look under the entry bench for shoes, then follow the shelves past the reading chair. Both kitchens have a coffee station, cookbooks and drying dishes. In Proposed the board and knife move with the layout choice. The bedroom has a blanket with a turned edge and a sweater on the bench. The study holds a laptop, pens and a noticeboard. Look for folded laundry under the landing window. Walk around the vehicle to a sheltered patio with herbs, a table for two, string lights and a bicycle.

## Condo

The first view looks across the dining table toward the balcony. All three choices are in **Living + kitchen** on Main, Today.

| Item | Choices |
| --- | --- |
| Curtains by the balcony | Natural, Teal or Coral |
| Dining set, including the chair frames | Walnut, Light ash or Ebonized |
| Living room | Sofa or Armchairs |

| Living room and kitchen | Bedroom |
| --- | --- |
| [![Living room and kitchen](images/condo-living.webp)](images/condo-living.webp) | [![Bedroom](images/condo-bedroom.webp)](images/condo-bedroom.webp) |

| Bath | Balcony at dusk |
| --- | --- |
| [![Bath](images/condo-bath.webp)](images/condo-bath.webp) | [![Balcony at dusk](images/condo-balcony.webp)](images/condo-balcony.webp) |

**In the viewer**

| 3D overview | Plan |
| --- | --- |
| [![3D overview](images/condo-3d.webp)](images/condo-3d.webp) | [![Plan](images/condo-plan.webp)](images/condo-plan.webp) |

[Wall measurement](images/condo-measure.webp) · [On-model picker](images/condo-picker.webp)

[Living room in Walk](images/condo-walk-living.webp) · [Kitchen in Walk](images/condo-walk-kitchen.webp) · [Bedroom in Walk](images/condo-walk-bedroom.webp)

| Sofa | Armchairs |
| --- | --- |
| [![Sofa](images/condo-before.webp)](images/condo-before.webp) | [![Armchairs](images/condo-after.webp)](images/condo-after.webp) |

[Watch the seating change and walk through the room](images/condo-tour.mp4) (silent MP4).

The condo combines deep teal, pale veneer, walnut and warm stone. A panelled refrigerator and oven tower end the kitchen run. The induction surface, concealed dishwasher and undermount sink face a two-seat stone waterfall island. Look for the bar cart beside the dining table. The lounge faces a sideboard and abstract print. The bedroom has a fitted wardrobe. Try the inward-opening glass screen of the curbless shower and look for the heated rail opposite the floating vanity. The balcony has a cafe table, chairs, planters and a view of the procedural skyline. The balcony and house porch are walkable.

## Make a private copy

Follow [setup](setup.md) once. From the kit root, with the model environment active, choose one command and supply a new directory.

```sh
python -I -m housekit new --from templates/condo projects/my-flat
python -I -m housekit new --from templates/house-2storey projects/my-house
```

The command copies the registry, floor modules, palette and furniture sources. It creates an empty `inputs/` and a fresh public project ID for browser preferences. It excludes generated files and private evidence. An existing destination is refused. Keep private projects outside the repository or directly under the ignored `projects/` paths. The two templates and demo are tracked.

## First edits

1. In `project.toml`, set a neutral title, units, sunlight, eye heights, initial mode and ordered floors. Keep the generated ID. The first state on the first floor opens first.
2. In `floors/<id>.py`, start with the outer outline and one room. Edit openings, lights and `F.eye` together. Update the stair cut, upper hole and rail when moving the flight. The balcony and porch add polygons to `F.exterior_walk` outside the walls.
3. Adapt `furniture.json`, the designs in `furniture/` and their walking footprints. Keep group IDs, active states and choice tags aligned with the floor code. The house kitchen changes geometry and clearance. Its bath changes only the tile material. The condo combines seating and finish choices in a single state.
4. Set colors in `mats/`. The examples use [procedural surfaces](asset-provenance.md). Review the [model contract](model-contract.md) and [privacy checklist](privacy.md) before adding anything personal.

Build the copy before detailing it. Choose **one** assignment in your shell.

- For the condo, run `PROJECT=projects/my-flat`.
- For the house, run `PROJECT=projects/my-house`.

Then run the same commands for either copy.

```sh
python -I -m housekit build --project "$PROJECT"
python -I -m housekit bake --project "$PROJECT"
python -I -m housekit pack --project "$PROJECT"
python -I -m housekit test --project "$PROJECT"
python -I -m housekit serve --project "$PROJECT"
```

Open [the local viewer](http://127.0.0.1:8000/). Only serve the packed site. Follow the [change checklist](change-checklist.md) after edits.

## Check the examples

Use the same build through test commands above with `PROJECT=projects/templates/condo` or `PROJECT=projects/templates/house-2storey`. With the browser executable configured as in setup, run the matching command.

```sh
node tests/browser/interact.mjs projects/templates/condo/build/site projects/templates/condo/build/shots
node tests/browser/interact.mjs projects/templates/house-2storey/build/site projects/templates/house-2storey/build/shots
```

The staged project ID selects the fixture. Append [group names](viewer-sync.md#regression-checks) to target specific checks such as `floors`, `doors`, `walk`, `pick` and `phone`. For a private copy, adapt the coordinates and assertions from `tests/browser/templates.mjs` in private storage.

## Render stills

The [render script](../tools/render.py) builds directly from the Python model. With both Python environments from [setup](setup.md) ready, run these commands from the repository root. Use the render environment’s Python executable for `BLENDER`. No web bake or browser is needed.

```sh
python -I tools/render.py --project projects/templates/house-2storey --draft kitchen
python -I tools/render.py --project projects/templates/house-2storey
python -I tools/render.py --project projects/templates/condo
```

Supply camera names after the flags to render a subset. By default drafts go to `build/drafts/` at 512 × 320 and full stills go to `build/renders/` at 1600 × 1000 inside the project. Use `--out docs/images` when deliberately replacing this gallery. The script writes high-quality WebP files and prints elapsed seconds per image including compression, excluding shared model preparation. It runs one CPU render at a time with six threads, adaptive sampling up to 96 samples, denoising and AgX. Use `--threads 4 --samples 48` for a smaller budget. Sampling stops after 325 seconds even if the sample target is higher.

Each `[cameras.name]` table in `project.toml` selects a floor and state. Other storeys use the matching state when available and their first state otherwise. Options start at their defaults. Set `eye` and `target` in floor-local XYZ metres, `fov` in horizontal degrees and optional `exposure` in stops. Set `dusk = true` for a twilight sky with the sun off. Daylight uses the project sun and soft fill at the windows. Use `window_fill = false` for an exterior where that fill could light the facade. The stills trace lighting and reflections independently of the interactive viewer. Camera tables stay out of the public manifest. As with other registry edits, the web build checks the entire TOML file for changes.

### Capture the viewer

After packing the templates, set the browser executable as in [setup](setup.md). The [capture script](../tests/browser/showcase.mjs) uses the tour’s test camera controls and real buttons. It answers browser requests from local staged files only. These commands replace the viewer screenshots in the gallery.

```sh
node tests/browser/showcase.mjs projects/templates/house-2storey/build/site docs/images
node tests/browser/showcase.mjs projects/templates/condo/build/site docs/images
```

The optional silent movie requires FFmpeg with the `libx264` encoder and `filter_units` bitstream filter. Each run creates a fresh frame directory and MP4 under `build/` and leaves the gallery clip in place.

```sh
mkdir -p build &&
movie=$(mktemp -d build/movie.XXXXXX) &&
node tests/browser/showcase.mjs projects/templates/condo/build/site "$movie/frames" movie &&
ffmpeg -n -framerate 20 -i "$movie/frames/%04d.png" -an -c:v libx264 -crf 18 -pix_fmt yuv420p \
  -movflags +faststart -bitexact -metadata:s:v:0 encoder= -bsf:v 'filter_units=remove_types=6' "$movie/condo-tour.mp4"
```
