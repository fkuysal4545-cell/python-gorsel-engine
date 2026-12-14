from functools import lru_cache
import numpy as np
import pygame

RAMP = " .'\u0060^,:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

class ColorASCII:
    def __init__(self, cell_width=6, cell_height=8, font_path=None):
        self.cell_width = max(4, int(cell_width))
        self.cell_height = max(6, int(cell_height))
        self.font = pygame.font.Font(font_path, self.cell_height + 1) if font_path else pygame.font.Font(None, self.cell_height + 1)
        self.ramp = RAMP
        self._glyphs = {}

    def render(self, image, target_size, color=True):
        width, height = map(int, target_size)
        cols, rows = max(1, width // self.cell_width), max(1, height // self.cell_height)
        small = pygame.transform.smoothscale(image, (cols, rows))
        rgb = np.transpose(pygame.surfarray.array3d(small), (1, 0, 2)).astype(np.float32)
        lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
        gamma = np.power(np.clip(lum / 255.0, 0.0, 1.0), 0.72)
        indices = np.minimum(len(self.ramp) - 1, (gamma * (len(self.ramp) - 1)).astype(np.int32))
        output = pygame.Surface((cols * self.cell_width, rows * self.cell_height)).convert()
        output.fill((4, 5, 10))
        for y in range(rows):
            for x in range(cols):
                index = int(indices[y, x])
                glyph = self.ramp[index]
                tint = tuple(np.clip(rgb[y, x] * 1.12, 0, 255).astype(np.uint8)) if color else (220, 235, 240)
                key = (glyph, tint)
                rendered = self._glyphs.get(key)
                if rendered is None:
                    rendered = self.font.render(glyph, True, tint)
                    self._glyphs[key] = rendered
                output.blit(rendered, (x * self.cell_width, y * self.cell_height - 1))
        return pygame.transform.scale(output, (width, height))

