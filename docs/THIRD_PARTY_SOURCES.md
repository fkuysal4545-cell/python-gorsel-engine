# Third-party source and licence audit

## Integrated original sources

- **3D Clownfish & Anemone** — Aleksandr Sapozhkov, `sapozhkov/ascii-lab-public/01-clownfish/clownfish.py`. The original file is retained unchanged at `third_party/ascii_lab/01-clownfish/clownfish.py`; the upstream MIT licence is copied to `third_party/ascii_lab/LICENSE`. The engine adapter calls the original `grid(t, rows)`, `paint(chars, ink)` and `frame()` functions. Attribution: https://github.com/sapozhkov/ascii-lab-public/tree/main/01-clownfish
- **Crimson Eye, Christmas Cat & Music Box, ASCII Heart, 3D Plush Kitten, Ocean Drive 1986 and Two of Us** — preserved unchanged from the user's own `fkuysal4545-cell/-zel-deneme` repository. Source files are under `third_party/zel_deneme/originals/`; see `third_party/SOURCE_ARCHIVE.md` for the exact file map.
- **Star Nest** — Pablo Roman Andrioli (Kali), Shadertoy ID `XlfGRj`. The original source declares MIT. The exact Shadertoy source is retained under `effects/shaders/star_nest_original.glsl`; retain the copyright/licence notice in any redistribution. https://www.shadertoy.com/view/XlfGRj
- **Black hole with accretion disk** — set111, Shadertoy ID `tsBXW3`. The exact Image-pass source is retained under `effects/shaders/black_hole_set111_original.glsl`. Shadertoy's default licence for shaders without a separately stated licence is CC BY-NC-SA 3.0 Unported; attribution, non-commercial use and share-alike terms apply. Its Image pass references the original iChannel0 image at https://www.shadertoy.com/media/a/e6e5631ce1237ae4c05b3563eda686400a401df4548d0f9fad40ecac1659c46c.jpg. Do not silently replace that input with an invented texture. https://www.shadertoy.com/view/tsBXW3

## References not copied

- **Slava Rybin — Crawlers** is a visual artwork, not a published source-code repository. The author-described FABRIK method can be implemented from the algorithm supplied by the user, but there is no verified original crawler source to copy or claim as a port. https://iframe.verse.works/series/crawlers-by-slava-rybin
- **divyashrma18** repositories `lily`, `stangerThings`, `batman`, `attack-on-titans`, `GOT` and `ben10` have no licence files at the inspected main revisions. Their source code is therefore not copied or redistributed. Technique-level references are not a licence to reproduce their code or assets. Request permission from the author before copying any of these repositories.
