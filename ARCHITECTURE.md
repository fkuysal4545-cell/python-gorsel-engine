# V5.0 Ultimate Architecture

## Contracts

Scenes implement update(dt) for simulation and draw(surface) for presentation. Pygame surfaces remain main-thread-owned. Simulation deltas are bounded and random scenes accept explicit seeds.

## Core

- ModulationMatrix routes named LFO/audio/mouse/Timeline signals to target parameters with scale, offset, clamp, smoothing and combination.
- SpatialHashGrid accelerates 2D proximity search by cell occupancy. Pathological dense occupancy may still approach quadratic complexity.
- ThemeManager cycles five named palettes.
- VideoExporter writes 1080x1920/60 FPS MP4 via FFmpeg or OpenCV fallback. Audio mux is not implemented.
- MediaLoader decodes JPG, PNG and animated GIF.

## Audio and effects

SpectralFluxOnset analyses positive spectral differences with an adaptive rolling baseline. SynthEngine creates NumPy PCM notes. MediaHUD exposes optional async WinRT session metadata. SDF includes sphere/box and polynomial smooth minimum. Organic math includes value-noise fBm, domain warp, Lorenz/Aizawa and Gray-Scott. ShaderPipeline probes optional ModernGL and exposes GLSL CRT/bloom source. Film optics offers CPU halation and chromatic dispersion.

## Optional capabilities

GPU, physical audio, WinRT and FFmpeg are optional. A capability probe is not proof of hardware integration. CI validates deterministic CPU/headless behavior only.

## Quality gate

Every module must have numerical tests, headless rendering tests where applicable, cleanup review, and a dated LEARNINGS entry. Performance claims require repeatable target-hardware benchmarks.
