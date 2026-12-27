"""PKB1 transport. See docs/data-format.md."""
import base64, gzip, json, struct
from pathlib import Path

ARRAYS = ('p', 'nr', 'uv', 't', 'c', 'l', 'f')


def pack(src: Path, dst: Path):
    meta, *rows = json.loads(src.read_text())
    blob = bytearray()
    for r in rows:
        for k in ARRAYS:
            if isinstance(r.get(k), str):
                b = base64.b64decode(r[k], validate=True); r[k] = [len(blob), len(b)]
                blob += b + bytes(-len(b) % 8)
    head = json.dumps([meta, *rows], separators=(',', ':')).encode()
    head += b' ' * (-(len(head) + 8) % 8)
    z = gzip.compress(b'PKB1' + struct.pack('<I', len(head)) + head + blob, 9, mtime=0)
    dst.write_text(json.dumps([base64.b64encode(z).decode()]))
    return src.stat().st_size, dst.stat().st_size
