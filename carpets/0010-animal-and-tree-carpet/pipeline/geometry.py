"""Where the pattern sits in the full-size photo (3400 x 1757), in photo pixels.

Read off by eye with tools/gridview.py. The photo's vertical threads are 2.85 pixels
apart, and one thread is one column of the map.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1]))
from carpetkit.fuse import load_lab

WORK = HERE / 'pipeline' / 'work'
WORK.mkdir(exist_ok=True)

SIDE, TOP = 34, 39        # border width in knots, thin stripes included
HALF, FIELD = 530, 516    # field: half its width (centre column included), and its height
WIDTH, HEIGHT = 2 * SIDE + 2 * HALF - 1, TOP + FIELD

# Field: rows are top edge, foot of the trees, bottom edge.
# Columns are outer edge, axis of the flowering tree, axis of the central cypress.
KX, KY = (0, 265, HALF - .5), (0, 342, FIELD)
LEFT = ([(198, 954, 1726), (195, 955, 1732), (183, 953, 1722)], [(206, 188, 181), (1150, 1155, 1165), (1641, 1652, 1653)])
RIGHT = ([(3215, 2480, 1726), (3218, 2486, 1732), (3221, 2484, 1722)], [(173, 180, 181), (1151, 1163, 1165), (1665, 1668, 1653)])

# Side borders: photo row, outer edge, inner edge
LEFT_SIDE = [(206, 107, 198), (260, 107, 196), (580, 92, 187), (740, 94, 188), (1020, 105, 197), (1180, 98, 195), (1480, 88, 184), (1645, 86, 182)]
RIGHT_SIDE = [(173, 3302, 3215), (240, 3305, 3216), (580, 3320, 3222), (740, 3320, 3222), (1020, 3310, 3217), (1180, 3318, 3218), (1500, 3315, 3215), (1669, 3316, 3222)]
# Top border: photo column, outer edge, inner edge
TOP_SIDE = [(107, 98, 208), (198, 97, 206), (954, 81, 188), (1726, 67, 181), (2480, 60, 180), (3215, 65, 173), (3302, 67, 172)]


def photo():
    """Joined by 0_stitch.py from close-ups of the museum's 3400 x 1757 photo."""
    return load_lab(HERE / 'pipeline' / 'photo-stitched.png')
