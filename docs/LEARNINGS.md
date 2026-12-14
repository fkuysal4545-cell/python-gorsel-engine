# Engineering Learnings

## 2026-12-14 — V5.0 integrated module foundation

- Exponential modulation smoothing alpha=1-exp(-dt/tau) is frame-rate independent for a constant signal.
- Spatial hashing examines nearby cells only; pathological dense occupancy retains a quadratic worst case.
- Adaptive spectral flux uses positive spectral differences and rolling mean/deviation to avoid a fixed amplitude threshold.
- Polynomial smooth-min is min(a,b)-h²k/4 with h=max(k-|a-b|,0)/k; it is a visual blend, not volume-preserving physics.
- Value-noise fBm and domain warp are deterministic for a fixed seed. Lorenz/Aizawa use explicit Euler integration and require careful step size.
- Gray-Scott uses a periodic 9-point Laplacian with wraparound boundaries.
- Pygame surfarray is W,H,RGB; video writers require H,W,RGB and OpenCV requires RGB-to-BGR conversion.
- Loopback audio now runs on a daemon worker, feeding spectral-flux onset analysis without touching Pygame surfaces off the main thread.
- Windows media metadata polling is isolated on a daemon thread and gracefully reports unavailable sessions on non-Windows hosts.
- ModernGL now compiles a fullscreen CRT/bloom pass and composites a Pygame frame when a standalone GL context is available; CPU post-processing remains the fallback.
- MP4 recording captures mono loopback PCM to WAV and muxes AAC with FFmpeg, trimming to the exact video frame duration. Without FFmpeg, OpenCV video and WAV sidecar are retained.
- MediaLoader now offers cached-font ASCII conversion, deterministic snow overlay, and scanline post processing.
- The showcase now renders a near-plane-clipped 3D wireframe mesh and a low-resolution CPU raymarched smooth-SDF metaball volume.
- CI validates headless CPU paths. Physical Windows loopback devices, WinRT sessions, GPU drivers, FFmpeg codec availability and target-laptop frame time still require acceptance testing on the user's machine.

- The portrait export path preserves source aspect ratio and letterboxes into 1080x1920 rather than stretching a landscape render.
- FFmpeg stderr is sent to DEVNULL during raw-frame streaming to avoid pipe backpressure deadlocks; mux diagnostics are captured separately after encoding.
- Spotify is selected by Windows media session AppUserModelID when present, with the active system media session as a safe fallback.
- MediaLoader's optional post chain composes scanlines, chromatic dispersion and halation after ASCII/snow rendering.

- MasterShowcase accepts dropped JPG/PNG/GIF files and routes them through the MediaLoader ASCII, snow, scanline, chromatic-dispersion and halation chain; A/N/P toggle the chain stages.
- Windows loopback prefers the explicit WASAPI loopback microphone exposed for the default speaker, with the speaker recorder as a compatibility fallback.

- Wallpaper publisher captures the active scene at a 60 FPS target into a bounded background JPEG queue; expensive compression and MP4/GIF encoding stay off the Pygame render thread.
- Seamless loop construction keeps the middle clip in temporal order, then crossfades the final 1.5 seconds into the opening 1.5 seconds. This makes both sides of the loop seam adjacent in time.
- Wallpaper Workshop release folders contain wallpaper.mp4, preview.gif and project.json; preview generation enforces the 20 MB ceiling.
- F11 switches the engine display to a borderless desktop-sized window and rebuilds size-dependent renderer/post-processing surfaces; toggling again restores the original window size.
- Contour Reveal uses OpenCV Canny/findContours and filled contour masks, with a NumPy Sobel/edge-pixel fallback when OpenCV is unavailable. Its 0–18 second choreography is driven by the shared Timeline API.
- CI checks deterministic loop blending, Workshop metadata, contour fallback, timeline phases and headless drawing. Actual Workshop upload, desktop GPU/codec behavior and target-laptop capture timing remain local acceptance checks.

- A standard head/tail crossfade overlays the 1.5-second ends, so the final seamless loop is shorter than the captured source by the overlap duration (12-second capture yields about 10.5 seconds at 60 FPS).
- Publisher frame compression runs on a bounded worker queue; Pygame's main thread only copies RGB bytes and enqueues them, avoiding per-frame JPEG encoding stalls.


## 2026-12-14 — V6.0 Studio Edition foundation

- StemSeparator produces four smoothed frequency-band control envelopes from loopback PCM. These are creative multiband proxies, not source-separated vocal/drum stems; true isolation requires an ML separator and higher compute cost.
- LyricsHUD parses LRC timestamps and performs optional syncedlyrics lookup on a daemon worker. Without authoritative Windows playback position, its fallback clock is approximate.
- PresetManager validates bounded JSON settings and ignores unknown keys; file drops are routed by extension.
- AutoDirector smooths music control envelopes into zoom, glitch, tunnel and particle-speed targets.
- L-system growth is bounded to avoid exponential memory blowups; Mandelbulb slices are intentionally low resolution for CPU fallback.
- SettingsStore persists user choices separately from packaged resources; resource_path resolves PyInstaller onefile extraction paths.
- The Studio menu is drawn and interacted with on the Pygame main thread; optional file selection uses tkinter and safely falls back if unavailable.


## 2026-12-14 — V6.1 Phlox release packaging

- Brand icon artwork is generated reproducibly with Pillow by `assets/generate_icon.py`; the Windows build invokes the generator before PyInstaller so the ICO exists and is included in the onefile bundle.
- The window icon is decoded through Pillow and converted to a Pygame RGBA surface instead of depending on SDL_image ICO support.
- `core/ffmpeg_utils.py` prefers imageio-ffmpeg's bundled executable and falls back to PATH.
- Windowed startup installs null stdout/stderr streams before importing the engine.
- Studio export preferences persist clean mode, duration, resolution, FPS, Fit/Fill, audio source, zoom and watermark settings.
- Media zoom uses the mouse wheel and clips the rendered image to its preview viewport; Fit preserves the whole image, Fill crops overflow.
- Loopback capture now supports default system output or default microphone; Oto-Ritim uses system loopback as its source.
- Timed MP4 capture stops at the selected frame count. Manual MP4 capture remains toggled by F12.
- CI validates generated ICO dimensions, preset settings, menu entries, metadata branding and optional FFmpeg lookup. Actual PyInstaller packaging, Windows device capture and GPU behavior still require a Windows acceptance run.

- MP4 recording wraps rather than replaces the active loopback callback, so live stem analysis remains active during capture and is restored after close.

- Wallpaper Publisher now supports a manual capture mode whose second F10 press flushes the queue and finalizes only the frames actually recorded; finite capture uses the configured frame target.
- If AAC muxing fails, the MP4 video fallback is retained together with its WAV sidecar rather than deleting the only captured audio.
- Wallpaper export polling exposes a percentage so the main-thread status HUD can show progress without drawing into the captured clean frame.


## 2026-12-14 — Procedural 3D ASCII Eye

- The eye field is evaluated on a compact NumPy grid; sphere depth, iris fibers/rings, pupil, catchlight and eyelid aperture are vectorized before ASCII quantization.
- Pupil tracking uses exponential smoothing, so the lag is frame-rate independent for a constant target.
- Automatic blinks use a close/open envelope and toggle the inverted luminance map at full closure; I toggles the target mode manually.
- Character rows are rendered with a cached monospace font through Pygame's text renderer. Export stays on the normal scene draw path, so F10 and F12 capture the same clean scene output.
- The scene is CPU-rendered at a character grid; it is not a GPU raymarch or physically simulated eyeball. Actual frame time depends on output resolution and character count.


## 2026-12-14 — Sidebar controls and external plugin runtime

- StudioMenu now builds a scrollable, mouse-driven sidebar with scene selection, an atmosphere selector, persisted effect checkboxes, plugin toggles and capture/file actions. Hit testing is based on the same row rectangles used for drawing so visual and interactive geometry stay aligned.
- Sidebar settings are persisted in settings.json. Legacy director, lyrics and watermark values are migrated into the new effect map when an older settings file has no effect map.
- External plugins are loaded from the executable's sibling plugins directory (or the repository plugins directory in source mode) with importlib.util.spec_from_file_location. A plugin exposes Plugin(engine) with update(dt) and draw(surface), or create_plugin(engine) returning an object with those methods.
- Each plugin is isolated behind exception handling: failed imports are reported in PluginManager.errors and runtime failures disable only the failing plugin. Plugins are trusted local Python code and can execute arbitrary code; only install plugins from sources you trust.
- The PyInstaller build copies top-level plugin .py files beside dist/PhloxStudio.exe after packaging, keeping them outside the one-file executable so users can add plugins without rebuilding.
- Headless tests cover plugin discovery, enable/update/draw lifecycle, import failure isolation and sidebar hit testing. Windows EXE launch and actual external plugin rendering still require acceptance testing on the target machine.


## 2026-12-14 — V6.2 Frosted Glass Studio UI

- StudioMenu is a four-tab panel (Scenes, Themes, Effects & Atmosphere, Export) with a downsample/upsample blur of the scene behind the panel, translucent dark acrylic tint, thin highlights and toggle geometry. Drawing and hit testing share row rectangles and a clipped content viewport.
- ThemeManager now exposes ten named palettes. The selected theme persists in settings; Master Showcase consumes the full palette, while other scenes receive a restrained primary-color accent wash.
- Atmosphere rendering includes ten modes: snow, cyber rain, Matrix rain, sparks, stars, fireflies/bokeh, god rays, sakura petals and timed lightning/storm. The overlay is rendered on the main Pygame thread.
- Export format persists as landscape or portrait. Landscape preview uses 960x540 and portrait preview uses a 540x960 window; export profiles map 720p/1080p/2K/4K to the selected aspect orientation. Wallpaper capture follows the same orientation.
- F12 remains a scene-local capture path for Master Showcase and ASCII Eye; scenes without a local recorder use the engine-level VideoExporter so Contour Reveal and Fractal Nature can also be captured. The engine-level path honors the selected finite duration and automatically closes after the requested frame count.
- Keyboard event dispatch now reserves controls for TAB, SPACE, F10, F11, F12 and ESC; letter-based scene/effect toggles are no longer forwarded to scenes. Mouse wheel remains available for supported media zoom and panel scrolling.
- CI adds headless checks for tab hit testing, theme registry, all atmosphere draw paths, selector actions, persistent setting updates and portrait/landscape preview switching. Enabled plugin drawing is placed before scene-local MP4 writes so the plugin visuals are present in those captures. Actual Windows window-manager scaling, acrylic appearance, GPU shader availability and full-resolution encoder performance still need local acceptance testing.


## 2026-12-14 — V6.3 Gallery Vault and performance pipeline

- Gallery entries use one folder per saved composition: thumb.png plus scene.json; metadata stores scene class, settings/effects, theme, atmosphere, seed, media path and timestamp. Resolve and validate entry paths before load/delete.
- Frozen builds must write user data beside sys.executable, not into the temporary PyInstaller extraction directory. The build step creates dist/vault/ beside PhloxStudio.exe.
- Keep the logical scene render surface at 960x540 landscape or 540x960 portrait, even when the borderless display is larger. Scale only for presentation and export; use the logical frame for recording and wallpaper capture to avoid capturing the sidebar.
- Reuse export surfaces and a contiguous HxWx3 uint8 buffer. Pygame surfarray views are WxHxRGB, so transpose into the reusable HxWx3 buffer before feeding FFmpeg/OpenCV.
- Cache static media processing by source frame, render size, zoom, fit and effect flags; run chromatic dispersion/halation only when the cached media render changes.
- Cache lyric, media HUD and ASCII row surfaces; use a bounded cache to avoid unbounded memory growth. Reuse particle integer/force arrays rather than allocating converted arrays every draw/update.
- The frosted panel blur refreshes every second frame. This halves blur work but intentionally permits a one-frame lag in the blurred background.
- DOUBLEBUF is attempted with a safe fallback because display drivers may not support the flag consistently. 60 FPS remains hardware/scene/export dependent and must be benchmarked on the target Windows laptop; headless CI cannot prove frame rate.


## 2026-12-14 — V7.0 Pro visual pipeline

- Google Fonts are fetched at build time into assets/fonts; runtime uses Inter and JetBrains Mono when present and falls back safely when offline. The Google Fonts variable TTF files are instantiated with fontTools at Inter wght=500/opsz=14 and JetBrains Mono wght=400, producing actual static TTF instances. If fontTools is unavailable, the raw variable TTF is retained as a safe fallback.
- The studio panel now targets a 460 px layout and uses the bundled font resolver for its primary typography. Remaining scene-specific labels should migrate to the same font helper as scenes are modernized.
- Color grading precomputes a cached 33³ RGB LUT per theme and applies trilinear interpolation to each image pixel. The cube is generated from shadow/midtone/highlight palette mapping, contrast shaping and chroma retention. The midtone weight must retain shape HxWx1; adding an extra singleton axis breaks broadcasting against the RGB palette.
- The high-density ASCII renderer samples image luminance on a 6x8 character cell grid and retains per-cell RGB tint. The renderer caches glyph surfaces by glyph and color; CPU cost scales with the number of cells.
- Contour Reveal now skeletonizes the Canny edge map before path extraction. OpenCV contrib thinning is used when available; otherwise iterative morphological skeletonization supplies a one-pixel binary ridge map. This is edge tracing, not filled contour painting.
- The OpenGL post shader explicitly flips the incoming texture Y coordinate. The raymarched eye uses a GLSL sphere intersection, procedural radial iris fibers, deep pupil, eyelid aperture, diffuse/specular lighting and mouse-driven gaze; the existing CPU ASCII field remains a fallback when standalone GL is unavailable.
- The initial scene is now an image-first drop zone. Dropped or selected images fill the canvas; O opens the file picker and A toggles dense ASCII. Full-screen image presentation is achieved with aspect-cover cropping, not by shrinking into a HUD thumbnail.
- The Spotify/media HUD uses a restrained acrylic card and reads timeline position/duration when Windows exposes them. If the platform does not provide valid timing, the bar is explicitly indeterminate rather than inventing playback progress.
- Windowed display uses pygame.RESIZABLE; the logical scene render surface remains at the configured preview resolution and is scaled to the resized window. Windows DPI, multi-monitor behavior, shader driver compatibility and perceived visual quality still require local acceptance on the target laptop.
- CI tests validate CPU image transforms and shader source contracts. They do not execute GLSL on an RTX 4060 or benchmark frame rate.

## 2026-12-14 — V8.0 Pro visual and interaction overhaul

- The studio sidebar owns the complete pointer gesture while the pointer is inside its rectangle. Capture begins on mouse-down and remains active through mouse-up, so scene handlers and file-drop launch actions cannot receive clicks made on UI controls.
- Scene selection is a toggle: selecting the active scene returns to WelcomeScene; the explicit home action also restores the clean image-first workspace. The obsolete Master Showcase scene is no longer listed in the scene picker or used at startup.
- Fractal Nature renders four deterministic families (golden-angle branching, Koch snowflake, recursive midpoint-displacement lightning, and radial mandala) into 2x Pillow canvases. Separate Gaussian bloom layers and Lanczos downsampling provide antialiasing without a collection of raw Pygame primitives.
- Contour Reveal draws the progressive one-pixel skeleton path into a binary mask, then composites two Gaussian-blurred color layers plus a sharp core. The edge core remains narrow while the bloom contributes the apparent neon volume.
- The eye shader uses the Inigo Quilez ellipsoid SDF approximation and sphere tracing; the GPU result is presented directly instead of being re-quantized into ASCII characters. The CPU fallback maps a full luminance raster to a color ramp and scales it to the output surface.
- Atmospheric particles are drawn on a 2x alpha surface and downsampled with smoothscale before compositing. This improves edge coverage for rain, snow, sparks, petals, fireflies and lightning at the cost of a larger temporary overlay.
- The ten cached 3D grading LUTs now blend a contrast curve with an ACES-style filmic toe/shoulder response before theme split-toning. This is a film-inspired transform, not a claim to reproduce proprietary Kodak or DaVinci Resolve LUT files.
- The placeholder example pulse plugin and the Master Showcase metaball render call were removed from the active project experience. The SDF utility module remains available as a reusable math module, but is no longer invoked by the Showcase scene.
- CI adds tests for scene toggle/home behavior, sidebar pointer ownership, all four fractal renderers, the direct eye shader contract and the full-color CPU fallback. GPU-driver rendering and Windows visual acceptance still require the target laptop.


## 2026-12-14 — V9.0 Ultimate Studio foundation (branch validation pending)

- DearPyGui is a separate native viewport rather than a Pygame child widget. The engine therefore owns a command queue and polls UI actions on its main loop; GPU/Pygame drawing remains on the engine thread. If DearPyGui cannot initialize, the legacy Pygame menu remains a compatibility fallback rather than silently preventing the app from opening.
- The V9 scene registry introduces a GLSL black-hole pass, an iridescent GLSL liquid surface, a FABRIK multi-leg crawler and a cached Canny contour scene. ModernGL standalone context creation is driver-dependent and each shader scene must fail safely when no standalone context exists.
- The image pipeline contains remap-based rain refraction, luminance-gradient parallax, bass shockwave chromatic displacement, analog RGB tape offsets, CRT barrel warp, dense colored ASCII, Bayer quantization, feedback tunnel and thresholded bloom. These are CPU NumPy/OpenCV/Pillow paths; optional use is not a guarantee of 60 FPS at every resolution.
- Color themes use generated 33³ RGB LUT cubes with trilinear interpolation and a filmic toe/shoulder curve. These are authored approximations inspired by cinema color science, not copied proprietary Kodak, Resolve or commercial LUT assets.
- Atmosphere layers are rasterized at 2x resolution with Pillow and downsampled with Lanczos before Pygame alpha composition. The visual quality improves edge coverage, but rendering a full-screen overlay every frame still has a measurable CPU cost.
- FFmpeg is launched with CREATE_NO_WINDOW where supported. F10 is treated as a state-aware toggle: capture stops while capturing and a second request during finalization is ignored instead of attempting a concurrent publisher start.
- GitHub Actions validates deterministic CPU behavior and imports; actual ModernGL driver rendering, Windows DearPyGui viewport behavior, target-machine visual acceptance and sustained FPS must be tested on the Windows laptop before release claims.

- WelcomeScene now owns optional LoopbackCapture/StemSeparator, AutoDirector, LyricsHUD and a background Windows media-session poller. Audio and WinRT metadata polling stay off the Pygame drawing thread; HUD drawing remains on the main thread. Windows playback metadata and lyrics lookup remain dependent on available session data and optional syncedlyrics.


## 2026-12-14 — V10.0 Glass Studio integration

- The DearPyGui native viewport and its command bridge were removed. Studio controls are rendered inside the main Pygame window; Windows Segoe UI/Arial fonts are preferred for Turkish glyph coverage.
- GlassControlPanel is a 440 px right-side acrylic panel with five tabs. While open, all pointer events are consumed by the UI layer; panel scrolling and hit testing use the same clipped content geometry.
- The theme selector exposes the untouched original look first, followed by sixteen cinematic grades. LUT data is generated as cached 33³ RGB cubes; the scene accent palette maps each cinematic grade to a compatible studio palette.
- Ocean Drive, Glowing Lilies, Upside Down, Gotham Noir and Titan Omnitrix are registered alongside the existing V9 GPU/IK scenes. The Ocean Drive implementation uses a compact perspective raster and optional OpenCV line drawing; it is not a full GTA map/game simulation.
- Crimson Eye setup precomputes vein, pore and palette arrays once per grid size. Resizing rebuilds those arrays; per-frame pupil tracking and heartbeat modulation reuse them.
- RainDropGlass contains a GLSL 3.3 pass and attempts a standalone ModernGL context lazily. If the driver/context is unavailable, the effect falls back to OpenCV remap. CPU Pixel Sorting is a beat-gated vectorized brightness mask/vertical shift.
- LiveCodePanel reads the active scene or selected photo-effect source file, caches a syntax-colored line-number surface by path/mtime, and draws only when enabled. Clean recording suppresses the code panel.
- Both video and Wallpaper Engine FFmpeg launches use CREATE_NO_WINDOW on Windows. The recording indicator is drawn at the top center and its timer resets when capture ends. WallpaperPublisher ignores stop/start requests during finalization.
- Headless tests cover UI structure, Turkish font fallback, LUT count/identity, atmosphere rendering, CPU effect shape contracts, scene drawing, FABRIK link lengths and PyInstaller module collection. They do not verify Windows font appearance, OpenGL driver output, target-laptop FPS, or a real EXE launch.


## V10.0 Source-faithful renderers and output contract

- Original numbered source files 1–9 from `-zel-deneme` are stored byte-for-byte in `third_party/zel_deneme/originals/`. Files 3–9 expose callable frame renderers; files 1 and 2 own their own top-level Pygame loops. File 2 also references a missing `kar.jpg`. Do not import those two scripts into the live process until a separate, non-invasive frame adapter and the missing asset are available.
- `source_adapters.py` imports the unchanged original sources by file path. It handles font path differences at the adapter boundary and converts H×W×RGB arrays to Pygame surfaces. The original render functions and source files are not rewritten.
- The engine now accepts a scene's `native_size`, builds the scene render surface at that exact size, chooses a matching portrait/landscape window orientation, and aspect-fits the presentation instead of stretching/cropping. Recording reads the native scene surface.
- Clownfish source is retained unchanged under the upstream MIT licence. Star Nest `XlfGRj` is retained unchanged with its MIT header. Black-hole `tsBXW3` is retained unchanged and requires its original Shadertoy iChannel0 image; the runtime fetches and caches that exact image. If unavailable, the renderer marks the input unavailable and uses a neutral black texture, not a replacement scene.
- The provided FABRIK `fabrik_step` is stored in `effects/fabrik.py` and covered by a segment-length/convergence test. It is only the solver; it is not represented as Slava Rybin's unpublished Crawlers source.
- The six `divyashrma18` repositories inspected have no licence files at the reviewed revisions. Their source/assets are not copied. The same applies to any visual technique that would require redistribution of their code.
- GPU rain glass now uses the GLSL path with reusable texture/framebuffer targets. If ModernGL is unavailable, it leaves the frame unchanged; no CPU imitation is substituted.
- V10.0 source audit intentionally removes prior generated scene modules from the selectable scene list. The scene registry is restricted to verified source adapters and the two attributed Shadertoy shaders.
- Performance remains unbenchmarked on the target Windows/RTX laptop. Native source dimensions, CPU ray marching and GPU readback can materially affect frame rate; 60 FPS is not guaranteed by the CI tests.

- The supplied rain shader's reversed `smoothstep(0.06, 0.01, d)` edge order is undefined in GLSL. The shader uses the mathematically equivalent defined form `1.0 - smoothstep(0.01, 0.06, d)`; this is a correctness fix, not a replacement visual algorithm.

- Source-backed scene renderers bypass the engine's legacy procedural atmosphere overlay. This prevents generated particles from being composited over a source renderer and keeps the original frame as the visible scene output; atmosphere overlays must be replaced with licensed/source-verified implementations before being re-enabled for these scenes.
