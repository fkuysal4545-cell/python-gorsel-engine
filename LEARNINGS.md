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
