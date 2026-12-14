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
