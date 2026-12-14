# Engineering Learnings

Verified lessons from the Python Görsel Engine project. Measured results and design hypotheses must remain distinct.

## 2026-12-14 — V3.0 autonomous QA, synthesis and circular collision

- Headless graphics tests set SDL_VIDEODRIVER=dummy before Pygame initialization; audio tests also set SDL_AUDIODRIVER=dummy.
- The mixer may already exist. Synthesized PCM adopts the active mixer's sample rate and channel count so stereo output shape and pitch remain correct.
- SynthEngine owns the mixer channels it uses and stops those channels on close, avoiding orphaned notes after scene teardown.
- Circular collision projects a penetrated particle to radius minus particle_radius along the normalized radial vector. Reflect velocity only when its normal component points outward; inward motion should not receive a second bounce.
- Negative and non-finite simulation deltas are rejected; zero delta is a no-op.
- A quiet octave layer (relative energy 0.22) enriches collision notes. This is an authored sound-design parameter, not a measured optimum.

### Current authored parameters and limitations

- Fixed simulation step: 1/120 s; frame-delta cap: 0.05 s; maximum substeps: 8.
- Circle restitution: 0.985; gravity: 115 px/s². These are scene choices, not benchmark-derived optima.
- Synth defaults: 44.1 kHz when it creates the mixer, 0.22-second notes, volume 0.28. An existing mixer sample rate takes precedence.
- The scene still models one particle. Vectorized multi-particle collision and GPU bloom remain future work.

### Coverage added

- Headless scene update/draw, finite-state, boundary-reflection, and zero-delta checks.
- Pentatonic note mapping, generated PCM bounds, and graceful audio fallback.
- GitHub Actions runs pytest for pushes, pull requests, and manual dispatch.

### Verification status

- The user's pre-existing 13 unittest checks were observed passing on Windows/Python 3.12 before this update.
- New tests and CI are committed in this change. Do not claim the cloud run passed until its Actions result is inspected.


## 2026-12-14 — Analytic curl field and 8,000-particle interactive flow

- A two-dimensional divergence-free field can be constructed from a scalar stream function ψ using velocity (∂ψ/∂y, -∂ψ/∂x). The analytic construction avoids a costly per-particle noise-gradient finite difference.
- The current field is a small deterministic sum of sinusoidal modes. It is a procedural curl field, not a full Perlin/Simplex curl-noise implementation or a Navier–Stokes fluid solver; this distinction matters when describing physical accuracy.
- Mouse vortex force is tangential with Gaussian radial falloff and strength modulated by pointer speed. The gravity well uses a softened radial denominator so the force remains finite at the exact center. Shockwave impulse is a Gaussian radial ring.
- The 8,000 particle state is stored in contiguous NumPy arrays. Particle advection, force evaluation, speed limiting, wrapping and color interpolation are array operations; Python loops are only used for the small fixed set of field modes and static background grid lines, not over individual particles.
- Trail rendering uses a persistent RGB surface, multiplicative fade, and NumPy indexed accumulation. Bloom is approximated with downsample/upsample smoothing on the CPU; it is not a physically based HDR bloom or GPU shader.
- Color mapping moves from blue through purple to near-white as speed increases. This is a visual mapping, not a physical temperature model.
- Interactive controls: left mouse hold = speed-reactive vortex, right mouse hold = gravity well, double left click = expanding shockwave.
- Authored starting parameters: 8,000 particles, field scale 0.0032, drag 0.992 per nominal 60 Hz frame, speed cap 245 px/s. These are initial artistic settings, not benchmark-proven optima. Actual FPS and memory must be measured on the target GPU/CPU before making performance claims.
- Added headless coverage for field finiteness, numerical divergence, force modes, 8,000-particle update/draw and mouse interactions. CI result must be inspected before claiming cloud validation.


### Follow-up numerical review

- The scalar vorticity sign was checked against the definition ∂v_y/∂x − ∂v_x/∂y and corrected. The headless numerical test now compares the analytic expression with centered finite differences.
- Particle raster accumulation now uses a reusable uint32 accumulation buffer before clamping to uint8. Direct accumulation into uint8 could wrap on dense pixels instead of saturating, producing incorrect dark speckles.
- The scene keeps a static background grid visible by additive compositing of the persistent particle trail. The full-size bloom target is cached to avoid allocating a new full-resolution Surface each frame.

## 2026-12-14 — Ping-pong feedback and live scene reload

- Stateful feedback requires strict read/write separation: read the prior frame from one buffer, composite into the other, then swap. Sampling and writing the same target risks undefined feedback and visual corruption in GPU APIs.
- The CPU PostProcessor owns two display-format surfaces. It transforms the previous composite with configurable zoom, rotation and decay, then additively composites the current frame so opaque backgrounds do not erase the retained trail. The engine exposes this as opt-in with the F9 key; clearing feedback prevents old frames leaking across a toggle.
- CPU defaults are zoom 1.01, decay 0.92 and rotation 0.12 degrees per frame. These are artistic starting values, not benchmark-validated optima. CPU rotozoom allocates a transformed surface per active frame; a future GPU ping-pong texture path is preferred at high resolutions.
- Hot reload polls imported scene source timestamps at a bounded interval and reloads on the main thread. Replacing the active instance class preserves its state, Timeline, and scene-owned audio objects instead of reconstructing the scene.
- Hot reload requires an importable module and compatible class layout. Launch packaged scenes with python -m scenes.scene_name. When a scene runs as __main__, the engine derives its package module from the source path and imports a reloadable module copy. Syntax errors and incompatible class layouts are captured in hot_reload_error while the current instance remains active.
- Added headless checks for feedback persistence and live class replacement while preserving scene identity. Their CI result must be inspected before claiming success.
- Architecture documentation now defines Modulation Matrix and SDF/smooth-min contracts, including signal normalization, smoothing, SDF sign convention, polynomial smooth-min, and bounded raymarch requirements. Those two systems are documented standards at this stage, not yet runtime modules.


### CI-driven correction

- The first feedback test run exposed two issues: opaque black scene backgrounds hid the previous frame, and the ping-pong test incorrectly assumed a fixed buffer index rather than checking that the index alternates. Feedback composition now uses additive blending, and the test asserts a relative index swap.
- The first hot-reload fixture also exposed escaped-newline construction in its temporary source file; the fixture now writes valid Python source with real line breaks. The corrected fixture imports and reloads a temporary Scene subclass.
- These are examples of why the Actions result is a required delivery gate. Only the latest successful run should be treated as validation.
