# Print / Report Diagram Variant

Depth notes for putting an architecture diagram into a printed or academic
document. Read `SKILL.md` first; this file carries the numbers and the recipe.

## When to switch out of dark mode

| Destination | Mode |
| --- | --- |
| Web page, README, slide deck on screen, internal wiki | Dark (default design system) |
| Printed report, thesis, internship logbook, exam handout, anything exported to PDF for review | Light print variant |
| Either, when the diagram will be reviewed as an image alone (no surrounding page) | Either, but verify text legibility at thumbnail size |

## Sizing math (the part that goes wrong)

The failure is always the same: the diagram is drawn at screen resolution, looks
great on the monitor, and lands in the page at 5-6 pt. Work backwards from the
slot.

1. Measure the slot. A4 portrait with 2.5-3 cm margins leaves **~15-16 cm of
   printable width**. A full-width figure gets about 155 mm.
2. Pick canvas width `W` px and smallest body font `f` px.
3. Effective printed size: `pt = f * (slot_mm / W) * 2.835` (1 mm = 2.835 pt).
4. Require `pt >= 10` for body labels, `>= 12` for component names.

Worked example that passes:

```
W = 1100 px, f = 19 px, slot = 155 mm
pt = 19 * (155 / 1100) * 2.835 = 7.6 pt   -> too small
```

So do not rely on 19 px at 1100 px width for *small* labels. Keep the
hierarchy shallow instead: one 26 px heading, 22 px sub-heads, 19 px body, and
**no caption text below 17 px**, and reserve 17 px only for secondary lines.
Recompute for the smallest string you actually ship; if the smallest is 17 px
on a 1100 px canvas, that is 6.8 pt — acceptable only for supplementary notes
that the surrounding prose already states.

Practical rule of thumb: **canvas width in px, divided by smallest font in px,
should not exceed ~55** for a printed report figure. 1100/17 = 65 is borderline;
1100/19 = 58 passes; 1600/20 = 80 fails.

If the math cannot be made to work with the content, change the layout (stack
vertically, split into two figures) instead of shrinking the type.

## Layout recipe for a portrait slot

Vertical spine, external services hung off the right edge:

```
        [ actor / user ]
               |  protocol label pill
        [ client layer ]  ---external---> [ dependency A ]
               |  protocol label pill
        [ service layer ] ---external---> [ dependency B ]
               |  protocol label pill
        [ datastore ]
```

- Contrast the three deployment zones with pale fills (blue for client, green
  for service, violet for data) and keep every stroke the same ink colour.
- Draw connectors *before* the boxes so arrowheads never sit on top of fills.
- End each connector exactly on the target box edge.
- Put the figure caption **inside the HTML** as centred italic text under the
  diagram so the exported PNG is self-describing; still add the numbered
  caption in the Word document itself.

## Rendering

Headless Chromium is enough; no browser session, no CDP round-trip:

```bash
CHROME=/root/.hermes/tools/chromium-1248/chrome-linux64/chrome   # or any chrome/chromium on PATH
"$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=2 --window-size=1100,900 \
  --screenshot=/abs/out.png "file:///abs/diagram.html"
```

Set `.canvas` and `svg` to the same fixed px size as `--window-size` and the
screenshot is exactly the diagram, with no scroll furniture. A 2x scale gives
2200x1800 px — plenty for a 155 mm print slot.

## Verification checklist

Run `vision_analyze` on the produced PNG and confirm:

- [ ] No box or label is clipped by the image edge.
- [ ] No label overlaps another box, especially boundary titles.
- [ ] Arrowheads sit on box edges and bidirectional connectors show two heads.
- [ ] Every acronym is spelled consistently with the document body.
- [ ] Text is readable when the image is scaled to the insert width.

Vision also flags semantics worth fixing: a label that names the wrong
direction of data flow, or a service drawn as called by the wrong tier.
