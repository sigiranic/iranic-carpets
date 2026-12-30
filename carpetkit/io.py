"""Read and write carpet records: carpet.json, palette and knot map, and hashes."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def load(folder):
    return json.loads((Path(folder) / 'carpet.json').read_text(encoding='utf-8'))


def save(folder, rec):
    (Path(folder) / 'carpet.json').write_text(
        json.dumps(rec, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def rgb(palette):
    return np.array([[int(p['hex'][i:i + 2], 16) for i in (1, 3, 5)] for p in palette], np.uint8)


def read_map(path, palette):
    """Knot map PNG -> array of palette numbers. Fails on any colour not in the palette."""
    px = np.asarray(Image.open(path).convert('RGB')).astype(int)
    code = px[..., 0] << 16 | px[..., 1] << 8 | px[..., 2]
    out = np.full(code.shape, 255, np.uint8)
    for i, c in enumerate(rgb(palette).astype(int)):
        out[code == (c[0] << 16 | c[1] << 8 | c[2])] = i
    if (out == 255).any():
        y, x = np.argwhere(out == 255)[0]
        raise ValueError(f'{path}: colour at column {x + 1}, row {y + 1} from the top is not in the palette')
    return out


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def map_sha256(knots):
    """Fingerprint of the design itself: size plus palette numbers, top row first.

    It survives re-saving the PNG or adjusting a wool colour, and changes when
    a single knot changes.
    """
    h, w = knots.shape
    return hashlib.sha256(f'{w}x{h}:'.encode() + knots.astype(np.uint8).tobytes()).hexdigest()


def dhash(path):
    """64-bit picture fingerprint. Similar pictures give similar values."""
    g = np.asarray(Image.open(path).convert('L').resize((9, 8), Image.LANCZOS)).astype(int)
    return f'{int("".join("1" if b else "0" for b in (g[:, 1:] > g[:, :-1]).ravel()), 2):016x}'


def dhash_distance(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count('1')
