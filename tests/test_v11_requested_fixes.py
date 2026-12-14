import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame
from PIL import Image

from core.color_lut import apply_lut, build_channel_luts
from core.engine import VisualEngine
from core.studio import SettingsStore, StudioMenu
from scenes.sahne_black_hole import BlackHoleScene
from scenes.neon_contour_sketch import NeonContourSketchScene, NeonContourSketchRenderer


def test_channel_luts_are_cached_256_entry_uint8_tables():
    luts = build_channel_luts("Blood Moon")
    assert len(luts) == 3
    assert all(table.shape == (256,) and table.dtype == np.uint8 for table in luts)
    assert build_channel_luts("Blood Moon") is luts


def test_apply_lut_uses_channel_indexing_and_returns_uint8_rgb():
    frame = np.arange(256, dtype=np.uint8).reshape(16, 16)
    rgb = np.stack((frame, frame, frame), axis=-1)
    result = apply_lut(rgb, "Blade Runner 2049")
    red, green, blue = build_channel_luts("Blade Runner 2049")
    assert result.dtype == np.uint8
    assert np.array_equal(result[..., 0], red[frame])
    assert np.array_equal(result[..., 1], green[frame])
    assert np.array_equal(result[..., 2], blue[frame])


def test_settings_default_to_blank_studio():
    assert SettingsStore.DEFAULTS["scene"] is None


def test_home_action_clears_scene_and_scene_toggle_uses_real_class_name():
    pygame.init()
    pygame.display.set_mode((1, 1))
    engine = VisualEngine(160, 120)
    menu = engine.studio_menu
    menu.tab = 0
    engine.settings.values["scene"] = "CrimsonEyeSourceScene"
    rows = menu._build_rows(engine.settings.values, [])
    active = [row for row in rows if row[0] == "scene" and row[2] == "Crimson Eye"]
    assert active
    assert active[0][1] == 1
    engine._studio_action(("home",))
    assert engine.active_scene is None
    assert engine.settings.values["scene"] is None
    pygame.quit()


def test_photo_file_loads_without_an_active_scene(tmp_path):
    pygame.init()
    pygame.display.set_mode((1, 1))
    path = tmp_path / "photo.png"
    Image.new("RGB", (320, 200), (200, 80, 40)).save(path)
    engine = VisualEngine(160, 120)
    engine._load_image_file(str(path))
    assert engine.active_scene is None
    assert engine.current_image_path == str(path)
    assert engine.image_surface is not None
    assert engine.image_surface.get_size() == (engine.w, engine.h)
    pygame.quit()



def test_black_hole_channel_texture_is_deterministic_numpy_noise():
    first = BlackHoleScene._noise_texture_array(seed=111, size=128)
    second = BlackHoleScene._noise_texture_array(seed=111, size=128)
    assert first.shape == (128, 128, 3)
    assert first.dtype == np.uint8
    assert np.array_equal(first, second)
    assert int(first.min()) < 100
    assert int(first.max()) > 150
    assert float(first.std()) > 10.0


def test_neon_contour_scene_caches_glow_and_draws_progressively(tmp_path):
    pygame.init()
    pygame.display.set_mode((1, 1))
    path = tmp_path / "source.png"
    image = np.zeros((96, 128, 3), dtype=np.uint8)
    image[20:76, 30:98] = (240, 240, 240)
    Image.fromarray(image).save(path)
    engine = type("Engine", (), {"current_image_path": str(path)})()
    scene = NeonContourSketchScene(engine)
    canvas = pygame.Surface(scene.native_size)
    scene.draw(canvas)
    cached = scene.renderer._cache_id
    assert scene.renderer._glow.shape == (96, 128, 3)
    for _ in range(360):
        scene.update(0.05)
    scene.draw(canvas)
    assert scene.renderer._cache_id == cached
    assert scene.renderer.progress == 1.0
    assert pygame.surfarray.array3d(canvas).max() > 0
    pygame.quit()


def test_neon_contour_renderer_reuses_cached_glow_between_frames():
    pygame.init()
    source = np.zeros((64, 96, 3), dtype=np.uint8)
    source[12:52, 20:76] = (230, 230, 230)
    renderer = NeonContourSketchRenderer()
    canvas = pygame.Surface((128, 72))
    renderer.render(canvas, source)
    cached = renderer._cache_id
    renderer.update(0.1)
    renderer.render(canvas, source)
    assert renderer._cache_id == cached
    assert renderer.progress > 0.0
    pygame.quit()


def test_final_post_process_applies_bass_shockwave(monkeypatch):
    from types import SimpleNamespace
    import effects.v9_pipeline as pipeline
    called = []
    monkeypatch.setattr(pipeline, "bass_shockwave", lambda frame, phase, strength: called.append((phase, strength)) or np.full_like(frame, 17))
    engine = object.__new__(VisualEngine)
    engine.settings = SimpleNamespace(values={"effects": {"Bas Şok Dalgası": True}})
    engine._shock_phase = 0.7
    engine.stem_state = {"bass": 0.8}
    engine.post = SimpleNamespace(apply_vhs_glitch=lambda surface: None)
    engine.code_panel = None
    engine.active_scene = None
    engine.clock = SimpleNamespace(get_fps=lambda: 60)
    engine.media_hud = None
    engine.lyrics_hud = None
    canvas = pygame.Surface((32, 24))
    canvas.fill((0, 0, 0))
    engine.post_process(canvas, 1 / 60)
    assert called and called[0][0] == 0.7
    assert int(pygame.surfarray.array3d(canvas).max()) == 17


def test_preview_adapters_use_half_character_grids_and_full_sources_on_capture():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    clownfish = (root / "scenes/renderers/clownfish_preview.py").read_text(encoding="utf-8")
    kitten = (root / "scenes/renderers/plush_kitten_preview.py").read_text(encoding="utf-8")
    ocean = (root / "scenes/renderers/ocean_drive_preview.py").read_text(encoding="utf-8")
    adapters = (root / "scenes/source_adapters.py").read_text(encoding="utf-8")
    assert "CW, CH, COLS = 24, 36, 22" in clownfish
    assert "ROWS_CODE, ROWS_FULL = 18, 26" in clownfish
    assert "CW, CH, C, R = 10, 18, 36, 20" in kitten
    assert "CW, CH, C, R = 10, 18, 36, 20" in ocean
    assert "gpu_upscale=preview_fast" not in adapters
    assert "_blit_rgb(target, frame)" in adapters
    assert "phlox_zel_plush_kitten_full" in adapters
    assert "phlox_zel_ocean_drive_full" in adapters
    assert "phlox_ascii_lab_clownfish_full" in adapters
