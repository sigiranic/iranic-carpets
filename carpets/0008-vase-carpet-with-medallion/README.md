# 0008 Vase carpet with medallion

**What is this?** The Metropolitan Museum of Art's 1970.302.2. The museum gives: made in Iran, probably Kirman, 17th century. Flowering plants stand around a gold medallion with four corner pieces, on crimson. Size: 207.6 x 146.7 cm.

**How was the map made?**

- `1_merge.py` straightened the left and right halves, borders included, turned one over and laid it on the other. Worn places in one half were filled from the other.
- `2_knots.py` gave each knot one of ten wool colours.

**Is the grid right?** Design grid: one knot is 2.4 pixels of the joined photo, about 41 per 10 cm. Not a count of the original knots.

**What to know before weaving**

- Left and right are now exact mirrors. The original has small differences
- The crimson runs from dark to pink from row to row. The map uses one crimson
- Thin stems in the worn pink area are broken in places
- Small dark red leaves inside the medallion are partly crimson in the map
- Colours are estimated from the photo and freshened
