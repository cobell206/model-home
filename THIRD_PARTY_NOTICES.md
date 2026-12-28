# Third-party notices

These terms cover dependencies. Model Home itself is [MIT](LICENSE).

## Files distributed with a tour

Keep the notices in the staged `lib/` directory with the corresponding modules.

| Component | License | Files copied by `pack` |
| --- | --- | --- |
| [three.js 0.188.0](https://github.com/mrdoob/three.js/tree/r188) | [MIT](https://github.com/mrdoob/three.js/blob/r188/LICENSE) | Core and module builds, line helpers and `lib/LICENSE`. Scan-enabled sites also get the glTF loader and its geometry and skeleton helpers. |
| [Earcut 3.0.2](https://github.com/mapbox/earcut/tree/v3.0.2) | [ISC](https://github.com/mapbox/earcut/blob/v3.0.2/LICENSE) | Embedded in `three.core.js`. Every site includes [lib/LICENSE.earcut](viewer/LICENSE.earcut). |
| [meshoptimizer 1.3](https://github.com/zeux/meshoptimizer/tree/v1.3) | MIT | Only sites with scans include `meshopt_decoder.module.js` from three.js and [lib/LICENSE.meshopt](viewer/LICENSE.meshopt). |

### Earcut notice

```
ISC License

Copyright (c) 2024, Mapbox

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## Local build and test dependencies

The model and renderer use separate Python environments. The versions below are the direct dependencies reviewed locally. These packages are installed separately and stay out of the tour. Review bundled libraries and transitive dependencies separately if distributing an environment or installer.

| Environment | Package | Version | License |
| --- | --- | --- | --- |
| Build backend | [setuptools](https://pypi.org/project/setuptools/) | 84.2.1 reviewed, requires ≥68 | MIT |
| Browser tests and captures | [Puppeteer Core](https://www.npmjs.com/package/puppeteer-core) | 26.3.0 | Apache-2.0 |
| Model | [NumPy](https://pypi.org/project/numpy/) | 2.4.6 | BSD-3-Clause, 0BSD, MIT, Zlib, CC0-1.0 |
| Model | [SciPy](https://pypi.org/project/scipy/) | 1.17.1 | BSD-3-Clause |
| Model | [Shapely](https://pypi.org/project/shapely/) | 2.2.0 | BSD-3-Clause |
| Model | [trimesh](https://pypi.org/project/trimesh/) | 5.2.6 | MIT |
| Model | [mapbox_earcut](https://pypi.org/project/mapbox-earcut/) | 2.1.0 | ISC for the Python bindings, separate from the embedded JavaScript above |
| Model | [fast_simplification](https://pypi.org/project/fast-simplification/) | 0.2.0 | MIT |
| Model | [scikit-image](https://pypi.org/project/scikit-image/) | 0.26.0 | BSD-3-Clause |
| Model | [Pillow](https://pypi.org/project/pillow/) | 13.0.0 | MIT-CMU |
| Model | [Open3D](https://pypi.org/project/open3d/) | 0.20.0 | MIT |
| Scan fusion | [imageio-ffmpeg](https://pypi.org/project/imageio-ffmpeg/) | 0.6.0 | BSD-2-Clause for the wrapper. Its wheel carries an FFmpeg program under its own GPL terms, used only to read capture video. |
| Renderer | [NumPy](https://pypi.org/project/numpy/1.26.4/) | 1.26.4 | BSD-3-Clause |
| Renderer | [Blender bpy](https://pypi.org/project/bpy/) | 5.0.1 | GPL-3.0 |

[The lighting worker](engine/housekit/worker.py) and [the still renderer](tools/cycles.py) import `bpy` and run inside Blender. Review their distribution terms alongside Blender's GPL-3.0 terms. Python, Node, the browser and optional video tools are external prerequisites described in [setup](docs/setup.md) and [capture instructions](docs/templates.md#capture-the-viewer).

[The code of conduct](CODE_OF_CONDUCT.md) adapts Contributor Covenant 2.1 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with a project reporting route.
