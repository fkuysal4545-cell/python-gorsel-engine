import os
from pathlib import Path
import numpy as np
import pygame
from core.drop_play import DropPlayEngine, resolve_image, install_missing_optional_modules
from core.clean_studio import CleanStudio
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


def test_project_imports_and_cwd_are_available_during_scene(tmp_path):
    (tmp_path / "helper.py").write_text("VALUE = 77\n", encoding="utf-8")
    scene = tmp_path / "main.py"
    scene.write_text("from helper import VALUE\nimport os\ndef render_frame(t):\n import numpy as np\n assert os.getcwd() == " + repr(str(tmp_path)) + "\n return np.full((4, 4, 3), VALUE, dtype=np.uint8)\n", encoding="utf-8")
    engine = DropPlayEngine(pygame.Surface((8, 8)))
    engine.load(scene)
    surface = pygame.Surface((8, 8))
    engine.draw(surface)
    assert surface.get_at((0, 0)).r == 77
    engine.close()


def test_image_binding_sets_environment_and_module_globals(tmp_path):
    image = tmp_path / "linked.png"
    image.write_bytes(b"test")
    scene = tmp_path / "scene.py"
    scene.write_text("IMAGE_PATH = 'missing.jpg'\nIMG_PATH = 'old.png'\ndef render_frame(t):\n import numpy as np\n return np.zeros((2, 2, 3), dtype=np.uint8)\n", encoding="utf-8")
    engine = DropPlayEngine(pygame.Surface((4, 4)))
    engine.load(scene)
    engine.bind_image(image)
    assert os.environ["PHLOX_IMAGE_PATH"] == str(image.resolve())
    assert engine.adapter.module.IMAGE_PATH == str(image.resolve())
    assert engine.adapter.module.IMG_PATH == str(image.resolve())
    assert resolve_image(tmp_path / "absent.jpg", str(image)) == str(image)
    engine.close()


def test_recorder_encodes_mp4(tmp_path):
    recorder = VideoRecorder(tmp_path)
    recorder.start((64, 36), "10", "Orijinal Boyut", audio=False)
    assert "-crf" in recorder.process.args
    assert recorder.process.args[recorder.process.args.index("-crf") + 1] == "16"
    recorder.write(pygame.Surface((64, 36)))
    output = recorder.stop()
    assert output.is_file() and output.stat().st_size > 0


def test_launcher_and_ui_expose_v131_features():
    launcher = Path("run_engine.py").read_text(encoding="utf-8")
    ui = Path("core/clean_studio.py").read_text(encoding="utf-8")
    recorder = Path("core/recorder.py").read_text(encoding="utf-8")
    assert "VisualEngine" not in launcher
    assert "Sahneler" not in ui and "Temalar" not in ui and "Atmosfer" not in ui
    assert "DROPFILE" in ui and "F10" in ui and "KAYDEDİLİYOR" in ui
    assert "choose_folder" in ui and "GÖRSEL BAĞLA" in ui and "SES:" in ui
    assert "PHLOX_IMAGE_PATH" in Path("core/drop_play.py").read_text(encoding="utf-8")
    assert "_capture_system_audio" in recorder and "include_loopback=True" in recorder



def test_missing_winrt_imports_receive_safe_dummy_modules(tmp_path, monkeypatch):
    import asyncio
    import importlib.util
    import sys

    for name in tuple(sys.modules):
        if name == "winrt" or name.startswith("winrt."):
            monkeypatch.delitem(sys.modules, name, raising=False)

    original_find_spec = importlib.util.find_spec

    def find_spec_without_winrt(name, *args, **kwargs):
        if name == "winrt":
            return None
        return original_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", find_spec_without_winrt)
    source = "from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager\\n"
    created = install_missing_optional_modules(source, tmp_path)
    assert "winrt" in created

    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager

    async def request():
        return await GlobalSystemMediaTransportControlsSessionManager.request_async()

    result = asyncio.run(request())
    assert not result


def test_image_can_be_selected_before_python_file(tmp_path):
    image = tmp_path / "preview.png"
    pygame.image.save(pygame.Surface((12, 8), flags=pygame.SRCALPHA), str(image))

    class EngineStub:
        path = None

    studio = CleanStudio.__new__(CleanStudio)
    studio.engine = EngineStub()
    studio.pending_image_path = None
    studio.pending_preview = None
    studio.notice = ""
    studio.notice_until = 0.0
    studio.bind_image(image)
    assert studio.pending_image_path == str(image.resolve())
    assert studio.pending_preview.get_size() == (12, 8)
    assert "şimdi .py" in studio.notice


def test_image_binding_after_python_restarts_scene(tmp_path):
    image = tmp_path / "linked.png"
    pygame.image.save(pygame.Surface((5, 5)), str(image))

    class EngineStub:
        path = tmp_path / "scene.py"
        def bind_image(self, path):
            self.bound = str(path)

    studio = CleanStudio.__new__(CleanStudio)
    studio.engine = EngineStub()
    studio.pending_image_path = None
    studio.pending_preview = None
    studio.notice = ""
    studio.notice_until = 0.0
    studio.bind_image(image)
    assert studio.engine.bound == str(image.resolve())
    assert studio.pending_image_path == str(image.resolve())
    assert studio.pending_preview is None
    assert "sahne yenilendi" in studio.notice
