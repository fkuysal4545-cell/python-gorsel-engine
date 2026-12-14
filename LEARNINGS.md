# Engineering Learnings

## 2026-12-14 — V5.0 integrated module foundation

- Exponential modulation smoothing alpha=1-exp(-dt/tau) is frame-rate independent for a constant signal.
- Spatial hashing examines nearby cells only; pathological dense occupancy retains a quadratic worst case.
- Adaptive spectral flux uses positive spectral differences and rolling mean/deviation to avoid a fixed amplitude threshold.
- Polynomial smooth-min is min(a,b)-h²k/4 with h=max(k-|a-b|,0)/k; it is a visual blend, not volume-preserving physics.
- Value-noise fBm and domain warp are deterministic for a fixed seed. Lorenz/Aizawa use explicit Euler integration and require careful step size.
- Gray-Scott uses a periodic 9-point Laplacian with wraparound boundaries.
- Pygame surfarray is W,H,RGB; video writers require H,W,RGB and OpenCV requires RGB-to-BGR conversion.
- WinRT metadata is async and caller-scheduled. Physical loopback capture is not wired into this baseline.
- ModernGL context availability is probed safely. Shader source is supplied, but automatic GPU scene compositing remains future integration.
- The showcase is a CPU compositional demo, not yet a full SDF raymarch renderer or true 3D mesh showcase.
- MP4 output is silent; audio mux and timestamp synchronization are not implemented.
- CI tests numerical and CPU/headless paths. Real Windows audio, media sessions, GPU, FFmpeg encoding and target-device performance require separate acceptance tests.
