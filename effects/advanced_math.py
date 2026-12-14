import math

import numpy as np


_MODE_WAVES = np.array([
    [1.00, 0.37, 1.00, 0.73, 0.00],
    [0.43, 1.00, 1.71, 1.19, 1.30],
    [1.37, -0.61, 0.82, 1.91, 2.40],
    [-0.72, 1.31, 1.43, 0.51, 3.10],
    [1.83, 0.92, 0.57, 1.47, 4.20],
], dtype=np.float64)


def curl_noise_2d(positions, time=0.0, scale=0.0035, strength=1.0):
    """Evaluate a deterministic divergence-free 2D curl field for Nx2 positions.

    The scalar potential is a sum of smooth sinusoidal modes. Velocity is
    (dψ/dy, -dψ/dx), so its analytic divergence is zero up to floating error.
    This is a compact procedural curl field, not a sampled Perlin-noise solver.
    """
    points = np.asarray(positions, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError("positions must have shape (N, 2)")
    if not np.isfinite(points).all() or not math.isfinite(float(time)):
        raise ValueError("positions and time must be finite")
    if not math.isfinite(float(scale)) or scale <= 0.0:
        raise ValueError("scale must be positive and finite")
    if not math.isfinite(float(strength)):
        raise ValueError("strength must be finite")
    x = points[:, 0] * scale
    y = points[:, 1] * scale
    vx = np.zeros(points.shape[0], dtype=np.float64)
    vy = np.zeros(points.shape[0], dtype=np.float64)
    for kx, ky, amplitude, frequency, phase in _MODE_WAVES:
        angle = kx * x + ky * y + time * frequency + phase
        wave = np.cos(angle) * amplitude
        vx += -ky * wave
        vy += kx * wave
    return np.column_stack((vx, vy)) * (float(strength) * scale * 260.0)


def vorticity_2d(positions, time=0.0, scale=0.0035, strength=1.0):
    """Return scalar curl (∂v_y/∂x - ∂v_x/∂y) for the analytic field."""
    points = np.asarray(positions, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError("positions must have shape (N, 2)")
    if not np.isfinite(points).all() or not math.isfinite(float(time)):
        raise ValueError("positions and time must be finite")
    if not math.isfinite(float(scale)) or scale <= 0.0 or not math.isfinite(float(strength)):
        raise ValueError("scale must be positive and strength must be finite")
    x = points[:, 0] * scale
    y = points[:, 1] * scale
    laplacian = np.zeros(points.shape[0], dtype=np.float64)
    for kx, ky, amplitude, frequency, phase in _MODE_WAVES:
        angle = kx * x + ky * y + time * frequency + phase
        laplacian -= (kx * kx + ky * ky) * amplitude * np.sin(angle)
    return laplacian * (float(strength) * scale * scale * 260.0)


def vortex_force(positions, center, mouse_velocity=(0.0, 0.0), radius=190.0, strength=1.0):
    """Tangential mouse vortex with mouse-speed-dependent magnitude."""
    points = np.asarray(positions, dtype=np.float64)
    origin = np.asarray(center, dtype=np.float64)
    mouse_v = np.asarray(mouse_velocity, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] != 2 or origin.shape != (2,) or mouse_v.shape != (2,):
        raise ValueError("invalid point, center or mouse velocity shape")
    if radius <= 0.0 or not math.isfinite(float(radius)):
        raise ValueError("radius must be positive and finite")
    delta = points - origin
    distance_sq = np.sum(delta * delta, axis=1)
    distance = np.sqrt(distance_sq) + 1e-9
    falloff = np.exp(-distance_sq / (2.0 * radius * radius))
    mouse_speed = np.linalg.norm(mouse_v)
    direction = np.column_stack((-delta[:, 1], delta[:, 0])) / distance[:, None]
    return direction * (float(strength) * (0.35 + min(mouse_speed / 900.0, 2.4)) * falloff)[:, None]


def gravity_well_force(positions, center, radius=230.0, strength=950.0):
    """Softened radial attraction; finite at the well center."""
    points = np.asarray(positions, dtype=np.float64)
    origin = np.asarray(center, dtype=np.float64)
    delta = origin - points
    distance_sq = np.sum(delta * delta, axis=1)
    falloff = np.exp(-distance_sq / (2.0 * radius * radius))
    denominator = np.sqrt(distance_sq + 100.0)
    return delta / denominator[:, None] * (float(strength) * falloff)[:, None]


def shockwave_impulse(positions, center, radius, width=34.0, strength=520.0):
    """Radial Gaussian ring impulse, vectorized for an Nx2 point array."""
    points = np.asarray(positions, dtype=np.float64)
    origin = np.asarray(center, dtype=np.float64)
    delta = points - origin
    distance = np.sqrt(np.sum(delta * delta, axis=1)) + 1e-9
    ring = np.exp(-0.5 * ((distance - float(radius)) / max(float(width), 1e-6)) ** 2)
    return delta / distance[:, None] * (float(strength) * ring)[:, None]
