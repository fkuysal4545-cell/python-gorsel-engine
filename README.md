# Phlox Visual Studio — V12.0 Final

Phlox is a single-window Pygame visual engine. V10.0 focuses on integrating verifiable source renderers without redrawing or simplifying their scene algorithms. Original NumPy/Pillow RGB frames are passed into the engine at their declared native dimensions; the display layer preserves their aspect ratio instead of stretching or cropping them.

## Verified scene renderers

The scene selector contains only source-backed renderers currently wired into the engine:

1. **3D Clownfish & Anemone** — the original `grid(t, rows)`, three-layer `paint(chars, ink)` glow and `frame()` renderer from Aleksandr Sapozhkov's `ascii-lab-public`. Original file retained unchanged.
2. **Crimson Eye** — original NumPy 3D ASCII eye. `setup()` precomputes its vein field, character LUT and static eye arrays; `render_live()` produces the live RGB frame and follows pointer/click input.
3. **Event Horizon Black Hole** — set111's original Shadertoy Image-pass shader (`tsBXW3`) adapted to a ModernGL full-screen pass. The original iChannel0 image is downloaded from its original Shadertoy media URL on first use and cached under the user's home cache directory. If the texture cannot be retrieved, the scene reports the missing source input and uses a neutral black texture; that is a degraded mode, not the full original composition.
4. **Star Nest Volumetric Nebula** — Pablo Roman Andrioli's original `XlfGRj` shader, wrapped for ModernGL uniforms and framebuffer output.
5. **Christmas Cat & Music Box** — original `build_scene()`, `ParticlePool`, `render_frame()` and music-box audio engine.
6. **ASCII Heart — 30 Dil** — original 30-language heart renderer and frame composer.
7. **3D Plush Kitten** — original NumPy SDF/ray-marching renderer and optional built-in source-code panel.
8. **Ocean Drive 1986** — the refined original file 8 renderer, not the earlier re-created approximation in `scenes/sahne_ocean_drive.py`.
9. **Two of Us** — original four-scene animation and optional built-in source-code panel.

Original numbered files 1–9 are preserved byte-for-byte in `third_party/zel_deneme/originals/`. File 1 (ASCII Kaleidoscope) and file 2 (Last Night of the Year) are retained as source archives but are not selectable scenes yet: both own a top-level Pygame display/event loop, and file 2 also expects a `kar.jpg` asset that is absent from the source repository. Importing either directly would seize the main engine window or fail on the missing asset. See [the source archive map](third_party/SOURCE_ARCHIVE.md).

## Control panel

- `TAB` opens/closes the 440 px Glassmorphism panel inside the main Pygame window.
- Panel text uses Segoe UI / Arial fallbacks for Turkish glyphs.
- Tabs: **Sahneler**, **Temalar**, **Efektler**, **Atmosfer**, **Kayıt**.
- Mouse wheel scrolls the active tab. Pointer events are consumed while the panel is open so clicks do not reach the scene behind it.
- The first theme is **Orijinal (Temasız)**.

## 17 cinematic LUT themes

Orijinal (Temasız), Blade Runner 2049, The Batman Noir, John Wick Neon, Dune (Arrakis), Matrix Reloaded, Cyberpunk Edgerunners, Oppenheimer IMAX, Sin City Noir, Ghost of Tsushima, Amber CRT, Blood Moon, Vaporwave Sunset, Arctic Frost, Retro GameBoy, Solar Flare and Midnight Synth.

Each LUT is a cached 33×33×33 RGB cube. The original theme is an identity transform.

## Effects and atmospheres

### Post-processing
- GPU GLSL Rainy Window Glass (`RAINDROP_FRAG`) with reusable ModernGL texture/framebuffer targets. If the GPU context is unavailable, it leaves the source frame unchanged rather than drawing a CPU imitation.
- Kim Asendorf-style beat-gated Pixel Sorting.
- Bass-triggered shockwave/chromatic displacement.
- Color ASCII, cinematic VHS, curved CRT, Bayer dithering and ping-pong feedback.
- Optional Live Code Panel. It reads the actual active scene/effect source path, displays line numbers and syntax colors, and scrolls with the active code. Original scenes that already include their own code panel retain that panel rather than receiving a duplicate.

### Atmospheres
Kapalı, Snowfall, Rainier Mood, Matrix Rain and God Rays. All four active atmospheres are GLSL fragment programs executed through ModernGL on both photo and scene frames.

## Recording and shortcuts

| Key | Action |
|---|---|
| `TAB` | Toggle the in-window control panel |
| Mouse wheel | Scroll the open panel / code panel |
| `SPACE` | Pause/resume engine timeline |
| `F10` | Start/stop Wallpaper Engine capture |
| `F11` | Toggle borderless preview |
| `F12` | Start/stop MP4 recording |
| `ESC` | Exit |
| `M` | Mute/unmute Christmas Cat music box |
| `R` | Restart Christmas Cat sequence |

FFmpeg child processes use `CREATE_NO_WINDOW` on Windows. While F10/F12 recording is active, the main window shows the red **● KAYIT DEVAM EDİYOR** timer.

## Install and run

Python 3.12 is recommended.

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-media.txt
python run_engine.py
```

On Windows, `KUR_VE_EXE_YAP.bat` installs dependencies, preflights the source renderers and builds `dist/PhloxStudio.exe`.

## Rendering and performance notes

- Original source renderers keep their own native frame dimensions and RGB channel order. The engine scales only for window presentation; recording consumes the scene render surface. The optional GPU atmosphere shader is composited after scene/photo rendering without modifying the original source renderer.
- Clownfish, Plush Kitten and Ocean Drive preview copies use half-density character grids, reduced Gaussian glow radii and half-resolution output buffers upscaled with a ModernGL linear texture pass. F10/F12 bypass the preview copies and call the untouched full-resolution source modules.
- The Shadertoy shaders require a working OpenGL 3.3 / ModernGL context. GPU rendering and framebuffer readback still have CPU overhead.
- The 3D Plush Kitten and other NumPy/Pillow source renderers are CPU work. A 60 FPS cap is a target, not a measured guarantee. Performance must be benchmarked on the target Windows laptop and each scene.
- Linux headless CI cannot verify Windows PyInstaller startup, the Shadertoy network texture download, GPU driver compatibility or sustained 60 FPS.

## Source and licence boundaries

- Clownfish: upstream MIT licence is included at `third_party/ascii_lab/LICENSE`.
- Star Nest (`XlfGRj`): original shader identifies MIT licensing in its source header.
- Black hole (`tsBXW3`): Shadertoy default CC BY-NC-SA 3.0 Unported terms apply; attribution, non-commercial use and share-alike requirements must be preserved.
- The numbered `-zel-deneme` source files are from the user's own repository and are retained unchanged.
- The inspected `divyashrma18` repositories have no licence files at the inspected revisions. Their code/assets are not copied. Obtain permission before redistributing their source.

See [the full source/licence audit](docs/THIRD_PARTY_SOURCES.md) and [engineering learnings](docs/LEARNINGS.md).

- Preview-only Gaussian blur tuning lives in `scenes/renderers/`; the byte-for-byte original files under `third_party/` remain untouched and continue to be the source references for attribution and the live code panel.


## V12 render and post-process pipeline

The studio starts with `active_scene = None` and a black canvas; saved scene names are not restored on launch. The Cyber Crawler scene and its scene implementation have been removed; the reusable FABRIK inverse-kinematics helper remains available to legacy solver tests. The scene library includes Neon Contour Sketch, which caches OpenCV Canny contours from the loaded photo, orders contour paths with a nearest-neighbor endpoint walk and reveals the paths with two Gaussian bloom layers.

Clownfish, Plush Kitten and Ocean Drive preview copies use half-density character grids and preview Gaussian blur radii; F10/F12 switches to the untouched full-resolution source modules. The four ModernGL atmosphere shaders are Snowfall, Rainier Mood, Matrix Rain and God Rays. The selected program is applied after scene/photo rendering. If ModernGL or a compatible standalone GL context is unavailable, the pipeline leaves the source frame unchanged and reports the fallback state.

The Zel Deneme 1.py and 2.py concepts are hosted as engine-owned frame producers in `scenes/experimental_sources.py`; they do not create a second Pygame window or event loop. Missing `kar.jpg` artwork is replaced by a deterministic procedural winter texture, with ASCII conversion for the kaleidoscope scene. Windows media-session support is optional and its watcher is stopped when the scene exits.

The `Canlı Kod Paneli`, `Kinetik Şarkı Sözleri`, `Bas Şok Dalgası` and `Otomatik Yönetmen` controls are composed by the engine's final `post_process` stage. Audio-driven features use system loopback capture when enabled.
