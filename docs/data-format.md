# Project and site format

## Trusted input

Use [the demo registry](../projects/demo/project.toml) as a complete example. Keep IDs stable, lowercase and beginning with a letter, with digits and underscores allowed. Avoid reserved object properties and `options`. Use a unique project ID for browser-local selections.

| Input | Meaning |
| --- | --- |
| `project.toml` | Required project id, display title, sun vector toward the light in plan space and ordered floors. Optional units m or ft, mode 3d, plan or walk, eyes in metres and figures flag. |
| `[bake]` | Density in texels per metre, positive samples and maximum atlas side in pixels, a multiple of 16 between 128 and 4096. |
| `[[floors]]` | Each table carries id, public label, elevation in metres and an ordered states map of id to public label. First floor and first state start the tour. |
| `floors/<id>.py` | Trusted function build(state) returning a new floor. See the [model contract](model-contract.md). |
| `mats/*.json` | Additional material rows keyed by unique material ID. |
| `furniture/*.py` | Trusted design functions, ITEMS and FOOT. |
| `furniture.json` | Required object. Use {} for a house without options or placements. See the [demo choices](../projects/demo/furniture.json). |
| `inputs/` | Private evidence. Excluded from the public build. |

A placement has unique id, draw key (defaults to id), x, y, rot and optional z. The optional states map disables placements with false. A placement's option object specifies group and choice. Each group in options declares id, label, floor, active states, default and choices with id and label. Material groups add kind `material` and map original to replacement material IDs via each choice's mats. A tagged row requires every choice in its `group:choice&group:choice` expression.

Private scan comparison is opt-in. Set top-level `private = true` and add `scan = "survey"` inside a floor to stage `inputs/survey.glb`. Use only trusted self-contained assets with no external dependencies. The viewer loads the mesh on request. Remove both settings and repack a new public build after rebaking. Never upload a private stage.

## Static output, schema 1

Only `build/site/` is served. It contains four viewer files, local runtime modules with notice and `data/`. The public manifest contains schema, project id, title, mode, units, normalized sun, eye levels, anonymous figures flag, disabled dog capability, ordered floor records and file sizes in bytes. State records carry id, label and asset key. A single-state floor hides the version selector. No private input paths or credentials belong in the manifest.

For asset key K, load K.pack.json first and K.json as fallback. The first row is metadata including scale, position quantum q, bounds, cut, room labels and polygons, eye, exposure, walk polygons, door poses, option tags and alternate obstacles. Following rows batch one layer, texture, choice and moving door. Raw JSON holds base64 little-endian arrays.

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

K-light.webp contains square-root encoded irradiance. Square normalized RGB and multiply by metadata scale. K-dir.webp contains biased signed light directions at half resolution. K-shade.json holds the 15 cm moving-shadow grid, with signed byte direction v, softness s and floor light e. The simplified viewer uses the light and direction maps. The grid is exported for later dynamic shading. The texture registry, surface pairs and environment are generated locally.
