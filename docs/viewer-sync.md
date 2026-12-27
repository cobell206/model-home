# Viewer synchronization

The source directory had no Git metadata at snapshot time. A commit ID and commit time were unavailable. These UTC file timestamps and SHA-256 digests identify the exact inputs.

| File | Last write (UTC) | SHA-256 |
| --- | --- | --- |
| app.js | 2026-12-27T16:30:08.386330+00:00 | `e2a41422a017cbdc52f6d319c7d7591e69411fdf7573a153c833cefdbc4a31c7` |
| index.html | 2026-12-27T16:28:32.916956+00:00 | `30ff1e5d3464f30344462f62e2b09d3325a65563204374020b71ff755641319c` |
| style.css | 2026-12-27T16:28:32.944257+00:00 | `fc2b75378ff150f6da3c605eaea359c892ef42c912e027bdf891150dbfac53d6` |

Captured 2026-12-27T16:30:42.334805+00:00.

Only reviewed sections were ported. The page shell retains the view selector, canvas and measurement button. The stylesheet retains focus, motion and glass control rules. The scene module carries forward PKB1 decoding and typed geometry. The app retains coordinates, picking math, distance snapping, option filtering, walk masks, door transforms and swing interpolation. Compare changes by function name. The manifest, shader, controls, storage and indoor camera glue are kit-specific. Port future changes feature by feature and rerun the relevant demo groups. Keep site, identity, media and private fixtures out of this tree.
