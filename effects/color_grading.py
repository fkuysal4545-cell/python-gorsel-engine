from functools import lru_cache
import numpy as np

THEMES = {
    "CYBERPUNK": ((8, 12, 34), (0, 220, 255), (255, 40, 180), 1.18, 1.08),
    "GOTHIC_NOIR": ((4, 5, 12), (112, 128, 158), (190, 205, 225), 1.34, 0.82),
    "MATRIX": ((0, 8, 2), (30, 255, 70), (170, 255, 190), 1.22, 0.92),
    "AMBER_CRT": ((18, 8, 0), (255, 155, 45), (255, 220, 145), 1.16, 0.9),
    "VAPORWAVE": ((24, 8, 48), (255, 90, 190), (70, 210, 255), 1.12, 1.08),
    "ARCTIC_FROST": ((4, 18, 32), (90, 205, 255), (225, 250, 255), 1.12, 0.96),
    "BLOOD_MOON": ((20, 0, 8), (225, 25, 55), (255, 160, 120), 1.26, 0.92),
    "GAMEBOY": ((8, 22, 12), (95, 145, 75), (210, 230, 155), 1.0, 0.9),
    "SOLAR_FLARE": ((34, 8, 0), (255, 105, 20), (255, 225, 105), 1.14, 1.12),
    "MIDNIGHT_SYNTH": ((10, 8, 30), (100, 90, 255), (235, 150, 255), 1.18, 1.0),
}

def _grade_formula(rgb, theme, strength):
    shadow, mid, highlight, contrast, saturation = THEMES.get(str(theme).upper(), THEMES["CYBERPUNK"])
    original = np.clip(np.asarray(rgb, dtype=np.float32)[..., :3], 0, 255)
    lum = original[..., 0] * 0.2126 + original[..., 1] * 0.7152 + original[..., 2] * 0.0722
    normalized = lum / 255.0
    contrast_curve = np.clip((normalized - 0.5) * contrast + 0.5, 0.0, 1.0)
    linear = np.power(normalized, 2.2)
    filmic = (linear * (2.51 * linear + 0.03)) / np.maximum(linear * (2.43 * linear + 0.59) + 0.14, 1e-6)
    filmic = np.clip(filmic / 1.04, 0.0, 1.0)
    tonal = np.clip(contrast_curve * 0.68 + filmic * 0.32, 0.0, 1.0)
    low_weight = np.clip(1.0 - normalized * 2.0, 0.0, 1.0)[..., None]
    high_weight = np.clip((normalized - 0.45) * 1.82, 0.0, 1.0)[..., None]
    mid_weight = np.clip(1.0 - low_weight - high_weight, 0.0, 1.0)
    palette = low_weight * np.asarray(shadow, dtype=np.float32) + mid_weight * np.asarray(mid, dtype=np.float32) + high_weight * np.asarray(highlight, dtype=np.float32)
    graded_luma = tonal[..., None] * 255.0
    chroma = (original - lum[..., None]) * saturation
    graded = palette * 0.62 + graded_luma * 0.38 + chroma * 0.48
    amount = float(np.clip(strength, 0.0, 1.0))
    return np.clip(original * (1.0 - amount) + graded * amount, 0, 255)

@lru_cache(maxsize=20)
def build_lut(theme="CYBERPUNK", size=33, strength=1.0):
    size = max(2, int(size))
    axis = np.linspace(0.0, 255.0, size, dtype=np.float32)
    red, green, blue = np.meshgrid(axis, axis, axis, indexing="ij")
    cube = np.stack((red, green, blue), axis=-1)
    return _grade_formula(cube, theme, float(strength)).astype(np.uint8)

def grade_rgb(rgb, theme="CYBERPUNK", strength=1.0):
    source = np.asarray(rgb)
    if source.ndim < 3 or source.shape[-1] < 3:
        raise ValueError("RGB image must have at least three channels")
    if float(strength) <= 0.0:
        return np.clip(source[..., :3], 0, 255).astype(np.uint8, copy=True)
    size = 33
    lut = build_lut(str(theme).upper(), size, float(np.clip(strength, 0.0, 1.0)))
    coords = np.clip(source[..., :3].astype(np.float32) / 255.0 * (size - 1), 0.0, size - 1)
    low = np.floor(coords).astype(np.int16)
    high = np.minimum(low + 1, size - 1)
    frac = coords - low
    r0,g0,b0 = low[...,0],low[...,1],low[...,2]
    r1,g1,b1 = high[...,0],high[...,1],high[...,2]
    fr,fg,fb = frac[...,0:1],frac[...,1:2],frac[...,2:3]
    c000=lut[r0,g0,b0].astype(np.float32)
    c001=lut[r0,g0,b1].astype(np.float32)
    c010=lut[r0,g1,b0].astype(np.float32)
    c011=lut[r0,g1,b1].astype(np.float32)
    c100=lut[r1,g0,b0].astype(np.float32)
    c101=lut[r1,g0,b1].astype(np.float32)
    c110=lut[r1,g1,b0].astype(np.float32)
    c111=lut[r1,g1,b1].astype(np.float32)
    low_plane=(c000*(1-fb)+c001*fb)*(1-fg)+(c010*(1-fb)+c011*fb)*fg
    high_plane=(c100*(1-fb)+c101*fb)*(1-fg)+(c110*(1-fb)+c111*fb)*fg
    result=low_plane*(1-fr)+high_plane*fr
    return np.clip(result,0,255).astype(np.uint8)

def grade_surface(surface, theme, strength=1.0):
    import pygame
    pixels = np.transpose(pygame.surfarray.array3d(surface), (1, 0, 2))
    graded = grade_rgb(pixels, theme, strength)
    result = pygame.image.frombuffer(graded.tobytes(), (graded.shape[1], graded.shape[0]), "RGB").copy()
    return result
