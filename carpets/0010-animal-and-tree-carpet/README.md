# 0010 Animal and tree carpet

**What is this?** The surviving part of a larger carpet from Northwestern Iran, 1600s, in the Cleveland Museum of Art (1953.128). Lions, cats, deer, long-tailed birds and upside-down animals stand between cypresses and flowering trees on navy. The museum gives the technique as jufti knot in wool and cotton, and the size as 89 x 185.5 cm.

**The bottom is cut.** Flowers stop halfway and there is no lower border. The main map shows the piece as it survives. A second version, `completed`, adds a lower border: the top border turned over and set at the cut edge. A complete carpet would have had one, but further down, so its place here is our choice.

## How it was restored

1. `0_stitch.py` joined six close-ups of the museum photo to its full 3400 x 1757 pixels.
2. `1_merge.py` straightened the left and right halves of the field, turned one over and laid it on the other. The sharper left half is the base. The right half fills places where the left is worn.
3. `2_knots.py` gave every knot one of ten wool colours, traced the vines, closed outlines and added the borders.

## How sure are we?

| Part | How it was made |
|---|---|
| Field | Merged from two halves, so left and right are now exact mirrors. The original has small differences |
| Vines | Traced from the photo, gaps of up to 8 knots closed. Some worn stems are missing |
| Pale outlines around red shapes | Traces found in the photo, then completed |
| Fine lines on the deer, and the hearts of the blue flowers | Worn, only partly recovered |
| Flower borders | Read once from the photo and cleaned. They do not repeat, so nothing could be merged |
| Thin stripes and red edge | Drawn by rule |
| Colours | Estimated from the photo and freshened |

## Is the grid right?

Vertical threads are visible in the photo, 2.85 pixels apart, and each became one column: 1,127 columns. At 60 per 10 cm the map measures 188 x 92 cm, close to the museum's 185.5 x 89 cm. Rows are not visible, so their spacing is assumed to be the same. A jufti knot is tied over more warps than usual, so columns are not a count of the original knots.
