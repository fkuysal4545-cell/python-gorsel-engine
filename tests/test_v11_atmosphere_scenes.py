import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

from effects.atmosphere_shaders import AtmosphereShaders, FRAGMENTS
from scenes.experimental_sources import (
    ASCIIKaleidoscopeScene,
    LastNightOfYearScene,
)
from core.studio import GlassControlPanel


def test_four_modern_gl_atmospheres_have_real_fragment_programs():
    expected = {
        "Snowfall", "Rainier Mood", "Matrix Rain", "God Rays",
    }
    assert set(FRAGMENTS) == expected
    for source in FRAGMENTS.values():
        assert "void main()" in source
        assert "texture(sourceTex" in source


def test_gpu_atmosphere_unavailable_preserves_input_pixels():
    pipeline = object.__new__(AtmosphereShaders)
    pipeline.available = False
    frame = np.arange(4 * 5 * 3, dtype=np.uint8).reshape(4, 5, 3)
    output = pipeline.apply(frame, "Snowfall", 1.0)
    assert np.array_equal(output, frame)
    assert output is not frame


def test_new_scenes_are_exposed_in_scene_library():
    assert GlassControlPanel.SCENES[9] == "ASCII Kaleidoscope"
    assert GlassControlPanel.SCENES[10] == "Last Night of the Year"
    assert GlassControlPanel.SCENES[11] == "Neon Contour Sketch"
    assert "Snowfall" in GlassControlPanel.ATMOSPHERES
    assert "Rainier Mood" in GlassControlPanel.ATMOSPHERES
    assert "Matrix Rain" in GlassControlPanel.ATMOSPHERES
    assert "God Rays" in GlassControlPanel.ATMOSPHERES
    assert GlassControlPanel.ATMOSPHERES == ("Kapalı", "Snowfall", "Rainier Mood", "Matrix Rain", "God Rays")


def test_new_source_adapters_draw_headlessly():
    pygame.init()
    pygame.display.set_mode((1, 1))
    engine = SimpleNamespace()
    kaleidoscope = ASCIIKaleidoscopeScene(engine)
    kaleidoscope.update(1.0 / 60.0)
    kaleidoscope.draw(pygame.Surface(kaleidoscope.native_size))
    year_end = LastNightOfYearScene(engine)
    year_end.update(1.0 / 60.0)
    year_end.draw(pygame.Surface(year_end.native_size))
    year_end.on_exit()
    pygame.quit()
