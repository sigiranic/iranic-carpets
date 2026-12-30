---
name: carpet-restoration
description: Restore a worn or damaged carpet design from a photo using its symmetry and repeats. Use when cleaning up, reconstructing or completing a carpet pattern, or merging repeated motifs, before making a knot map.
---

# Carpet restoration

A carpet repeats itself. What is worn away in one place usually survives in another. Find the repeats, lay them on top of each other, and let the good copies outvote the worn ones. Do not invent what another copy can show.

Worked example: `carpets/0001-red-palmette-lattice/pipeline/`. Shared code: `carpetkit/fuse.py`.

## 1. Find the symmetry

Overlay a numbered pixel grid on enlarged crops and look for:

- **Field:** the vertical mirror line, then horizontal ones. A medallion that shows half at an edge marks a mirror line. In 0001 the field is one unit used 8 times: 4 down, mirrored left and right.
- **Border:** list flower centres and the points where neighbours meet. Check whether flowers alternate (A, B, A, B). If they do, top and bottom are not mirror images.
- **Corners:** usually 4 copies, sometimes also mirrored along the diagonal.
- **Narrow borders:** often drawn freely, with changing direction. Too few knots to merge well.

Record positions in `geometry.py`. Hand-made carpets are crooked, so measure each mirror line at the left, centre and right. Draw the lines back over the photo and check them before going on.

## 2. Straighten

- `quad()` flattens a four-cornered area. Give the corners in an order that turns every copy the same way.
- `border_cell()` flattens a border flower, with the outer edge always on top.
- Work at 4 pixels per knot and keep the 10-knot margin. Without it the edges smear.

## 3. Match and merge

`fuse(tiles)` does this in 4 rounds:

1. Bend every copy onto the current best picture (optical flow, coarse to fine).
2. Compare each copy with the middle value. Worn patches disagree and lose weight.
3. Take the weighted middle value of each pixel. Never the average, which blurs outlines.

Put the sharpest copy first, because it is the starting reference. Look at the result:

| You see | Do this |
|---|---|
| Two ghosts of one line | A position is wrong. Fix `geometry.py` |
| A soft motif where some copies are sharp | Merge again from the good copies only |
| Petals melted together | You folded a flower on a line that is not its mirror line. Merge whole flowers, fold later |
| Streaks at an edge | Margin missing or too small |

### Only two copies: a left and a right half

Pictorial carpets often mirror only once. A median of two copies is useless, so use `carpetkit/mirror.py`:

- `grid_warp()` straightens each half through a grid of measured points. List the right half's points from the outer edge inwards, which turns it over.
- `merge_pair(a, b)` keeps the sharper half `a` and takes `b` only where `a` is clearly more worn. Do not average, and keep `smooth` at 14 or more, or the second half smears.
- Check that colours match across the mirror line. Some carpets mirror the shapes but swap the colours, and then only the shapes can be shared.
- Borders that never repeat are read once from the photo. Say so in the README.

Worked example: `carpets/0010-animal-and-tree-carpet/pipeline/`.

## 4. Colours

- Work in Lab. Wear moves brightness first, so hue counts more: weights 1, 1.3 and 1.6 for L, a and b.
- Measure each wool at several spots. Keep a dark and a light anchor per wool, so row-to-row dye changes (abrash) and wear fall into one colour.
- Field and border may need separate anchors.
- Pale beige can be ivory wool or bare foundation. Another copy of the same spot tells you which.
- Keep measured photo colours apart from the fresh palette used for weaving. A photo cannot give exact dye colours.

## 5. Save the evidence

Write the straightened copies and the merged result to `matched/`. In the carpet's README, say for each part whether it was **merged**, **copied from another motif** or **redrawn**. Say what was lost. Never call a redrawn part original.

Next: the `knot-map-and-chart` skill.
