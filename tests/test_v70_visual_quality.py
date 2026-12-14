import numpy as np
import pytest

from effects.color_grading import THEMES, build_lut, grade_rgb
from assets.download_fonts import FONTS

def test_all_ten_color_grades_are_real_pixel_transforms():
    source = np.zeros((24, 32, 3), dtype=np.uint8)
    source[:, :16] = (180, 80, 45)
    source[:, 16:] = (35, 120, 210)
    for theme in THEMES:
        result = grade_rgb(source, theme)
        assert result.shape == source.shape
        assert result.dtype == np.uint8
        assert not np.array_equal(result, source)

def test_theme_lut_is_a_cached_three_dimensional_cube():
    cube = build_lut('MATRIX', 17, 1.0)
    assert cube.shape == (17, 17, 17, 3)
    assert cube.dtype == np.uint8
    assert build_lut('MATRIX', 17, 1.0) is cube

def test_grading_strength_zero_is_identity():
    source = np.random.default_rng(7).integers(0, 256, (8, 9, 3), dtype=np.uint8)
    assert np.array_equal(grade_rgb(source, "MATRIX", 0.0), source)

def test_grading_rejects_invalid_shape():
    with pytest.raises(ValueError):
        grade_rgb(np.zeros((8, 8), dtype=np.uint8))

def test_font_download_targets_google_fonts_variable_files():
    assert "Inter-Medium.ttf" in FONTS
    assert "JetBrainsMono-Regular.ttf" in FONTS
