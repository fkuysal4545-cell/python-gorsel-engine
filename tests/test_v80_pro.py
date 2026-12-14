import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

from core.engine import VisualEngine
from core.studio import SettingsStore, StudioMenu
from effects.fabrik import fabrik_step
from scenes.sahne_black_hole import BLACK_HOLE_FRAGMENT, SOURCE_PATH as BLACK_HOLE_SOURCE
from scenes.sahne_star_nest import STAR_NEST_FRAGMENT, SOURCE_PATH as STAR_NEST_SOURCE
from scenes.source_adapters import ClownfishScene


def setup_module():
    pygame.init()
    pygame.display.set_mode((1, 1))


def teardown_module():
    pygame.quit()


def test_studio_lists_only_verified_original_renderers():
    assert len(StudioMenu.SCENES) == 12
    assert "3D Clownfish & Anemone" in StudioMenu.SCENES
    assert "3D Plush Kitten" in StudioMenu.SCENES
    assert "Two of Us" in StudioMenu.SCENES
    assert "ASCII Kaleidoscope" in StudioMenu.SCENES
    assert "Last Night of the Year" in StudioMenu.SCENES
    assert "Neon Contour Sketch" in StudioMenu.SCENES
    assert len(StudioMenu.THEMES) == 17
    assert StudioMenu.THEMES[0] == "Orijinal (Temasız)"


def test_glass_panel_consumes_pointer_events_when_open():
    engine = VisualEngine(320, 180, fps=24)
    engine.studio_menu.toggle()
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (100, 150), "button": 1})
    outside = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (600, 150), "button": 1})
    assert engine._sidebar_consumes_event(event)
    assert engine._sidebar_consumes_event(outside)
    engine.studio_menu.open = False
    assert not engine._sidebar_consumes_event(outside)


def test_source_shaders_are_loaded_without_replacing_their_core_algorithms():
    assert BLACK_HOLE_SOURCE.is_file()
    assert STAR_NEST_SOURCE.is_file()
    assert "raymarchDisk" in BLACK_HOLE_FRAGMENT
    assert "mainImage" in BLACK_HOLE_FRAGMENT
    assert "volsteps 20" in STAR_NEST_FRAGMENT
    assert "Pablo Roman Andrioli" in STAR_NEST_FRAGMENT


def test_fabrik_step_keeps_link_lengths_and_reaches_target():
    joints = np.array([[0, 0], [10, 0], [20, 0], [30, 0]], dtype=np.float32)
    lengths = np.array([10, 10, 10], dtype=np.float32)
    target = np.array([20, 10], dtype=np.float32)
    solved = fabrik_step(joints.copy(), target, lengths, iters=16)
    assert np.allclose(np.linalg.norm(np.diff(solved, axis=0), axis=1), lengths, atol=0.02)
    assert np.linalg.norm(solved[-1] - target) < 1.0


def test_home_action_returns_to_the_blank_studio_canvas():
    engine = VisualEngine(320, 180, fps=24)
    engine.set_scene(ClownfishScene(engine))
    engine._studio_action(("home",))
    assert engine.active_scene is None
    assert engine.settings.values["scene"] is None
    expected_size = (540, 960) if engine.export_format == "portrait" else (960, 540)
    assert engine.scene_surface.get_size() == expected_size
