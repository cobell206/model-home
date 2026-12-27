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

def unpack(path):
    raw = gzip.decompress(base64.b64decode(json.loads(path.read_text())[0], validate=True))
    magic, n = struct.unpack_from("<4sI", raw)
    if magic != b"PKB1" or n%8:
        raise ValueError("Invalid pack header")
    rows = json.loads(raw[8:8+n])
    blob = raw[8+n:]
    for row in rows[1:]:
        for k in ARRAYS:
            if k not in row:
                continue
            offset, size = row[k]
            if offset%8 or offset < 0 or size < 0 or offset+size > len(blob):
                raise ValueError("Invalid array range")
            row[k] = base64.b64encode(blob[offset:offset+size]).decode()
    return rows
