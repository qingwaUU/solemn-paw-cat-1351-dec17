# CAM 01: Paw Over the Lens

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/qingwaUU/solemn-paw-cat-1351-dec17/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

A one-frame picture-book comedy told as a CCTV security-camera still,
timestamped 03:47. A bright orange tabby sits upright on a keyboard,
staring into the lens with enormous sideways-slid pupils, flat ears, a
tiny "o" mouth and one fat sweat drop — the universal face of "wasn't
me". One giant foreshortened paw reaches toward the viewer and swallows
the top-left corner bracket, pink toe beans first, trying to block the
camera. The other front paw is planted on a huge orange ENTER key,
sunk under the pressure. Behind the cat, the monitor glows cyan with
two huge rows of typed gibberish — `ASDFGHJKL;;` and `;;;;ASDF` — the
evidence, still on screen. Keycaps have popped loose, the tail curls
over the left-hand keys, and the red REC dot keeps recording.

## Technique

Pure Python standard library — no Pillow, no third-party imports. The
scene is drawn with a hand-written scanline rasteriser (filled ellipses,
polygons, rounded rectangles, thick capsule lines and arcs, with alpha
blending for the screen sheen, paw smears, scanlines and vignette) at
2x supersampling on a 2048x2048 canvas, then box-downsampled to
1024x1024 for clean edges. All lettering — the CAM 01 / 03:47 / REC
overlay, the monitor gibberish, the ENTER label and the key letters —
comes from a hand-drawn 5x7 bitmap font scaled up. The PNG is written
by a hand-rolled encoder (IHDR/IDAT/IEND chunks, CRC32, zlib).

## How to run

```bash
python3 main.py
```

This writes a 1024x1024 RGB PNG to `/output/entry.png` (the directory
is created if needed). Set `MAKEFUN_OUTPUT_DIR` to write `entry.png`
somewhere else instead. Runtime is a few seconds; the output is well
under 1 MiB.

## Composition notes

- Thumbnail-first: thick dark outlines, oversized shapes, minimal big
  text. The head is about 40% of the frame width; the lens-blocking paw
  is the second-biggest shape in the picture.
- Palette does the storytelling: bright orange cat against a dim
  teal-grey room, cyan screen glow behind, the orange ENTER key echoing
  the cat, pink pads, one red REC dot.
- The CCTV dressing — near-black border frame, white corner brackets,
  subtle scanlines and vignette — stays quiet so the cat stays crisp.
  The top-left bracket is deliberately hidden under the paw.
- No caption, no speech bubble: the denial is all in the face, the paw
  on the lens, and the gibberish on the monitor.

## License

MIT
