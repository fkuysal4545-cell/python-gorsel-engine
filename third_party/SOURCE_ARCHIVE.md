# Original source archive

The numbered files are preserved unchanged from `fkuysal4545-cell/-zel-deneme`, main commit `1912e646beb9be6647e1e6f4e9502525546b67a9`.

| Original file | Verified contents |
|---|---|
| 1 | ASCII Kaleidoscope, snowfall, VHS slices and scrolling source panel |
| 2 | Last Night of the Year, Windows media-session polling, VHS and source panel; expects an external `kar.jpg` not present in the repository tree |
| 3 | Crimson Eye; `setup()` and `render_live()` return a NumPy RGB frame |
| 4 | Christmas Cat & Music Box; `build_scene()`, `ParticlePool`, `render_frame()` |
| 5 | ASCII Heart — 30 languages; `render()` and `compose()` |
| 6 | 3D Plush Kitten; NumPy SDF ray marcher, `render()`, `frame_image()`, `build_code_image()` |
| 7 | Ocean Drive ASCII first version |
| 8 | Ocean Drive 1986 refined version |
| 9 | Two of Us; four animated date scenes |

Files 1 and 2 are kept byte-for-byte in this archive. They execute their own Pygame display setup and top-level event loops; file 2 also loads an absent `kar.jpg`. They are not imported into the engine because doing so would take over the main window/event queue or fail on the missing image. The other source renderers are exposed through the adapter layer without editing their original files.
