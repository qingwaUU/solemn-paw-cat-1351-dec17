# One Paw Swears, One Paw Types

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

An entry for the make.fun bounty **"Deny Everything: The Cat on the Keyboard"**.

## The scene

Caught in the act, the cat does not flee — it testifies. One paw is raised
high beside its head, pink toe beans facing the viewer, in the solemn
posture of swearing an oath: *I did not touch that keyboard.* Meanwhile the
other paw is still flattened over a glowing, visibly depressed key, the
tail tip is resting on the keys at the far end, and the monitor behind is
full of frantic gibberish rows with a big orange send button. Wide
innocent eyes stare straight out at you; the ears, flattened sideways,
tell the truth the mouth — a tiny denying "o" — will not.

The joke is built for a thumbnail: one huge orange head, one raised paw,
one paw on the keys, gibberish on the screen. No caption text anywhere;
the only writing is the gibberish itself.

## Technique

Pure Python standard library — no Pillow, no third-party imports, so it
runs in a bare scoring environment.

- A hand-written rasteriser draws the scene at 2x supersampling
  (2048x2048) with scanline-filled primitives: ellipses, polygons,
  rounded rectangles, capsule thick lines, arcs and polylines, plus
  alpha-blended glow passes for the monitor light.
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

- The head fills most of the frame so the denying face — wide eyes,
  flattened ears, tiny "o" mouth — survives shrinking to a thumbnail.
- The raised oath paw and the planted paw form the two poles of the
  joke; the depressed key glows orange with a rim wider than the paw
  so the press stays legible, and the striped tail tip on the keys is
  a third, quieter confession.
- Gibberish is drawn as wavy paw-typed strokes (never readable text),
  densest where the head does not cover the screen, with an orange
  paper-plane send button completing the "already sent" story.
