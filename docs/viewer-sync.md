# Viewer synchronization

Every project uses the same four files in `viewer/`. The pack step copies these files and the required local runtime modules into a fresh site. Repack older sites to update both the viewer and its manifest. The [site format](data-format.md) describes the project settings.

## Reference snapshot

The source directory had no Git metadata. SHA-256 identifies the inputs used for the port on 2026-12-27.

| File | SHA-256 |
| --- | --- |
| app.js | `3eab6b433e1e5aaa4636e4a60e6fa26aa5f5fba0547e7e712c1903c640b78c41` |
| index.html | `f9ab9a96e54df54838d873f5639615a1b8b22229e3136295f4a823abd030e2e5` |
| style.css | `638c1f5de9bae893e353adb041b733790fcbc4ffc981c8b5f5c1675b61c0db99` |

## What to keep in sync

- Compare the shaders, render passes, input handlers, picker, measurements, panel and responsive controls by function or selector. Keep the manifest reader, local imports, project-specific storage keys and file loading in the kit.
- The desktop renderer uses filmic tone mapping, bloom, ambient occlusion, moving contact shadows, room reflections and planar mirrors. The display controls offer light beams and animated grass on capable hardware. Phones and devices without floating-point render targets skip expensive passes.
- The exterior stacks the project's floor meshes at their registered elevations. The active floor supplies the walk mask. Project geometry supplies the roof, ground and plantings. The grass shader and blade generator use the same configured tree positions.
- `scene.js` constructs scale mannequins and identifies lawn and lamp faces within shared texture batches. Keep project fixtures, personal assets, private paths and location data out of viewer code.
- The pack step in `engine/housekit/__main__.py` keeps a runtime file list. Check it when changing imports. Only scan projects need the mesh loader and decoder.

## Regression checks

After [packing](setup.md), run each project separately. The runner serves a temporary loopback site, rejects external requests, opens a fresh page for each group and checks browser errors. It reads the staged project ID, floors, states and option metadata. The fixture table in `tests/browser/templates.mjs` supplies known door IDs and clearance points for the examples.

```sh
node tests/browser/interact.mjs projects/templates/condo/build/site projects/templates/condo/build/shots
node tests/browser/interact.mjs projects/templates/house-2storey/build/site projects/templates/house-2storey/build/shots
node tests/browser/interact.mjs projects/demo/build/site projects/demo/build/shots
```

Append group names to narrow a run. The standard groups are `floors switching walk probes people scans outdoors grass options finishes pick measure access dark phone fallback`. Multi-floor projects add `stacked`. The three examples add `hover doors`. Use `sale` separately for a single-state Walk listing. Groups check that unavailable controls stay hidden. A positive scan test needs a private stage with a registered mesh. Adapt fixture-specific coordinates and expected lengths for other projects.

Inspect the 3D and Walk images, the phone panel and the measurement labels. Check that doors clear their openings, choices update walk space, probes finish after a floor transition and the browser requests scan files only after selection.
