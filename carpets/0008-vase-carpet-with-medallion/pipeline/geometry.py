"""Where the pattern sits in photo-stitched.png (1747 x 2400), in pixels. Read off with tools/gridview.py."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1]))
from carpetkit.fuse import load_lab

WORK = HERE / 'pipeline' / 'work'
WORK.mkdir(exist_ok=True)
HALF, HEIGHT = 300, 839  # knots: half the width with the centre column, and all rows. One knot is 2.4 pixels
WIDTH = 2 * HALF - 1

# Columns: outer edge, start of the red field, mirror line.
# Rows: top edge, top of the field, tips of the medallion, bottom of the field, bottom edge.
KX, KY = (0, 75, HALF - .5), (0, 80, 297, 497, 763, HEIGHT)
LEFT = ([(148, 328, 884), (155, 335, 876), (170, 349, 880), (176, 353, 881), (185, 357, 889), (186, 357, 893)],
        [(172, 169, 168), (345, 346, 360), (874, 876, 880), (1360, 1360, 1362), (2000, 2000, 2000), (2185, 2185, 2182)])
RIGHT = ([(1570, 1390, 884), (1570, 1394, 876), (1578, 1397, 880), (1580, 1399, 881), (1580, 1397, 889), (1578, 1397, 893)],
         [(168, 168, 168), (356, 357, 360), (876, 878, 880), (1362, 1362, 1362), (2003, 2003, 2000), (2178, 2180, 2182)])


def photo():
    """Joined with carpetkit/stitch.py from four close-ups of the museum photo."""
    return load_lab(HERE / 'pipeline' / 'photo-stitched.png')
