# Python Görsel Engine V3.0 — Architecture

## Mission

Python Görsel Engine is a modular creative-coding runtime for deterministic graphics, procedural audio, cinematic scene choreography and high-quality video output. The Pygame CPU path remains the reliable baseline; NumPy vectorization and optional GPU shaders accelerate workloads where appropriate.

## Repository layout

```text
python-gorsel-engine/
├── core/
│   ├── engine.py
│   ├── renderer3d.py
│   ├── timeline.py
│   └── exporter.py
├── effects/
│   ├── crt.py
│   ├── glitch.py
│   ├── dither.py
│   └── ascii_fx.py
├── audio/
│   ├── loopback.py
│   ├── synth.py
│   └── media_hud.py
├── scenes/
│   └── scene modules
├── tests/
│   └── headless validation
├── docs/
├── ARCHITECTURE.md
├── README.md
├── requirements.txt
└── .gitignore
```

GitHub creates folders implicitly when files are committed beneath a path. Empty directories are not tracked; add a module, test or `.gitkeep` only when a directory must exist before its first implementation.

## Responsibility boundaries

### core/

Owns the runtime lifecycle and shared primitives.

- `engine.py`: Pygame initialization, event loop, scene lifecycle and frame orchestration.
- `renderer3d.py`: camera transforms, clipping, projection and geometry submission.
- `timeline.py`: deterministic cinematic time, time scaling, easing and property animation.
- `exporter.py`: offline frame rendering and FFmpeg process lifecycle.

Core modules must not import scene implementations. Dependencies should flow from scenes toward core interfaces, not the reverse.

### effects/

Independent post-processing units. Each effect exposes a narrow interface and owns its resources. Effects should be composable and should not mutate unrelated scene state.

### audio/

Owns loopback capture, procedural synthesis and media metadata. Audio capture/analysis may run on daemon workers; Pygame drawing and Surface operations stay on the main thread. Audio failure must degrade gracefully to silent operation.

### scenes/

Contains composition and orchestration only: entities, parameters, event responses and calls into core/effects/audio. Reusable rendering, audio and post-processing algorithms belong in their respective packages.

### tests/

Contains headless smoke tests, deterministic unit tests, numerical edge-case tests and performance/regression checks. Tests must not require a visible desktop window or audio device.

## Four permanent engineering laws

### Law 1 — Vectorization first, GPU when justified

Bulk particle updates, collision batches and pixel operations must not use Python per-element loops. Prefer NumPy arrays, broadcasting, masks and vectorized linear algebra. For computationally heavy image-space work, fractals and raymarching, use optional ModernGL/GLSL fragment shaders when profiling demonstrates a benefit.

This law applies to data-parallel workloads, not orchestration. Iterating a small list of timeline tracks, scene objects, event handlers or resource lifecycles is permitted. Avoid forcing vectorization onto irregular control flow where it makes correctness worse.

- Keep particle state in contiguous arrays where practical.
- Use vectorized collision candidate generation and resolution.
- Avoid materializing large broadcast intermediates unnecessarily.
- Profile CPU, memory bandwidth and GPU transfer costs before selecting an implementation.
- Preserve a CPU fallback when optional GPU support is unavailable.

### Law 2 — Cinematic timeline and easing

Scenes must support authored choreography rather than relying only on constant-speed animation.

- Timeline time is measured in seconds and advanced through delta time.
- A time-scale control supports slow motion, acceleration and pause.
- Easing includes cubic, elastic and exponential families, with in/out/in-out variants where meaningful.
- Animations can target camera values, scene parameters, effect intensity and transitions.
- Timeline evaluation is deterministic for a given time and track definition.
- Audio-reactive transitions consume timestamped beat/onset events; they must not depend on unpredictable polling inside the draw function.
- Simulation time and presentation time must be distinguishable when slow motion affects physics.

### Law 3 — Self-QA for every core/effect module

Every new core or effect module must include automated validation suitable for CI.

- Set `SDL_VIDEODRIVER=dummy` before Pygame display initialization.
- Render a known test frame and assert pixel standard deviation is greater than zero; also check that the frame is not uniformly black.
- Test finite values, valid dimensions and numerical boundary cases.
- Track frame delta values and assert the simulation receives bounded `dt`; clamp or subdivide large wall-clock deltas.
- Run repeated create/update/draw/destroy cycles and compare memory snapshots after warm-up with a documented tolerance. Garbage collection and allocator caching mean a single RSS reading is not proof of a leak.
- Verify resources, subprocesses, surfaces and mixer objects are released.
- Tests that require FFmpeg, audio hardware or a GPU must have explicit capability detection and a clear skip/fallback path.

### Law 4 — Determinism, lifecycle and graceful degradation

- Randomized scenes accept an explicit seed.
- Resource creation and destruction have clear ownership.
- Optional dependencies (ModernGL, FFmpeg, soundcard, Windows media APIs) are capability-checked.
- A missing optional dependency must not prevent unrelated scenes from running.
- Main-thread-only graphics operations stay on the main thread.
- Performance claims are based on repeatable measurements, not assumptions.

## Runtime and rendering contracts

- Use a bounded frame delta, for example `dt = min(clock.tick(FPS) / 1000.0, 0.05)`.
- Use a fixed-step accumulator for collision-sensitive simulation; rendering may interpolate between simulation states.
- Default presentation targets: 30 FPS standard, 24 FPS cinematic; export profiles may target 60 FPS.
- Pygame surfarray data is typically shaped `(W, H, RGB)`; transpose to `(H, W, RGB)` and make contiguous before writing RGB24 frames to FFmpeg.
- Near-plane clipping must generate intersection vertices; dropping a polygon vertex is not valid clipping.
- Cache fonts, glyph atlases and static surfaces outside the frame loop.
- Prefer object pools for transient effects and avoid per-frame allocation churn.

## Module contracts

Modules should document:
- Public classes/functions and expected units.
- Input shape, dtype, coordinate system and ownership.
- Optional dependencies and fallback behavior.
- Threading constraints.
- Determinism and random seed behavior.
- Tests and known performance limits.

## Migration strategy

The existing monolithic engine and scenes are the behavioral reference during migration. Move code into the package structure incrementally; do not rewrite all modules at once. Keep compatibility shims at the repository root only when existing scenes still import them. Each migration should include tests and a small runnable example before deleting the old implementation.

## Definition of done

A V3.0 module is complete when its API is documented, tests pass headlessly, numerical edge cases are covered, optional dependencies degrade gracefully, and performance has been measured on a representative scene.
