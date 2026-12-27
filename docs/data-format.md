# Project and site format

## Trusted input

Use [the demo registry](../projects/demo/project.toml) as a complete example. Keep IDs stable, lowercase and beginning with a letter, with digits and underscores allowed. Avoid reserved object properties and `options`. Use a unique project ID for browser-local selections.

| Input | Meaning |
| --- | --- |
| `project.toml` | Required project id, display title, sun vector toward the light in plan space and ordered floors. Optional units metric or imperial, mode 3d, plan or walk, eyes in metres and figures flag. |
| `[bake]` | Density in texels per metre, positive samples and maximum atlas side in pixels, a multiple of 16 between 128 and 4096. |
| `[[floors]]` | Each table carries id, public label, elevation in metres and an ordered states map of id to public label. First floor and first state start the tour. |
| `floors/<id>.py` | Trusted function build(state) returning a new floor. See the [model contract](model-contract.md). |
| `mats/*.json` | Additional material rows keyed by unique material ID. |
| `furniture/*.py` | Trusted design functions, ITEMS and FOOT. |
| `furniture.json` | Required object. Use {} for a house without options or placements. See the [demo choices](../projects/demo/furniture.json). |
| `inputs/` | Private evidence. Excluded from the public build. |

A placement has unique id, draw key (defaults to id), x, y, rot and optional z. The optional states map disables placements with false. A placement's option object specifies group and choice. Each group in options declares id, label, floor, active states, default and choices with id and label. Material groups add kind `material` and map original to replacement material IDs via each choice's mats. A tagged row requires every choice in its `group:choice&group:choice` expression.

## Viewer settings

Set the top-level fields before any TOML tables. The floor order and the state order within each floor determine both button order and the initial selection. A matching state ID carries across floors. Otherwise the viewer selects the destination's first state. A selector with one choice hides automatically.

| Project field | Default and behavior |
| --- | --- |
| `title`, `sun` | Required. The title appears in the browser tab. Supply the direction toward the sun as a three-component vector above the horizon. The bake and runtime use the same normalized vector. |
| `solar_time` | Optional decimal hour from 0 up to 24, excluding 24. Labels the light beams control with the time of the bake. Changing this label alone leaves the sun direction unchanged. |
| `mode`, `units`, `eyes` | Defaults are `"3d"`, `"metric"` and `[1.6]`. Set `units = "imperial"` for feet and inches in Walk and measurements. Legacy `"m"` and `"ft"` are accepted. |
| `figures`, `figure_heights` | Off by default. When enabled, the default mannequins stand 70 and 64 inches tall. Supply a list of whole inches to change their number and sizes. |
| `[height]` | `min` and `max` default to 54 and 78 inches, expanded to include `default`. Imperial starts at 72 inches (6′0″), with one-inch steps and labels every six inches from 4′6″ to 6′6″. Metric derives the default from the first eye height plus 11.5 cm, rounded to an inch, with 1 cm steps and labels every 10 cm. The packed height values are whole inches or centimetres respectively. The viewer remembers each unit system separately. In TOML use whole inches from 12 to 108 for either system. |
| `[outside]` | `enabled` defaults to true when the palette has the lawn material. The default `lawn` material ID is `"grass"`, the default `label` is `"Outside"` and `floor` defaults to the floor with the lowest elevation. |
| `outside.bounds`, `outside.grade` | Optional framing rectangle `[xmin,ymin,xmax,ymax]` in plan metres. Defaults to the base geometry's bounds. Sky ground level defaults to zero relative to the outside floor. Model the actual yard surface and its extent in that floor. |
| `outside.eye`, `outside.trees` | Optional `[x,y,yaw]` on the walk mask. The viewer otherwise looks for a walkable porch and falls back to the floor start. Each tree entry `[x,y,radius]` shades and thins the lawn. Defaults to an empty list. Model tree geometry separately. |

Use the `cover` layer for a roof. Outside assembles full storeys. Plan isolates the active floor. With Outside enabled, lower storeys remain visible under 3D and Walk views. Give walkable decks a polygon in `F.exterior_walk`. A lawn by itself is scenery.

Private scan comparison is opt-in. Set top-level `private = true` and add `scan = "survey"` inside a floor to stage `inputs/survey.glb`. Use only trusted self-contained assets with no external dependencies. Use floor-local metres with GLB coordinates (plan X, height, negative plan Y), vertex colors or embedded textures. The viewer loads the mesh on request. Remove both settings and repack a new public build after rebaking. Never upload a private stage.

## Static output, schema 1

Only `build/site/` is served. It contains four viewer files, local runtime modules with notice and `data/`. The public manifest contains schema, project id, title, mode, units, normalized sun, `solarTime`, `eyes`, `figures`, `figureHeights` (empty when disabled), `height`, `outside`, `surfaces`, ordered floor records and file sizes in bytes. Surface roles identify grass and luminous faces by texture and encoded tint. Give those materials distinct signatures. State records carry id, label and asset key. An optional floor scan adds a version only when the corresponding file is listed. No private input paths or credentials belong in the manifest.

For asset key K, load K.pack.json first and K.json as fallback. The first row is metadata including scale, position quantum q, bounds, cut, room labels and polygons, eye, exposure, outline, walls, heights, low clearances, mirror planes, walk polygons, door poses, options and alternate obstacles in `optFoot`. Following rows batch one layer, texture, choice and moving door. Raw JSON holds base64 little-endian arrays.

| Field | Components per vertex | Type |
| --- | --- | --- |
| p | 3 | signed 16 times q metres |
| nr | 3 | normalized signed 16 |
| uv | 2 | float 32 repeat coordinates |
| t | 2 | normalized unsigned 16 atlas coordinates |
| c | 4 | bytes for tint and metal/gloss |
| l | 4 | bytes for vertex light and selector |
| f | 3 per triangle | unsigned 32 indices |

PKB1 wraps gzip in a one-string base64 JSON array. Decompressed bytes begin with ASCII PKB1, a little-endian 32-bit padded header length, UTF-8 JSON rows padded with spaces and the binary payload. Each array becomes an offset and size in bytes relative to the payload. Arrays start on eight-byte boundaries. Pack and test independently decode every row.

K-light.webp contains square-root encoded irradiance. Square normalized RGB and multiply by metadata scale. K-dir.webp contains biased signed light directions at half resolution. K-shade.json holds the 15 cm moving-shadow grid, with signed byte direction v, softness s and floor light e. The viewer uses the light and direction maps for surface shading and reads the grid to light moving objects and place their shadows. The texture registry, surface pairs and environment are generated locally.
