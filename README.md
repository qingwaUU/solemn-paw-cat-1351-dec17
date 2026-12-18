# 999 Tuna? Wasn't Me

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

An entry for the make.fun bounty **"Deny Everything: The Cat on the Keyboard"**.

## The scene

The cat is sprawled in a loaf right on top of the keyboard, belly
squashing the keys, two keys popped loose beside it. One paw shrugs
palm-up — *who, me?* — while the other paw is still pressing the
giant orange ENTER key. The screen above is fully visible and gives
the whole thing away: a row of typed gibberish, a tuna can, **x999**,
and a fat green confirmation check. It just ordered 999 cans of
tuna, and it is denying everything: huge innocent eyes slid
up-and-away, ears flattened, one fat sweat drop, tiny "o" mouth.

The joke is built for a thumbnail: cat on keyboard, denying face,
paw on ENTER, and the confirmed 999-tuna order on the screen. The
only writing is part of the incident — the gibberish, the x999, and
the ENTER label — drawn huge in a hand-made bitmap font.

## Technique

Pure Python standard library — no Pillow, no third-party imports, so
it runs in a bare scoring environment.

- A hand-written rasteriser draws the scene at 2x supersampling
  (2048x2048) with scanline-filled primitives: ellipses, polygons,
  rounded rectangles, capsule thick lines and arcs, plus
  alpha-blended glow/shadow passes.
- A hand-drawn 5x7 bitmap font renders the screen gibberish, the
  x999, and the ENTER label at thumbnail-legible size.
- The supersampled buffer is box-downsampled to 1024x1024 for
  anti-aliased edges.
- A hand-written PNG encoder (IHDR/IDAT/IEND chunks, CRC32, zlib
  compression) writes the final image.

## How to run

```sh
python3 main.py
```

This writes a 1024x1024 RGB PNG to `/output/entry.png` (creating
`/output` if needed), well under the 1 MiB limit.

## Composition notes

- The cat lies ON the keyboard, not behind it: the keyboard fills
  the foreground, the loaf body covers the middle rows, and popped
  tilted keys at its sides sell the squash.
- The monitor sits entirely above the cat so the gibberish and the
  confirmed order read at small size; nothing important is hidden
  behind the head.
- The two paws are the two poles of the joke: shrug palm-up in
  denial on the left, still pressing ENTER on the right.
- Bright picture-book palette and thick outlines keep the face —
  wide eyes, flat ears, sweat drop, "o" mouth — readable shrunk.

## License

MIT. See [LICENSE](LICENSE).
