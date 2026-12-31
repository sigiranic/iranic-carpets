# Iranic carpets

An archive of carpets from Iran and related weaving traditions. For each one we keep the original photo, the repeats we matched, the restored design, a knot map and a chart you can weave from.

| No. | Carpet | Origin and date, as the holder states them | Status |
|---|---|---|---|
| [0001](carpets/0001-red-palmette-lattice/) | Red palmette lattice | Isfahan style, 17th century, says the dealer | charted |
| [0002](carpets/0002-red-trellis-carpet-from-lahore/) | Red trellis carpet from Lahore | Made in Lahore, Pakistan, mid-17th century | collected |
| [0003](carpets/0003-floral-arabesque-carpet/) | Floral arabesque carpet | Made in probably Iran, 17th century | collected |
| [0004](carpets/0004-garden-carpet-with-three-pools/) | Garden carpet with three pools | Made in Northwestern Iran or Kurdistan, ca. 1800 | collected |
| [0005](carpets/0005-garden-carpet-from-kurdistan/) | Garden carpet from Kurdistan | Made in Iran, Kurdistan, second half 18th century | collected |
| [0006](carpets/0006-the-emperors-carpet/) | The Emperor's Carpet | Attributed to Iran, second half 16th century | collected |
| [0007](carpets/0007-carpet-with-palm-trees-ibexes-and-birds/) | Carpet with palm trees, ibexes and birds | Probably made in Lahore, present-day Pakistan, late 16th-early 17th century | collected |
| [0008](carpets/0008-vase-carpet-with-medallion/) | Vase carpet with medallion | Made in Iran, probably Kirman, 17th century | charted |
| [0009](carpets/0009-animal-carpet-from-the-ardabil-shrine/) | Animal carpet from the Ardabil shrine | Made in Iran, 16th century | collected |
| [0010](carpets/0010-animal-and-tree-carpet/) | Animal and tree carpet | Iran, Northwestern, 1600s | charted |
| [0011](carpets/0011-royal-carpet-with-silk-and-metal-thread/) | Royal carpet with silk and metal thread | Iran, Isfahan, Safavid period, 1600-1625 | collected |
| [0012](carpets/0012-vase-carpet-fragment-from-kerman/) | Vase carpet fragment from Kerman | Iran, Kerman (probably), 17th century | charted |
| [0013](carpets/0013-palmette-carpet-from-herat/) | Palmette carpet from Herat | Iran, Herat, 1500s | collected |
| [0014](carpets/0014-fragment-with-animals-from-rayy/) | Fragment with animals from Rayy | Iran, Rayy, late 1800s-early 1900s | collected |
| [0015](carpets/0015-polonaise-carpet/) | Polonaise carpet | Iran, 17th century | collected |
| [0016](carpets/0016-yellow-niche-carpet-from-shirvan/) | Yellow niche carpet from Shirvan | Iran, Shirvan, 1800s-1960 | charted |
| [0017](carpets/0017-tree-carpet-from-near-mashhad/) | Tree carpet from near Mashhad | Iran, vicinity of Mashhad (Baluchistan), 1900s | charted |
| [0018](carpets/0018-turkmen-main-carpet/) | Turkmen main carpet | Turkmenistan, Yomud tribe, mid-1850s | charted |

[WEBSITES.md](docs/WEBSITES.md) lists every website we use, and [SOURCES.md](docs/SOURCES.md) lists museum carpets we want to add next.

## What is in a carpet folder

| Folder or file | What it is |
|---|---|
| `carpet.json` | The record: source, rights, origin, colours, hashes, counts |
| `original/` | The photo exactly as received. Never edited |
| `details/` | Close-ups of single motifs, used on the elements pages |
| `matched/` | Every repeat of a motif cut out and straightened, and the merged result |
| `map/knot-map.png` | One pixel is one knot. The master file: everything below is made from it |
| `restored/` | A picture of the design as it would look woven |
| `chart/weaving-chart.pdf` | Printable A4 pages, one square per knot |
| `pipeline/` | The scripts and measurements used for this carpet |

Photos named `preview.jpg` are small copies. `tools/fetch_originals.py` replaces them with the museum's full-size photo, and the `Fetch full-size photos` action runs it.

A carpet's status is `collected` (photo only), `restored`, or `charted` (map and chart ready).

## Rebuild a carpet

```bash
pip install -r requirements.txt
cd carpets/0001-red-palmette-lattice/pipeline   # each carpet has its own
python3 1_merge.py          # photo -> matched repeats
python3 2_knots.py          # repeats -> knot map
cd ../../..
python3 tools/make_chart.py carpets/0001-red-palmette-lattice
python3 tools/verify.py     # checks files, map and counts against carpet.json
```

## Add a carpet

```bash
python3 tools/new_carpet.py photo.jpg --name "Blue medallion" --holder "Museum" --source-url URL --rights CC0
```

This copies the photo, starts the record and warns if the archive already has a similar picture. The `Fetch from The Met` action does the same for a Met object number.

## Elements

`elements/elements.json` lists what the carpets are made of: flowers, leaves and vines, animals, trees, fruits, lines and colours. Each entry is a name, a short text, a source and one or more crops, written as `[carpet, left, top, right, bottom]` in knots on that carpet's map, or `[carpet, file]` for a close-up in its `details/` folder. The website turns each group into its own page. If no carpet in the archive shows an element yet, it goes under `wanted` with a link to a museum carpet that does. Meanings need a source.

## Shared code

| File | What it does |
|---|---|
| `carpetkit/stitch.py` | Joins close-up tiles into a full photo, measures thread spacing |
| `carpetkit/fuse.py` | Straightens, aligns and merges many repeats of a motif |
| `carpetkit/mirror.py` | Merges a left and a right half when there are only two copies |
| `carpetkit/knots.py` | Colours to knots, cleaning, outlines |
| `carpetkit/vines.py` | Traces thin vines and closes gaps |
| `carpetkit/weave.py` | Follows the real knot columns and rows in a sharp photo and reads each knot |
| `carpetkit/io.py` | Records, maps and hashes |
| `tools/gridview.py` | Enlarges parts of a photo with a pixel grid, for measuring |

[docs/QUEUE.md](docs/QUEUE.md) says which carpets can be restored next and which need a better photo.

## Skills

`.claude/skills/` holds the method, for people and for Claude Code:

- **carpet-restoration**: symmetry, matching repeats, merging, colours
- **knot-map-and-chart**: palette, knots, hashes, reading and printing charts
- **carpet-cataloguing**: identifying a carpet, sources, rights, spotting duplicates

## Website

```bash
python3 tools/build_site.py --out _site
python3 -m http.server 8000 --directory _site
```

Each carpet gets a page with a before and after slider, a zoomable knot map and its downloads. `.github/workflows/pages.yml` publishes it on every push to `main`, once Pages is set to **GitHub Actions** in the repository settings.

## Rights

The code is under the MIT licence. Photos keep the rights stated in each `carpet.json`. The MIT licence does not cover them. Photo 0001 belongs to a dealer who prohibits republishing it.
