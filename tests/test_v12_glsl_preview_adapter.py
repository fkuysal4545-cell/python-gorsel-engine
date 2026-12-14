from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_preview_renderers_use_half_character_grids():
    clownfish = (ROOT / "scenes/renderers/clownfish_preview.py").read_text(encoding="utf-8")
    kitten = (ROOT / "scenes/renderers/plush_kitten_preview.py").read_text(encoding="utf-8")
    ocean = (ROOT / "scenes/renderers/ocean_drive_preview.py").read_text(encoding="utf-8")
    assert "W, H, FPS = 528, 936, 30" in clownfish
    assert "CW, CH, COLS = 24, 36, 22" in clownfish
    assert "CW, CH, C, R = 10, 18, 36, 20" in kitten
    assert "CW, CH, C, R = 10, 18, 36, 20" in ocean


def test_preview_adapters_use_smoothscale_path_not_gpu_double_downsample():
    source = (ROOT / "scenes/source_adapters.py").read_text(encoding="utf-8")
    assert "_blit_rgb(target, frame)" in source
    assert "_blit_rgb(target, frame, gpu_upscale=preview_fast)" not in source


def test_neon_contour_scene_is_an_engine_adapter():
    source = (ROOT / "scenes/neon_contour_sketch.py").read_text(encoding="utf-8")
    assert "class NeonContourSketchRenderer:" in source
    assert "class NeonContourSketchScene(Scene):" in source
    assert "self.renderer.update(dt)" in source
    assert "self.renderer.render(surface, self._source_rgb)" in source
    assert "cv2.Canny(gray, 55, 145)" in source
