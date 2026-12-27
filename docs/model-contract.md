# Model contract

Each floor module exports `build(state)` returning a fresh `Floor`. Use metres, X right on the plan, Y up the sheet, Z vertical, finished floor at zero. Elevation belongs in the registry. Yaw in degrees starts along +Y and increases toward +X. Use stable opaque room and option IDs.

```python
from housekit import Floor, Opening, Room

def build(state):
    room = Room("studio", "Studio", [(.2,.2),(4,.2),(4,3),(.2,3)],
                2.6, label=(2,1.5))
    win = Opening("x", (1,2.5), .1, .85, 2.2, "window")
    F = Floor([(0,0),(4.2,0),(4.2,3.2),(0,3.2)], [room], [win])
    F.eye = [2,2,180]
    F.light(2,1.5,2.6,1.3)
    return F
```

## Floors

Room polygons follow finished inside faces. Leave thickness between rooms and the outer outline. Keep polygons valid and disjoint. `Room.id`, `.poly`, `.pts`, `.h` and `.label` describe each room. For axis X the span runs along X and `at` gives wall center Y. Axis Y exchanges those roles. Use sill and head heights above the floor. Each ordinary opening must intersect two faces inside its tolerance. Use `kind="cased"` for a passage. Windows generate frames, glazing and light portals.

Call `F.leaf(opening, "lo", 1, 0)` after creating the floor for a closed door hinged at the low end and swinging toward positive cross-axis. Use `"hi"` or −1 for the opposites. Last argument gives the baked pose in degrees. The exporter samples nearby geometry to estimate swing limits. Verify clearance in every variant. Each `F.light(x,y,z,intensity)` makes a fitting and emitter. Give each state light or window sources.

A stair needs tread geometry, blocked walking area, ceiling cut and corresponding upper floor `holes` polygon. See the demo. The viewer selects one floor at a time. `F.walk()` returns exterior rings with any interior exclusions after a 17 cm inset. `F.obst` holds blocked polygons. Check `F.eye = [x,y,yaw]` against furniture and moving leaves.

For an open porch or balcony, append a plan polygon to `F.exterior_walk`. Model the deck separately and connect it to a floor-height opening. Keep the polygon inside the rails. The [templates](templates.md) demonstrate both cases.

## Geometry and materials

`F.m.box(x0,y0,z0,x1,y1,z1,mat,skip="")` accepts omitted faces f, b, l, r, t, d (−Y, +Y, −X, +X, top, bottom). `quad(O,U,V,w,h,mat)` and `face(poly,O,U,V,mat)` use perpendicular unit vectors with outward normal U × V. Texture UVs are metres. Align tile origins with `uv0`. Use `prism`, `lathe`, `tube`, `cyl`, `loft`, `sdf` or `mesh` for shaped objects. Use `with m.at(x,y,z,rot)` to compose placements. Separate overlapping faces by at least a millimetre. Large planar charts receive baked lightmaps. Subdivide long thin parts for vertex lighting.

Default wall cut is 1.9 m. Use the top layer for parts that go away in cut views. Use one inward-facing quad for mirror metadata and thin boxes on layer `glass` for glazing. Walk renders live planar reflections. Other reflective surfaces use room probes.

The built-in palette uses reserved keys in `materials.BASE` and replaceable [catalogue finishes](catalog.md) in `materials.FINISHES`. Add unique rows in `mats/*.json` as `[texture, "#rrggbb", gloss, metal]`. Use gloss from 0 through 1 and metal 0 or 1. For the texture, supply an empty string or a key from `textures.PERIOD`. The [provenance table](asset-provenance.md) describes each generator. The repeat lengths in metres apply along the U and V directions.

## Furnishings

Design functions take the model first. Work with back-center at (0,0,0), front toward +Y. Use `F.put(fn,x,y,rot,foot=(x0,y0,x1,y1))`. Rotate by 0, 180, −90 or 90 for rooms facing +Y, −Y, +X or −X. Omit footprints for rugs. Each `furniture/*.py` defines `ITEMS = {"bench": ("bench", {})}` and optional `FOOT = {"bench": (-.6,0,.6,.4)}`. The key links both registries. Supply the named function in that file.

Placements and active options live in `furniture.json`. The loader furnishes after the factory returns. For built-ins use `with option(F, group, choice) as draw:` and draw only if true. Include that choice's obstacles inside the block. Mark fixed materials with `with finish(F.m, group):`. Geometry alternatives have separate footprints. Finish variants reuse the same light and walk space. See [the demo](../projects/demo/furniture.json).
