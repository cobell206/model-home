# Start from a template

Both projects are fictional. Both use the [furniture and fixtures catalogue](catalog.md) and standard lighting settings of 24 texels per metre, 32 samples and a 1024 pixel atlas limit. The [original demo](../projects/demo) still works at `projects/demo`.

| Template | What to try |
| --- | --- |
| [Two-storey house](../projects/templates/house-2storey/project.toml) | In Today, open the kitchen door from the dining room. Select Proposed to remove the dividing wall and try an island or a wall run. Switch to Upper and choose ocean or terracotta tile in the bath. |
| [Condo](../projects/templates/condo/project.toml) | Start in Walk, open the glazed door to the balcony and look out at the city. Switch between a sofa and two armchairs. One floor and one state keep both selectors hidden. |

The ground floor has a concrete drive and timber carport beside the entry, a stone fireplace and library beside the stair, and a cooking wall with a six-burner range and built-in refrigeration. Walk from the sidewalk onto the porch or around the parked vehicle. Proposed removes the dining partition. Choose the stone island with four stools and a prep sink or a wall counter with a microwave. The two layouts share the room lighting. Upstairs the bath has a freestanding tub, floating double vanity, heated towel rail and an open curbless shower. Try the two tile finishes or open the laundry portholes on the landing. Outside combines both storeys under a standing seam roof.

Look under the entry bench for shoes, then follow the shelves past the reading chair. Both kitchens have a coffee station, cookbooks and drying dishes. In Proposed the board and knife move with the layout choice. The bedroom has a blanket with a turned edge and a sweater on the bench. The study holds a laptop, pens and a noticeboard. Look for folded laundry under the landing window. Walk around the vehicle to a sheltered patio with herbs, a table for two, string lights and a bicycle.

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
3. Adapt `furniture.json`, the designs in `furniture/` and their walking footprints. Keep group IDs, active states and choice tags aligned with the floor code. The house kitchen changes geometry and clearance. Its bath changes only the tile material. The condo demonstrates geometry choices in a single state.
4. Set colors in `mats/`. The examples use [procedural surfaces](asset-provenance.md). Review the [model contract](model-contract.md) and [privacy checklist](privacy.md) before adding anything personal.

Build the copy before detailing it. For the house set `PROJECT=projects/my-house`.

```sh
PROJECT=projects/my-flat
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
