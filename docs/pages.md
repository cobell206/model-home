# Model Home showcase

The [public showcase](https://cobell206.github.io/model-home/) has a landing page and two fictional homes. The sources live on `main`. The lead publishes the assembled files from the root of `gh-pages`.

## Assemble and preview

Use the [model environment](setup.md) at the repository root. Both [templates](templates.md) need their existing `build/baked/` and `build/site/` directories. Choose a new or empty directory outside the checkout.

```sh
python -I tools/pages.py ../pages-out
python -I -m http.server 8047 --bind 127.0.0.1 --directory ../pages-out
```

Open [the preview](http://127.0.0.1:8047/) at phone and desktop widths. Follow the buttons and cards, choose **Walk**, move around and tap a blue marker in each home. In the house, switch between **Today** and **Proposed**. Stop the server with Ctrl+C.

The assembler runs the same checks as `housekit test` for each template, including a byte comparison against the viewer, installed dependencies and generated assets. It refuses missing or invalid tours and private projects. It prints sizes and creates this layout.

| Published path | Source |
| --- | --- |
| `index.html`, `style.css` | [Landing page](../pages/) |
| `images/` | The three files listed in [tools/pages.py](../tools/pages.py) from [docs/images](images/) |
| `houses/garden/` | `projects/templates/house-2storey/build/site/` |
| `houses/condo/` | `projects/templates/condo/build/site/` |
| `.nojekyll` | Empty file to serve the static files directly |

## Refresh and publish

1. After a model or lighting change, follow the [build steps](setup.md#build-and-view) for each affected template and pack it again. For a viewer-only change, repack both tours using their existing bakes. The assembler never bakes or updates a template. If an illustration changes, update the image list and page together.
2. Assemble into a fresh directory, preview it and [review the files for privacy](privacy.md). Keep the bundled license files. Everything in the output will be public.
3. The lead replaces the contents of the separate `gh-pages` branch with **only the contents of the reviewed output directory**, including the hidden `.nojekyll`. Keep `index.html` at the branch root. Remove obsolete files from the previous release and review the branch diff before publishing.
4. In the repository’s GitHub Pages settings, select **Deploy from a branch**, `gh-pages` and `/ (root)`. After deployment, check the public landing page and both tours under `/model-home/`. All local links are relative so the same files work in the preview and under that prefix.
