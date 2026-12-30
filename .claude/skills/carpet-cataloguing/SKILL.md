---
name: carpet-cataloguing
description: Add an Iranian or related carpet to the archive, find sources with usable rights, describe and attribute it honestly, and spot duplicates. Use when collecting carpet photos or answering what a carpet is and where it comes from.
---

# Carpet cataloguing

## Add one

1. Find the best photo: whole carpet, straight from above, at least 1,300 pixels wide. Two pixels per knot is the minimum for a knot map.
2. Settle the rights **before** anything is made public. Good: CC0, public domain, own photo, written permission. A picture found online without a stated licence is `unknown`.
3. Run `tools/new_carpet.py`, or the `Fetch from The Met` action for a Met object number.
4. If it reports a look-alike, compare the photos. The same carpet belongs in the same folder. Pairs and copies get their own number and a link.
5. Fill in `carpet.json`, run `tools/verify.py --update carpets/ID`, and add a row to the README.

Sources and leads: `docs/SOURCES.md`.

## What belongs here

Carpets made in Iran, and carpets from places that shared designs, weavers or trade with it, such as the Caucasus, Kurdistan, Afghanistan, Central Asia and Mughal India. State the place it was made. "Related" does not mean Iranian.

## What is it?

Describe before you attribute: field colour, layout (medallion, lattice, compartments, prayer niche), main motifs, borders from outside to inside, size, condition.

A design alone rarely proves origin, because patterns were copied for centuries. Stronger evidence, best first:

1. Inscription, date or signed work, or a documented history
2. Knot type, and warp and weft fibre, ply and colour, seen from the back
3. Dye tests
4. Close match to a published, well-studied piece
5. Design and colours in a photo

Set `confidence`:

- `documented`: evidence 1, or the holding museum's own attribution, quoted with its hedges ("probably", "attributed to")
- `likely`: evidence 2 to 4
- `unconfirmed`: evidence 5 only
- `unknown`: not looked at yet

Give reasons and links. Leave origin and date empty instead of guessing.
