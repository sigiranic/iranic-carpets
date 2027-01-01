---
name: knot-map-and-chart
description: Turn a restored carpet design into a knot map, colour palette and printable weaving chart, and check it with hashes. Use for one-pixel-per-knot maps, weaving charts, cartoons, wool counts, or verifying that a map has not changed.
---

# Knot map and weaving chart

The knot map is the master file. The restored picture and the chart are always made from it, so they cannot disagree.

## The map

- `map/knot-map.png`: one pixel is one knot, no smoothing, only colours listed in `carpet.json`.
- Top row of the image is the top of the carpet. Chart rows count from the **bottom**, where weaving starts.
- An odd width gives a single centre column, which makes mirroring simple.
- Never resize it or save it as JPEG. Either one adds colours that are not wool.

### Choosing the grid

The thinnest line in the photo should be one knot wide. Count the knots per 10 cm on the back of the real carpet if you can. Without that, the grid is a **design grid**, and `carpet.json` must say so.

## From picture to knots (`carpetkit/knots.py`)

1. `classify()` gives each pixel the nearest wool. Thin dark lines are found separately, because blurring pulls them towards their neighbours.
2. `vote()` gives each knot the colour that fills most of it. Outlines get 15% extra so one-knot lines survive.
3. `clean()` removes stray patches under 3 knots, and `absorb()` merges flecks of a related shade. Look before cleaning: a red dot in a petal may be real and only 4 knots big.
4. Fold along the true mirror lines and assemble field, borders and corners.

Zoom in at 5 pixels per knot. Look for faces or other accidental shapes on mirror lines, broken vines, brown halos on navy, and motifs cut where two pieces meet.

### Vines, outlines and blotches (0010)

- `vines.trace()` finds one-knot stems and `bridge()` closes short gaps. If a net of lines appears on worn ground, raise `light` and `red`: every line must have real wool colour under it. Compare with the photo side by side.
- `restore_outline()` completes a one-knot outline only where the photo still shows traces of it.
- `shade_by_mean()` gives a large blotchy shape one colour from its average in the photo.
- `stitch.knot_pitch()` measures thread spacing. Then check the grid: columns divided by threads per cm should give the museum's width.

### Reading the real knots (0016, 0017, 0018)

If a photo has about 3 or more pixels per knot, the pile shows as a faint ripple and `carpetkit/weave.py` can follow it. This beats any chosen grid.

1. `best_pitch()` finds the knot size in pixels. Check it by eye on a crop enlarged 5 times.
2. `read_carpet()` follows columns and rows and returns one colour per knot. If a straight stripe jumps sideways, the count slipped: check the pitch.
3. Rows are often too fine to follow. Then give `lines`: points along design lines that should be level. A wrong point shows as a wave.
4. Knots are rarely square. Store `rows_per_column` in `carpet.json`, and the chart draws them in proportion.

Say in the README which of the two, columns or rows, was followed and which was estimated.

## The quick way

`python3 tools/map_direct.py carpets/ID` does steps 1 to 3 from `pipeline/settings.json`. Leave `wools` out and it chooses the colours itself, then writes them to the settings so you can correct them. Use `corners` and `size` for a photo taken at an angle. Use `tools/map_mirror.py` when one half is more worn than the other. Always compare the result with the photo.

Never chart writing from a photo without someone who can read it, above all verses from the Qur'an.

## Palette

Each colour has a one-letter code, a name and a hex value. Use 8 to 12. Two shades that a weaver cannot tell apart in the basket should be one. The order in `carpet.json` is the colour's number in the map hash, so do not reorder it.

## Chart

```bash
python3 tools/make_chart.py carpets/ID
```

It prints 58 x 86 knots per A4 page with a letter in every square, a thick line every 10 knots, a colour key and a page map. If the map is an exact left-right mirror, only the left half is printed. Finished size in cm is knots / knots per 10 cm x 10. Wool weights are rough, so tell weavers to make a sample first.

## Hashes

`python3 tools/verify.py` recomputes these and compares them with `carpet.json`:

| Value | What it proves |
|---|---|
| `files_sha256` | The file is byte for byte the one we recorded. Protects the original |
| `map_sha256` | The design is the same, knot for knot. Uses size and palette numbers, so changing a wool's hex value or re-saving the PNG does not alter it |
| `original_dhash` | Similar pictures get similar values. Finds duplicates, proves nothing |
| `knots_per_colour`, `mirror_*` | Quick sense checks |

After a wanted change, run `verify.py --update carpets/ID` and say in the commit what changed. If `map_sha256` changes when you did not mean to touch the design, stop and find out why. Never update a hash just to make the check pass. A changed hash for `original/` is always an error.

Hashes were added when this archive was set up. They check the restoration and take no part in making it.
