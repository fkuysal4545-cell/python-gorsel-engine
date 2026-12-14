import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import hashlib
from pathlib import Path

import pygame
from core.engine import Scene, VisualEngine
from core.studio import StudioMenu


ROOT = Path(__file__).resolve().parents[1]
SOURCE_HASHES = {
    "1.py": "a513166e8ce1ce16bdea69a57aa7a4bca55874a4",
    "2.py": "b9bdfa1c9fca53447291c55a8be0fac305f2e2b4",
    "3.py": "a30a7f3ac1d7f67313b5cd51af11992aa93b2578",
    "4.py": "04fa11d9316652b6b14cc054eefbe81c6f032424",
    "5.py": "f1c879d96ebc874eeb99657bead811c62870cbf2",
    "6.py": "f699646f4e57cfb85ef2ce9ca286007a1d7c4760",
    "7.py": "d24a86f6f8db3ce616125769bed630ba44a0a169",
    "8.py": "27c2a40e5a529817cab6d12534ce60ec87f396e9",
    "9.py": "55fd08878ca0ff2e6ef0f3833f536396cb37876c",
    "clownfish.py": "2ddc707b76b842702d564dbd53863da07a3ceec0",
}


def git_blob_sha(path):
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def test_original_user_sources_are_preserved_byte_for_byte():
    for name, expected in SOURCE_HASHES.items():
        path = ROOT / ("third_party/ascii_lab/01-clownfish/clownfish.py" if name == "clownfish.py" else f"third_party/zel_deneme/originals/{name}")
        assert git_blob_sha(path) == expected


def test_scene_registry_only_contains_original_renderers_and_shader_engines():
    assert StudioMenu.SCENES == (
        "3D Clownfish & Anemone", "Crimson Eye", "Event Horizon Black Hole",
        "Star Nest Volumetric Nebula", "Christmas Cat & Music Box",
        "ASCII Heart — 30 Dil", "3D Plush Kitten", "Ocean Drive 1986", "Two of Us",
        "ASCII Kaleidoscope", "Last Night of the Year", "Neon Contour Sketch",
    )
    from scenes.source_adapters import (
        ClownfishScene, CrimsonEyeSourceScene, ChristmasCatMusicBoxScene,
        ASCIIHeart30LanguagesScene, PlushKitten3DScene, OceanDrive1986SourceScene,
        TwoOfUsScene,
    )
    assert all(Path(scene.source_path).is_file() for scene in (
        ClownfishScene, CrimsonEyeSourceScene, ChristmasCatMusicBoxScene,
        ASCIIHeart30LanguagesScene, PlushKitten3DScene, OceanDrive1986SourceScene,
        TwoOfUsScene,
    ))


def test_native_source_resolution_is_preserved_by_engine():
    pygame.init()
    pygame.display.set_mode((1, 1))
    class NativeProbe(Scene):
        native_size = (720, 1280)
        def draw(self, surface):
            surface.fill((0, 0, 0))
    engine = VisualEngine(240, 160, fps=24)
    scene = NativeProbe(engine)
    engine.set_scene(scene)
    assert engine.scene_surface.get_size() == (720, 1280)
    assert (engine.w, engine.h) == (720, 1280)
    engine._present_scene_to_window()
    scene.on_exit()
    pygame.quit()


def test_glass_panel_has_five_tabs_and_original_theme_first():
    assert StudioMenu.TABS == ("Sahneler", "Temalar", "Efektler", "Atmosfer", "Kayıt")
    assert StudioMenu.THEMES[0] == "Orijinal (Temasız)"
    assert len(StudioMenu.THEMES) == 17
    assert StudioMenu.ATMOSPHERES == ("Kapalı", "Rainier Mood Yağmur", "Depth Snowfall", "Matrix Rain")


def test_source_and_photo_output_use_the_gpu_atmosphere_pipeline():
    source=(ROOT/"core/engine.py").read_text(encoding="utf-8")
    assert 'if not getattr(self.active_scene,"source_path",None):' in source
    assert 'self._draw_atmosphere(self.scene_surface,dt)' in source
    assert 'def _apply_gpu_atmosphere(self, surface, dt):' in source
    assert 'ModernGL atmosphere unavailable; original frame preserved.' in source
