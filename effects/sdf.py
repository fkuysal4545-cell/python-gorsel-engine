import numpy as np
import pygame

def sphere_sdf(points, center=(0, 0, 0), radius=1):
    p = np.asarray(points, dtype=np.float32)
    c = np.asarray(center, dtype=np.float32)
    if p.shape[-1] != 3 or radius <= 0:
        raise ValueError("expected (...,3) and positive radius")
    return np.linalg.norm(p - c, axis=-1) - radius

def box_sdf(points, half_size=(1, 1, 1)):
    q = np.abs(np.asarray(points)) - np.asarray(half_size)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(np.max(q, axis=-1), 0)

def smooth_min(a, b, k):
    if not np.isfinite(k) or k <= 0:
        raise ValueError("k must be positive")
    h = np.maximum(k - np.abs(np.asarray(a) - np.asarray(b)), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25

def metaball_field(points, centers, radii, blend=0.35):
    vals = [sphere_sdf(points, c, r) for c, r in zip(centers, radii)]
    if not vals:
        raise ValueError("empty metaballs")
    out = vals[0]
    for value in vals[1:]:
        out = smooth_min(out, value, blend)
    return out

def render_metaballs(surface, time_value=0.0, scale=0.78, resolution=(180, 112)):
    w, h = surface.get_size()
    rw, rh = max(48, int(resolution[0])), max(32, int(resolution[1]))
    xs = np.linspace(-1.65, 1.65, rw, dtype=np.float32)
    ys = np.linspace(-1.05, 1.05, rh, dtype=np.float32)
    xx, yy = np.meshgrid(xs, ys)
    centers = np.array([
        [0.52*np.sin(time_value*0.83), 0.34*np.cos(time_value*1.17), 0.0],
        [-0.48*np.cos(time_value*0.71), 0.30*np.sin(time_value*1.03), 0.12],
        [0.18*np.sin(time_value*1.31), -0.42*np.cos(time_value*0.67), -0.08]
    ], dtype=np.float32)
    radii = (0.66, 0.59, 0.54)
    z = np.full_like(xx, -2.9)
    direction = np.stack((xx, yy, np.full_like(xx, 2.9)), axis=-1)
    direction /= np.linalg.norm(direction, axis=-1, keepdims=True)
    distance = np.zeros_like(xx)
    hit = np.zeros_like(xx, dtype=bool)
    for _ in range(38):
        points = np.stack((xx, yy, z), axis=-1)
        d = metaball_field(points, centers, radii, 0.48)
        active = (~hit) & (d > 0.006)
        distance += np.where(active, np.maximum(d, 0.012), 0.0)
        z += np.where(active, direction[..., 2] * np.maximum(d, 0.012), 0.0)
        hit |= d <= 0.006
        if hit.all():
            break
    mask = hit
    eps = 0.008
    p = np.stack((xx, yy, z), axis=-1)
    nx = metaball_field(p + (eps, 0, 0), centers, radii, 0.48) - metaball_field(p - (eps, 0, 0), centers, radii, 0.48)
    ny = metaball_field(p + (0, eps, 0), centers, radii, 0.48) - metaball_field(p - (0, eps, 0), centers, radii, 0.48)
    nz = metaball_field(p + (0, 0, eps), centers, radii, 0.48) - metaball_field(p - (0, 0, eps), centers, radii, 0.48)
    normal = np.stack((nx, ny, nz), axis=-1)
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    light = np.clip(np.sum(normal * np.array([0.35, 0.55, -0.76], dtype=np.float32), axis=-1), 0, 1)
    glow = np.clip(1.0 - np.abs(metaball_field(np.stack((xx, yy, z), axis=-1), centers, radii, 0.48))*2.0, 0, 1)
    rgb = np.zeros((rh, rw, 3), dtype=np.uint8)
    rgb[..., 0] = np.where(mask, 45 + light*75 + glow*45, 0).astype(np.uint8)
    rgb[..., 1] = np.where(mask, 125 + light*90 + glow*45, 0).astype(np.uint8)
    rgb[..., 2] = np.where(mask, 185 + light*65 + glow*55, 0).astype(np.uint8)
    layer = pygame.image.frombuffer(rgb.tobytes(), (rw, rh), "RGB").copy()
    layer = pygame.transform.smoothscale(layer, (w, h))
    layer.set_colorkey((0, 0, 0))
    surface.blit(layer, layer.get_rect(center=(w//2, h//2)))
    return surface
