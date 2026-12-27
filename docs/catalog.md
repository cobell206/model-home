# Furniture and fixtures

The catalogue modules ship as ordinary modules of the engine. All dimensions are metres. Give the builder a model or use `F.put` with a footprint as in the [model contract](model-contract.md). Most anchors are at the back centre with the room toward +Y. The tables below identify pieces with other anchors. Use a separate footprint for each object that blocks walking. Rugs, wall pieces and small objects on other furniture need none.

```python
from housekit import catalog_furniture as c, catalog_kitchen as k, catalog_bath as b

def furnish_room(F):
    F.put(c.sofa, 1.8, .21, 0, w=2.1, fabric="indigo",
          foot=(-1.05, 0, 1.05, .95))
    F.put(c.rug, 1.8, .99, 0, w=2.48, d=1.63)
    F.put(c.coffee_table, 1.8, 1.81, 0, foot=(-.52, -.31, .52, .31))
    F.put(c.books, 1.8, 1.81, 8, count=3, vertical=False, z=.4)
    c.pendant(F, 1.8, 1.81, ceiling=2.7, z=2.04)
```

Pass material IDs for colours. The catalogue supplies defaults in `materials.FINISHES`. A project may replace those rows in its own palette. Built-in `BASE` names are reserved. See [provenance](asset-provenance.md) for surface definitions. Width, depth and height are usually `w`, `d`, `h`. Use realistic furniture dimensions and keep the gaps for pulls, sockets, valves, window trim, door swings and walking separate from the nominal body size.

## Furniture, decor and lighting

Import `housekit.catalog_furniture`. Most functions take `m`. The functions marked with `F` use the floor to add lights or obstacles.

| Builder | Use |
| --- | --- |
| sofa | Piped track arms, block feet, crowned seat cushions and a leaning back with configurable fabric and welt. |
| armchair | Single upholstered chair with its own angled accent pillow. |
| recliner | High back, headrest, footrest and side control in a seated pose. |
| pad | Soft rounded cushion with adjustable puff, fabric and backward tilt. |
| pillow | Upright squashy throw pillow anchored at the base of its back. |
| chair | Four splayed legs, a curved crest rail and a padded dining seat. |
| stool | Counter-height version with a shorter back and metal footrest. |
| table | Centre-anchored pedestal with a round top or a rounded rectangle when d is supplied. |
| coffee_table | Low rectangular pedestal table with separate base and top finishes. |
| side_table | Centre-anchored round occasional table. |
| dining (F) | Table for four at x, y with chairs, settings, fruit bowl and walk masks rotated by angle. |
| desk | Writing table with tapered supports, pencil drawer and an open laptop. |
| pull | Horizontal or vertical round bar with two mounting posts at x, y, z. |
| dresser | Raised case with a configurable grid of handled drawer fronts. |
| nightstand | Two-drawer bedside case with a 54 cm top. |
| media | Three-bay console, plant and optional screen and soundbar. |
| bench | Entry seat with a padded top and low shoe shelf. |
| rug | Thin textile with double borders, end fringe and diamonds on larger sizes. |
| throw | Soft folded runner with dropped ends, placed at the top of the bedding. |
| duvet | Draped bed cover with a crowned surface, soft corners and an uneven hem in bed coordinates. |
| bed | Timber platform, upholstered channels, mattress, pillow layers, duvet, turned sheet and runner. |
| books | Unlettered volumes from the lower left, or a centred stack with vertical=False. |
| bowl | Footed ceramic or wood vessel with optional fruit, anchored at the centre. |
| plant | Tapered pot with soil, individual stems and arched leaves, anchored at the centre. |
| art | Framed abstract with hills or a geometric composition for phase above 4. |
| blind | Raised Roman shade anchored at its top edge above a window. |
| curtains | Drapes at the two ends of a rail, with optional shortened length above furniture. |
| lamp | Table lamp with a turned base, edged fabric shade and diffuser, centred on its support. |
| pendant (F) | Ceiling rose, cable, shade and downward emitter with adjustable height, radius and power. |
| sconce (F) | Wall plate, projecting arm, luminous globe and warm emitter in the given rotation. |
| door | Two-panel leaf with a pair of levers and three hinges for `F.leaf(..., style=c.door)`. |
| crown | Stepped cornice aligned with a wall of width w at ceiling height h. |
| slab | Rounded furniture board with eased top and bottom edges. |

## Kitchens

Import `housekit.catalog_kitchen`. Appliance anchors sit on the supporting floor, counter or shelf. For a wall run leave at least 4.32 m width, 80 cm depth including handles and 2.51 m height. The [condo](../projects/templates/condo/floors/main.py) shows the slab style and the [house](../projects/templates/house-2storey/floors/lower.py) shows framed fronts. For a tighter space, compose the individual modules.

| Builder | Use |
| --- | --- |
| kitchen | Complete straight run with refrigeration, prep, sink, dishwasher, cooking, backsplash, wall cabinets and small appliances. |
| island | Ribbed back, overhang, doors, drawers, worktop and fruit bowl with the storage toward +Y. |
| cabinet | Carcass and doors or drawers, recessed toe for bases, optional crown for uppers and optional open sink top. |
| shaker | Stepped inset panel or plain slab front with a bottom-centre anchor. |
| counter | Eased stone slab starting at its underside, with an optional opening polygon in local plan coordinates. |
| sink | Rounded bowl and drain below the rim at z=0, optional grate and matching cutout returned in local coordinates. |
| faucet | Arched mixer, lever, escutcheon and pull-down spray head. |
| fridge | Paired top doors, deep freezer drawer, vent and long bar handles. |
| dishwasher | Recessed plinth, fascia, dark indicator strip and bar pull. |
| cooktop | Four metal burner sets and individual grate arms on a dark deck. |
| range_oven | Freestanding oven, knobs, glazed window, hob, bottom drawer and folded dish towel. |
| hood | Tapered canopy, chimney, slotted extractor filter and task-light lenses. |
| microwave | Compact shelf appliance with a window, vertical pull and keypad. |
| wall_oven | Built-in oven with rack lines, controls, indicator and broad handle. |
| espresso | Single-group machine with gauges, portafilter, steam wand and slotted tray. |
| kettle | Tapered electric kettle with a lid, spout and loop handle. |
| toaster | Rounded twin-slot countertop toaster with a dial and lever. |
| cup | Centre-anchored coffee cup with handle and visible drink. |
| preparation | Pair of handled boards, pottery crock and wooden utensils. |

## Bathrooms and laundry

Import `housekit.catalog_bath`. Pass a unique key for each moving door. `shower` and `laundry` take `F, key, x, y, rot` directly. Stack a dryer at the washer's height using a second key and `dryer=True`. Only the bottom unit contributes a floor obstacle.

| Builder | Use |
| --- | --- |
| vanity | Floating cabinet, stone counter, inset basin, mixer and accessories on wider units. |
| mirror | Framed reflective quad with its bottom centre at the supplied height. |
| toilet | Contoured pedestal, layered lid, cistern and flush button. |
| shower (F) | Tiled corner enclosure with fixed return, inward-opening glass door, drain, mixer and rain head. |
| shower_valve | Mixer plate, lever, bent arm, rain head and spray nozzles. |
| tub | Apron tub with recessed bowl, waste, spout, tiled surround, fixed screen, rain head and towel. |
| towel | Folded textile with curved hems and woven bands centred on a rail along X. |
| towel_bar | Wall-mounted bar, flanges and a folded towel at the bar height. |
| hook | Short upturned hook on a round base plate. |
| laundry (F) | Compact front-loader with fascia, dial, rim, grip and separately swinging porthole. |

For a custom basin, use the same local offset for the sink and the cutout. See `vanity` for the translation and slab height. Check clearances with the [change checklist](change-checklist.md) after repositioning any hinged fixture.

## Fitted kitchen modules

The additional builders below live in `housekit.catalog_kitchen`. The [ground floor](../projects/templates/house-2storey/floors/lower.py) combines them. Dimensions are in metres. Allow 85 mm beyond the nominal depth for controls and handles. Use one footprint per run, including the stools where fitted.

| Builder | Placement and parameters |
| --- | --- |
| pro_range | Floor anchor. Default w 1.2192 (48 inches), d .711. Two glazed ovens, six sealed burners, three cast grids and a griddle. Choose steel and trim separately. |
| plaster_hood | Underside anchor. Set w, d and h to fill the space up to the ceiling. The metal band follows the curved plaster canopy. |
| pot_filler | Mount at the water supply on the slab face. The two folded arms extend toward local −X. Set reach and metal. |
| panel_cold | A .61 m integrated column. Place two with side=1 on the left in local coordinates and side=-1 on the right to pair the pulls. Adjust w, d, h, wood and metal. |
| glazed_cooler | Wine column with rows of bottles behind glass. Use h=.867 and rows=4 under a counter. Allow w ≥ .42, d ≥ .55. |
| steam_tower | Compact steam oven, warming drawer and storage. Match d, h, wood and metal to the cold columns. Use h ≥ 2.25 for tall units. |
| panel_dishwasher | Full-overlay door with a horizontal pull. Match w, d, h, wood and metal to the open-top cabinet beside it. Add a counter above. |
| workstation | Floor anchor. One slab, undermount bowl, ledges, drain grate, roll-up rack, board and pull-down mixer. Set underside z, thickness t and footprint w by d. Use prep=True for a smaller mixer without board or rack. Place over a cabinet with basin=True. |
| waterfall_island | Thick stone top with two matching end drops, prep basin, drawers, fluted back and a row of stools controlled by seats. Default footprint (-1.285, -.19, 1.285, 1.04). Allow .60 per stool between the .074 end panels. |
| task_strip (F) | Call with F, x, y, rot and width w under a wall cabinet. Set underside z and total power for the distributed light. |

## Vehicle

Import `housekit.catalog_vehicles`. Run `write_materials(project_root)` once in a new project. The two-storey example already includes the palette. Place `offroader` on the paving surface at the midpoint between the axles, nose toward local +Y. Use the same yaw for its footprint. Leave clearance beyond the body for side mirrors. The builder accepts colour, hardtop, spare, steps, rails and interior.

```python
from housekit import catalog_vehicles as vehicles

def park(F,x,y,yaw,grade):
    F.put(vehicles.offroader,x,y,yaw,z=grade,colour="slate",rails=True,
          foot=vehicles.FOOT["offroader"])
```
