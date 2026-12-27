# Asset provenance

| Asset | Source and rights status |
| --- | --- |
| Garden house | Original two-storey demo adapted locally. The dining set, wall removal, garden, porch, study, roof and layout variants use procedural geometry. |
| Condo | Invented dimensions, furniture, cushions, plants, geometric wall decoration and skyline built from local primitives. The skyline uses two rows of tinted planes over the generated sky. |
| Template materials | Original color values in each project’s mats directory plus the built-in palette. Only boards, tile and cloth use texture maps. All other surfaces use solid colors. |
| Demo geometry, palette and furniture | Invented for this repository. Distribution depends on the owner's pending license choice. |
| boards | Original periodic plank seams, row tones and sine grain in engine/housekit/materials.py. |
| tile | Original square grid with recessed joints in the same module. |
| cloth | Original periodic crossed weave in the same module. |
| Texture detail | Seeded noise and finite differences of generated heights. Red and green encode tangent relief. Blue reserves roughness. No external pixels. |
| Daylight | Analytic gradient, ground and directional lobe generated from the configured sun. |
| State lightmaps, direction and shade | Locally computed from the invented floor geometry and analytic lighting. |
| Scale figures | Anonymous procedural primitives generated in viewer/scene.js. |
| Viewer runtime | Pinned local JS dependency declared in package.json. Pack includes its upstream LICENSE notice next to the selected modules. Preserve that notice. |

All generated demo and template surfaces share the pending repository licensing decision. There are no downloaded texture libraries, scanned surfaces, private images, imported fonts, reference artworks or externally sourced environments in the example. No rights to third-party materials are implied. Record source, license, attribution and redistribution terms for every addition before use.
