# DVE images

Every still picture and the font. Verified: 295 images re-encoded to equal pixels when the codec was written, and
`tools/recon/check.py` repeats it on 1 in 12 of all 1,668. Codec and format description: `tools/dve.py` (from the EXE's
decoder at 0x80016B94).

- 16-byte header: `DVE ` (packed) or `DVEB` (plain), width, height, bpp flag (0 = 4bpp, 4 = 8bpp), colours, palettes, 0x100.
- The palette is **big-endian**, unlike everything else. Colour 0x0000 is transparent.
- Packed pixels: per row an index line XORed with the row above, plus a ring of the last 255 two-pixel units.
- Our encoder is not byte-identical to theirs but never came out larger on the images tested, so a redraw with similar
  detail fits its slot. Unedited images must be copied, not re-encoded, to keep the identity build exact.
- Keep width, height and colours: positions and VRAM slots come from the scripts and code.
