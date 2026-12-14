import os
from pathlib import Path
import numpy as np
import pygame
from core.drop_play import DropPlayEngine
from core.recorder import VideoRecorder


def setup_module():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()


def teardown_module():
    pygame.quit()


def test_render_frame_adapter(tmp_path):
    path = tmp_path / "demo.py"
    path.write_text("import numpy as np\ndef render_frame(t):\n return np.full((12, 16, 3), int(t * 10), dtype=np.uint8)\n", encoding="utf-8")
    surface = pygame.Surface((32, 24))
    engine = DropPlayEngine(surface)
    engine.load(path)
    engine.update(0.5)
    engine.draw(surface)
    assert surface.get_at((1, 1)).r == 5
    engine.close()


def test_grid_paint_adapter(tmp_path):
    path = tmp_path / "grid.py"
    path.write_text("import numpy as np\ndef grid(t, rows):\n return np.zeros((rows, 4)), np.full((rows, 4, 3), 120)\ndef paint(chars, ink):\n return np.full((10, 20, 3), int(ink[0,0,0]), dtype=np.uint8)\n", encoding="utf-8")
    surface = pygame.Surface((20, 10))
    engine = DropPlayEngine(surface)
    engine.load(path)
    engine.draw(surface)
    assert surface.get_at((0, 0)).r == 120
    engine.close()


def test_recorder_encodes_mp4(tmp_path):
    recorder = VideoRecorder(tmp_path)
    recorder.start((64, 36), "10", "Orijinal Boyut")
    assert "-crf" in recorder.process.args
    assert recorder.process.args[recorder.process.args.index("-crf") + 1] == "16"
    recorder.write(pygame.Surface((64, 36)))
    output = recorder.stop()
    assert output.is_file() and output.stat().st_size > 0


def test_launcher_and_ui_are_clean():
    launcher = Path("run_engine.py").read_text(encoding="utf-8")
    ui = Path("core/clean_studio.py").read_text(encoding="utf-8")
    assert "VisualEngine" not in launcher
    assert "Sahneler" not in ui and "Temalar" not in ui and "Atmosfer" not in ui
    assert "DROPFILE" in ui and "F10" in ui and "KAYDEDİLİYOR" in ui
