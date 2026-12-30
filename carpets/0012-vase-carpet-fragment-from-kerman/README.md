# 0012 Vase carpet fragment from Kerman

**What is this?** The Cleveland Museum of Art's 1922.349, a piece of a larger vase carpet. The museum gives: Iran, Kerman, 17th century (probably). A two-handled vase stands between very large flowers on navy. Size: 114.3 x 80 cm.

**How was the map made?**

- `make_map.py` removed the bare light warp threads, then read the wool colour of each knot.
- Left and right have the same shapes in different colours, so nothing was mirrored.

**Is the grid right?** Columns follow the threads visible in the photo (2.95 pixels apart). Rows are not visible, so they use the same spacing.

**What to know before weaving**

- **Brown petals, lower right:** the wool there is gone. The traces left are brown, and brown wool often rots first, so we filled the petals with brown. This is our reading
- The pink panel on the left is worn. Its small pattern is lost and it is now plain pink
- It is a fragment: flowers are cut at every edge, and the top border is a later join or the only border left. We cannot tell from the photo
- Colours are estimated from the photo and freshened
