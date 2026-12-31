# 0024 Kazak carpet

**What is this?** The Cleveland Museum of Art, object 1989.473. The museum gives: The Caucasus, Kazakh region, 1800–1850. Undyed wool: ground warp; dark brown wool: ground weft; dyed wool (polychrome): Ghiordes knotted pile. Overall: 219.4 x 154.9 cm (86 3/8 x 61 in.)

**How was the map made?** `tools/map_direct.py` read each knot's colour from the photo. Repeats were not merged, so small irregularities and some wear are kept. The settings are in `pipeline/settings.json`.

**Is the grid right?** The real knots: columns and rows were followed one by one in the photo.

**What to know before weaving**

- Stray knots at outlines can remain. Follow the shape, not every single knot
- Colours are estimated from the photo and freshened
