# Three project setups

Start with a [template](templates.md) in a private repository or ignored folder. Give it a neutral ID and replace all demo measurements. Supply project.toml, floors, furniture.json, mats, furniture designs as needed and a private inputs directory. Set top-level settings before the first floor table. Repeat the table per storey.

## Current home

Use a single measured state per floor. Keep evidence and discrepancies private. Set an independent eye height even without figures.

```toml
id = "studio"
title = "Studio"
sun = [0.5, -0.4, 0.7]
eyes = [1.55]
mode = "plan"

[[floors]]
id = "main"
label = "Main"
elevation = 0
states = { current = "Today" }
```

This example works with the [studio factory](model-contract.md) saved as `floors/main.py` and `{}` in `furniture.json`. Private scan comparison is optional. See [capture](capture.md).

## Sale

Start with the single-state pattern above, set `mode = "walk"` and `figures = false`, and omit scan settings. Choose a clear initial eye position and yaw for each floor. Keep one curated arrangement for a fixed tour, or offer staging choices as in the condo template. The state switcher disappears automatically. Check every navigable room, window and opening. For final lighting, raise density and samples only after verifying a draft and budgeting the cost. Review the layout for disclosure risks.

For a second browser fixture, use the exact Studio example with the sale settings above. Keep its title, state and eye height. After packing, run `node tests/browser/interact.mjs "$PROJECT/build/site" "$PROJECT/build/shots" sale` with the project and browser paths set in the shell. This checks single-state Walk startup, hidden controls and raw loading without browser decompression.

## Remodel

Use `states = { current = "Today", remodel = "Proposed" }` on changing floors. Put the desired initial version first. Unchanged levels can use a single entry. Share builders between versions for elements that stay put. Use placement options when geometry or walking clearance changes and material options for fixed geometry with shared light. The demo has both kinds. Version choices are local to the browser. Use the checklist to keep exports synchronized.

For any setup, publish the contents of the reviewed `build/site/` as a single static directory over HTTP with correct JS, JSON, CSS and WebP content types. Relative imports support hosting below a path prefix. Review [privacy](privacy.md) first.
