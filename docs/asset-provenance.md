# Asset provenance

| Asset | Source and rights status |
| --- | --- |
| Garden house | Original two-storey demo adapted locally. The dining set, wall removal, garden, porch, study, roof and layout variants use procedural geometry. |
| Fitted kitchen, suite and yard | Original procedural casework, equipment, bath fittings, firebox, paving and carport. The vehicle uses the local procedural vehicle module. No imported imagery. |
| Household objects and textiles | Original local geometry in catalog_living and catalog_furniture. Profile sweeps, folded sections, coloured volumes and generated leaves use the existing procedural finishes. Stationery and book covers have no text. The repository licensing decision applies. |
| Apartment fittings and patio | Original local induction deck, stone panels, heated rail, lighting, planters, reel and bicycle. Built with the existing geometry tools and local material palette. No external source files or attribution requirements were added. |
| Condo | Invented dimensions, furniture, cushions, plants, geometric wall decoration and skyline built from local primitives. The skyline uses two rows of tinted planes over the generated sky. |
| Template materials | Original color values in each project’s mats directory plus the built-in palette. Procedural textures and relief use the generators in engine/housekit/textures.py. |
| Demo geometry, palette and furniture | Invented for this repository. Distribution depends on the owner's pending license choice. |
| [Catalogue](catalog.md) | Geometry adapted locally from the owner’s procedural furniture and fixture code. This includes upholstery grids and welts, bedding fields, towel sweeps, turned sanitary ware, laundry controls and doors, espresso components, joinery and sink profiles. Furniture arrangements and artwork are original. The repository licensing decision applies. |
| boards and veneer | Seeded periodic grain warped by multiple scales of interpolated noise. Flooring adds staggered seams and independent board tones. |
| tile and brickwork | Original square and running bond grids with edge roll, recessed grout and seeded glaze variations. |
| cloth and silk | Original crossed threads with fine grain and optional directional fibres. |
| mineral | Procedural veins following distorted periodic contours in a mottled base. |
| brush and lime | Original directional brushing and fine plaster noise. |
| lap and garden | Periodic overlapping siding courses and seeded granular foliage or lawn cover. |
| Texture detail | Seeded noise and finite differences of generated heights. Red and green encode tangent relief. Blue reserves roughness. No external pixels. |
| Daylight | Analytic gradient, ground and directional lobe generated from the configured sun. |
| State lightmaps, direction and shade | Locally computed from the invented floor geometry and analytic lighting. |
| Scale figures | Anonymous procedural primitives generated in viewer/scene.js. |
| Viewer runtime | Pinned local JS dependency declared in package.json. Pack includes its upstream LICENSE notice next to the selected modules. Preserve that notice. |

All generated demo and template surfaces share the pending repository licensing decision. There are no downloaded texture libraries, scanned surfaces, private images, imported fonts, reference artworks or externally sourced environments in the example. No rights to third-party materials are implied. Record source, license, attribution and redistribution terms for every addition before use.
