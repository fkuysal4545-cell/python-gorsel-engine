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


## Autonomous quality and self-training protocol

This protocol is mandatory before every change is committed or presented as a deliverable.

### 1. Pre-delivery self-review and dry-run
- Review each complete changed file and its call sites. Trace imports, names, object lifecycles, data shapes, numeric ranges, and error paths.
- Dry-run initialization, a normal update/draw cycle, boundary conditions, shutdown, and optional-dependency failure paths. Check missing imports, undefined names, division by zero, invalid shapes, non-finite values, and coordinates outside intended bounds.
- Every scene follows the Scene contracts: update(dt) owns simulation changes; draw(surface) owns presentation only.
- Review fixed-step behavior, frame-delta clamping, resource ownership, and cleanup. Never describe a mental review as an executed test.
- When execution is available, run the exact tests and record results. Otherwise add or strengthen tests and clearly mark execution as pending. Never claim unobserved tests passed.
- Do not commit a known failing change. Fix it, rerun relevant checks, then review the final diff.

### 2. Automated tests and GitHub Actions gate
- Every new scene or effect has a headless test under tests/ with SDL_VIDEODRIVER=dummy. Audio tests also use SDL_AUDIODRIVER=dummy.
- Cover construction, update, draw, boundary conditions, finite numeric state, and cleanup. Hardware-dependent tests use capability detection and skip or degrade gracefully.
- .github/workflows/test.yml runs pytest on pushes, pull requests, and manual dispatch using a supported Python version. CI installs runtime dependencies and pytest, then runs the complete suite.
- A commit is not described as CI-verified until its GitHub Actions run is observed and successful.

### 3. Continuous engineering learnings
- After each new scene, effect, or substantial technique, append a dated entry to LEARNINGS.md.
- Record engineering lessons, validated formulas or assumptions, useful parameter ranges, performance observations, test coverage, and known limitations.
- Distinguish measured values from estimates and hypotheses. Never invent benchmark results.
- Revisit relevant learnings before related work; update old guidance when tests or measurements supersede it.

### Delivery gate
A change is ready only after self-review, relevant automated tests, CI configuration, and a learning-log update. If a remote CI result cannot yet be observed, mark the delivery committed but CI-pending.

## Definition of done

A V3.0 module is complete when its API is documented, tests pass headlessly, numerical edge cases are covered, optional dependencies degrade gracefully, and performance has been measured on a representative scene.

## Advanced visual-systems standards

These standards extend the four engineering laws. They define reusable contracts and do not imply every technique is already implemented.

### 1. Ping-pong feedback buffers

- Stateful image feedback uses two equal-size render targets (Buffer A and Buffer B). Read only from the previous buffer and write only to the other; swap indices after composition. Never sample from and render into the same target in one pass.
- Composite the transformed previous frame with the current frame using additive energy blending so opaque scene backgrounds do not erase the feedback trail. Expose zoom, decay/opacity and rotation as validated parameters; artistic starting defaults may be zoom=1.01, decay=0.92 and subtle rotation.
- Provide explicit clear/reset on scene changes, toggles and resize. Clamp decay to [0, 1], require finite positive zoom and finite rotation, and prevent unbounded feedback energy.
- The CPU Pygame implementation is a compatibility path. GPU implementations should use ping-pong textures/framebuffers and shader passes to avoid full-frame CPU copies.
- Feedback is opt-in at engine level and toggled with F9 (reserved to avoid collisions with scene-specific F controls). Stateful buffers are owned by PostProcessor.

### 2. Live coding and safe hot reload

- Imported scene modules may be monitored using os.stat(path).st_mtime_ns (or os.path.getmtime) with a bounded polling interval; do not stat on every simulation substep.
- Reload on the main thread at a controlled frame boundary. Preserve the existing scene instance and engine Timeline so simulation time and audio objects are not needlessly restarted.
- The default strategy replaces the live instance class with the reloaded class, preserving instance state. This is safe only when class layout remains compatible. Structural changes that make class reassignment invalid must be reported without crashing rendering.
- Syntax/import/reload failures must leave the last working scene running and expose a diagnostic. Retry after a later file save.
- Run scenes as importable modules (for example, python -m scenes.scene_name) for automatic discovery. Direct __main__ scripts require explicit watcher registration; module-level side effects must be guarded by the standard main guard.
- Do not execute edited source on worker threads. File watching and module reload stay on the main thread; audio capture workers remain independent.

### 3. Modulation matrix

- A reusable Modulator maps named signal sources to named target parameters with explicit scale, offset, clamp range and optional smoothing.
- Standard sources: audio RMS/FFT bands, mouse speed/position, Timeline time, and LFO waveforms (sine, saw and pulse). Sources must expose normalized or documented units and timestamps where latency matters.
- Standard targets: camera zoom, hue, glitch intensity, particle speed, feedback decay/zoom, shader uniforms and SDF blend radius.
- Signal routing must be declarative and composable; one source may drive multiple targets, and multiple sources may be combined through explicit operations. Avoid hidden mutation in draw().
- Provide deterministic tests for waveform phase, normalization, clamping, smoothing and missing-source fallback. Audio-unavailable mode must continue with neutral/default signals.

### 4. SDF and smooth blending

- Signed Distance Functions return negative values inside a solid, zero on its boundary and positive values outside, using documented coordinate units.
- Primitive library should begin with sphere, rounded box, capsule and torus; compose shapes with hard union/intersection/subtraction before smooth operators.
- Polynomial smooth minimum for distances a and b with blend radius k>0:
  h = max(k - abs(a-b), 0) / k
  smin(a,b,k) = min(a,b) - (h*h*k*0.25)
- Validate finite inputs and positive blend radius; document that smooth blending changes apparent volume and does not preserve exact physical volume.
- Raymarching must use bounded iterations, a positive epsilon, maximum travel distance, finite-value checks and a clear miss path. 4D SDFs require explicit 4D coordinates and projection/time semantics; they are not equivalent to animated 3D SDFs.

### CPU/GPU parity and performance

- Every stateful effect has a deterministic reset path and explicit buffer ownership.
- CPU fallbacks are correctness references; GPU paths should be compared against small deterministic fixtures where practical.
- Benchmark feedback, modulation and raymarching at fixed resolution and workload. Record hardware, resolution, FPS and memory; never label unmeasured settings optimal.
