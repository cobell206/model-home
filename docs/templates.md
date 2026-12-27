# Start from a template

Both projects are fictional. Each is a complete model with a small draft lighting budget. The [original demo](../projects/demo) still works at `projects/demo`.

| Template | What to try |
| --- | --- |
| [Two-storey house](../projects/templates/house-2storey/project.toml) | In Today, open the kitchen door from the dining room. Select Proposed to remove the dividing wall and try an island or a wall run. Switch to Upper and choose ocean or terracotta tile in the bath. |
| [Condo](../projects/templates/condo/project.toml) | Start in Walk, open the glazed door to the balcony and look out at the city. Switch between a sofa and two armchairs. One floor and one state keep both selectors hidden. |

The house has a porch, planted yard, living room, dining room and kitchen below a landing, study, bedroom and bath. A straight stair aligns with the upper opening. Use the floor buttons to change levels. In Upper 3D, select **Roof** to see the gable roof and full-height exterior walls on that floor. **Reset view** returns to the cutaway. The Scale figures are anonymous.

The condo has an entry, bath, bedroom with closet and a combined living room and kitchen. It has no stairs, figures or scan. The skyline is visible in Walk. The balcony and house porch are walkable. The yard is scenery.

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

The staged project ID selects the fixture. Append group names to limit checks to `floors`, `doors`, `walk`, `options`, `phone` or the house's `finishes`. For a private copy, adapt the coordinates and assertions from `tests/browser/templates.mjs` in private storage.
