# Local setup

Use a shell in the repository root. The reference setup uses Python 3.11, Blender 5.0.1 through its separate `bpy` wheel, Node 22.12 or newer with npm, and an installed Chrome executable for tests. Use a browser with WebGL 2. The CPU worker uses two render threads. Set aside space for two Python environments and the bake scratch arrays. No capture software is needed for the demo. The [scan fusion tool](capture.md#phone-scan-optional) decodes video with the FFmpeg on your PATH, or else the one installed with the Python packages.

## Install once

The render environment needs exactly Python 3.11 (the `bpy` wheel is built for it). If `python3.11` is not on your PATH, install it first, for example with `uv python install 3.11` (then use the path `uv python find 3.11` prints) or `brew install python@3.11`.

```sh
python3.11 -m venv .venv
python3.11 -m venv .venv-render
.venv-render/bin/python -m pip install -r requirements-render.txt
.venv/bin/python -m pip install -e .
npm install
cp .env.example .env
. .venv/bin/activate
```

Skip the copy if you already have a private configuration. The Python CLI reads simple `KEY=value` lines from the working directory's `.env`. Shell variables take precedence. Use absolute paths when working elsewhere. `BLENDER` points at the render environment's Python executable by default. A background renderer executable with bundled numerical modules is an alternate path. The separate interpreter is the tested route. Leave the numerical libraries in their respective environments.

Node reads `CHROME` and `HOUSEKIT_MODULES` from the shell. Python's `.env` loader does not export them to other commands. Export the browser executable and, if reusing dependencies outside the checkout, the same `node_modules` directory used for packing.

## Build and view

```sh
python -I -m housekit build --project projects/demo
python -I -m housekit bake --project projects/demo
python -I -m housekit pack --project projects/demo
python -I -m housekit test --project projects/demo
python -I -m housekit serve --project projects/demo --port 8000
```

Open [the loopback site](http://127.0.0.1:8000/). Stop serving with Ctrl+C. The same commands work without `-I` after installation. Replace `projects/demo` with an absolute private project directory or omit the flag to use `HOUSEKIT_PROJECT`. Use a unique project ID for local preferences.

Build checks the models and alternatives. Bake generates surfaces, light, geometry and shade grids in `build/baked/` for all declared states, serially. Pack creates a fresh `build/site/` from selected files and validates round trips. Keep that directory disposable. Serve binds to loopback and exposes only the staged directory. There is no automatic publishing.

### What test checks

- Rebuilds the models and alternatives as in `build`. Checks the bake stamp against `project.toml`, `furniture.json`, floor and furniture Python files and material JSON files.
- Derives the complete site inventory from the viewer, pinned runtime installation, project and baked texture list. Rejects missing files, extra entries, symlinks and special files anywhere in the stage.
- Compares SHA-256 hashes for every staged file against its source. This includes the viewer, modules, [required notices](../THIRD_PARTY_NOTICES.md), texture index, color and normal maps, sky, raw scenes, light and direction maps, shade grids and any private scan files. It regenerates the manifest with file sizes and the scene packs in temporary storage, checks each pack round trip and compares their hashes too.

The check trusts the source files, installed dependencies and bake. Engine changes and external helpers fall outside the bake stamp, so rebake after changing them. Run the browser checks separately and complete the [manual privacy review](privacy.md) before sharing. Even a passing site can contain private data.

Drag or pinch in 3D, pan in Plan and select doors to move them. In Walk, drag to look, tap the floor to move or use WASD or arrows. Adjust standing height with the slider. Choose a floor or version when available. Open Options or select a marker on the model to change furnishings and finishes. Drag scale figures in 3D when People is enabled. Measure across opposing surfaces or between two points. Select a measurement and press Delete to remove it. See [viewer settings](data-format.md#viewer-settings) and the [full test list](viewer-sync.md).

## Verify

In another activated shell at the root, set `CHROME` to the absolute browser executable path.

```sh
python -I -m unittest discover -s tests -v
export CHROME="/absolute/path/to/browser"
# Optional when reusing dependencies
# export HOUSEKIT_MODULES="/absolute/path/to/node_modules"
node tests/browser/interact.mjs projects/demo/build/site projects/demo/build/shots
```

The runner serves its own loopback port and rejects external requests. Append group names for targeted checks, e.g. `floors options finishes`. The demo and [both templates](templates.md) have dedicated checks. Adapt expected coordinates and assertions for an owner's project. Open the resulting PNGs. Run one bake or browser suite at a time.

If imports fail, check the activated environment and reinstall the editable package after moving the checkout. A missing runtime module during pack usually means the command ran outside the checkout or the pinned JS dependencies are missing. Use a normal local session if the renderer cannot initialize in a restricted process. The optional bundled CPU denoiser is detected relative to the render wheel. Without it the atlas uses per-chart filtering.
