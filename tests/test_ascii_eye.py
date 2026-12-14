import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.engine import VisualEngine
from scenes.source_adapters import CrimsonEyeSourceScene


def test_crimson_eye_adapter_uses_original_precomputed_setup_and_live_renderer():
    pygame.init()
    pygame.display.set_mode((1, 1))
    engine = VisualEngine(240, 160, fps=24)
    scene = CrimsonEyeSourceScene(engine)
    assert callable(scene.module._veins)
    assert callable(scene.module._build_lut)
    assert callable(scene.module.render_live)
    assert "veins" in scene.state
    assert "lut" in scene.state
    scene.update(1 / 60)
    scene.draw(pygame.Surface(scene.native_size))
    scene.on_exit()
    pygame.quit()
