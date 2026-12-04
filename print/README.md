# Pocket booklet of the new dancer training

An eight-page booklet, 4.25 x 5.5 inches (a quarter of a letter sheet), for
each state that has a training in `training/states/`. One letter sheet,
printed on both sides, makes one booklet: no staples, no binding.

Pages: a cover with a QR code to the full training, one page for each of
modules 1 to 6 (module 7's red flags sit on the safety page), and a back cover
with a 2-inch QR code to the full training and the help lines. The back code
scans from a couple of feet, so the booklet works lying face down on a table.
Each module page has a QR code to that module online, where the reader can
read the whole module or tap Listen.

## Files

The PDFs live in `_build/static/print/`, so the site serves them at
`stripclubguide.org/print/`:

- `dancer-training-<state>-booklet.pdf`: the print file. Two letter-size
  pages, front and back of one sheet, four booklet pages on each side.
- `dancer-training-<state>-booklet-bleed.pdf`: the same sheet on 8.75 x 11.25
  inches with a 0.125-inch white bleed and a trim box, for print shops that
  ask for bleed (Helloprint does).
- `dancer-training-<state>-pages.pdf`: the eight pages in reading order at
  their real size. For reading on screen, and for print shops that make
  saddle-stitched booklets themselves.
- `dancer-training-ohio-preview.png`: all eight Ohio pages in one picture.

## Printing it

1. Print `-booklet.pdf` on US Letter, **double-sided, flip on long edge**,
   at **actual size** (not "fit to page"). 32 lb paper or 65 to 80 lb cover
   stock holds up best; plain 20 or 24 lb copy paper works.
2. Cut each sheet across the middle. There are small marks at the left and
   right edges.
3. Fold each half in the middle (the dashed marks) so the printed cover, and
   on the other half page 3, face out.
4. Put the half with pages 3 to 6 inside the half with the cover. Done.

At a copy shop, ask for color, double-sided (flip on long edge) on 8.5 x 11,
cut in half. A shop can also print `-pages.pdf` as an 8-page 5.5 x 4.25
saddle-stitched booklet.

## Making them

```
pip install -r print/requirements.txt
python3 print/pamphlet.py            # every state
python3 print/pamphlet.py ohio texas # just these
python3 print/pamphlet.py --preview ohio
```

`.github/workflows/print.yml` runs this on every push to main that changes the
training, this folder or the drawings, commits the PDFs and publishes the site.
A new state gets its booklet without anyone running the script.

The text comes from the same `training/states/<state>.md` files as the online
training. Most of the booklet's wording is in `pamphlet.py` itself, kept short
to fit the page. `print/states/<state>.md`, when it exists, holds shorter
wording for a state's taxes, law page and law note; without it,
the law page shows four of the state's quiz questions with their answers. When
a state's law changes, edit `training/states/<state>.md` first, then the
override if there is one.

Each page's type starts at 11.5 pt and shrinks, no lower than 8.5 pt, until
the page fits. A state whose page can't fit is skipped with a message.

Type is Atkinson Hyperlegible (`fonts/`, SIL Open Font License), made by the
Braille Institute for low-vision readers. The zero has a slash on purpose.
