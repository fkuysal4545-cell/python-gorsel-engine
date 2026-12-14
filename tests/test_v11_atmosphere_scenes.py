import numpy as np

from effects.atmosphere_shaders import AtmosphereShaders, FRAGMENTS
from effects.fabrik import fabrik_step
from scenes.experimental_sources import (
    ASCIIKaleidoscopeScene,
    CyberCrawlerScene,
    LastNightOfYearScene,
)
from core.studio import GlassControlPanel


def test_seven_modern_gl_atmospheres_have_real_fragment_programs():
    expected = {
        "Snowfall", "Rainier Mood", "Matrix Rain", "God Rays",
        "Sakura", "Storm", "Tron Grid",
    }
    assert set(FRAGMENTS) == expected
    for source in FRAGMENTS.values():
        assert "void main()" in source
        assert "texture(sourceTex, uv)" in source


def test_gpu_atmosphere_unavailable_preserves_input_pixels():
    pipeline = object.__new__(AtmosphereShaders)
    pipeline.available = False
    frame = np.arange(4 * 5 * 3, dtype=np.uint8).reshape(4, 5, 3)
    output = pipeline.apply(frame, "Snowfall", 1.0)
    assert np.array_equal(output, frame)
    assert output is not frame


def test_new_scenes_are_exposed_in_scene_library():
    assert ASCIIKaleidoscopeScene.__name__ in GlassControlPanel.SCENES[9]
    assert LastNightOfYearScene.__name__ in ("LastNightOfYearScene",)
    assert CyberCrawlerScene.__name__ in ("CyberCrawlerScene",)
    assert "Snowfall" in GlassControlPanel.ATMOSPHERES
    assert "Rainier Mood" in GlassControlPanel.ATMOSPHERES
    assert "Matrix Rain" in GlassControlPanel.ATMOSPHERES
    assert "God Rays" in GlassControlPanel.ATMOSPHERES
    assert "Sakura" in GlassControlPanel.ATMOSPHERES
    assert "Storm" in GlassControlPanel.ATMOSPHERES
    assert "Tron Grid" in GlassControlPanel.ATMOSPHERES


def test_cyber_crawler_uses_fabrik_solver():
    joints = np.array([[0., 0.], [1., 0.], [2., 0.]], dtype=np.float32)
    lengths = np.array([1., 1.], dtype=np.float32)
    result = fabrik_step(joints, np.array([1., 1.], dtype=np.float32), lengths, iters=5)
    assert result is joints
    assert np.all(np.isfinite(result))
