import os
import sys
from pathlib import Path
import numpy as np
import pygame
from core.drop_play import DropPlayEngine, ProcessAdapter, resolve_image, install_missing_optional_modules
from core.clean_studio import CleanStudio
from core.recorder import VideoRecorder


def setup_module():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()


def teardown_module():
    pygame.quit()


def test_python_file_runs_as_real_process_in_project_directory(tmp_path):
    marker = tmp_path / "started.txt"
    scene = tmp_path / "scene.py"
    scene.write_text("from pathlib import Path\nPath('started.txt').write_text('ok')\n", encoding="utf-8")
    engine = DropPlayEngine(pygame.Surface((8, 8)))
    engine.load(scene)
    engine.adapter.process.wait(timeout=10)
    assert marker.read_text(encoding="utf-8") == "ok"
    engine.close()


def test_process_receives_bound_image_and_copies_missing_references(tmp_path):
    image = tmp_path / "linked.png"
    pygame.image.save(pygame.Surface((5, 5)), str(image))
    marker = tmp_path / "result.txt"
    scene = tmp_path / "scene.py"
    scene.write_text("import os\nfrom pathlib import Path\nPath('result.txt').write_text(os.environ['PHLOX_IMAGE_PATH'] + '|' + str(Path('kar.jpg').exists()))\nPath('kar.jpg').read_bytes()\n", encoding="utf-8")
    engine = DropPlayEngine()
    engine.load(scene, image)
    engine.adapter.process.wait(timeout=10)
    assert marker.read_text(encoding="utf-8") == str(image.resolve()) + "|True"
    assert (tmp_path / "kar.jpg").is_file()
    engine.close()
    assert not (tmp_path / "kar.jpg").exists()


def test_bat_launcher_is_windows_only(tmp_path, monkeypatch):
    batch = tmp_path / "run.bat"
    batch.write_text("@echo off\n", encoding="utf-8")
    if os.name == "nt":
        adapter = ProcessAdapter(batch)
        adapter.close()
    else:
        import pytest
        with pytest.raises(OSError):
            ProcessAdapter(batch)


def test_image_binding_sets_environment_and_resolves_missing_path(tmp_path):
    image = tmp_path / "linked.png"
    pygame.image.save(pygame.Surface((5, 5)), str(image))
    assert resolve_image(tmp_path / "absent.jpg", str(image)) == str(image)


def test_recorder_builds_client_area_cover_capture_command():
    recorder = VideoRecorder(Path("exports"))
    args = recorder.screen_capture_command((120, 80, 360, 640), Path("capture.mp4"), (1920, 1080), aspect_mode="cover")
    assert "-f" in args and "gdigrab" in args
    assert "-framerate" in args and "60" in args
    assert "desktop" in args
    assert args[args.index("-offset_x") + 1] == "120"
    assert args[args.index("-offset_y") + 1] == "80"
    vf = args[args.index("-vf") + 1]
    assert "force_original_aspect_ratio=increase" in vf
    assert "crop=1920:1080" in vf


def test_recorder_fit_mode_preserves_aspect_ratio():
    args = VideoRecorder.screen_capture_command((0, 0, 720, 1280), Path("fit.mp4"), (1920, 1080), aspect_mode="fit")
    vf = args[args.index("-vf") + 1]
    assert "force_original_aspect_ratio=decrease" in vf
    assert "pad=1920:1080" in vf


def test_force_landscape_rewrites_only_runtime_python_constants(tmp_path):
    marker = tmp_path / "dimensions.txt"
    scene = tmp_path / "portrait.py"
    scene.write_text("W, H = 480, 854\nWIDTH = 720\nHEIGHT = 1280\nfrom pathlib import Path\nPath('dimensions.txt').write_text(f'{W},{H}|{WIDTH},{HEIGHT}')\n", encoding="utf-8")
    from core.drop_play import ProcessAdapter
    adapter = ProcessAdapter(scene, force_wide=True)
    adapter.process.wait(timeout=10)
    assert marker.read_text(encoding="utf-8") == "1920,1080|1920,1080"
    assert "W, H = 480, 854" in scene.read_text(encoding="utf-8")
    adapter.close()


def test_launcher_and_ui_expose_v140_features():
    launcher = Path("run_engine.py").read_text(encoding="utf-8")
    ui = Path("core/clean_studio.py").read_text(encoding="utf-8")
    recorder = Path("core/recorder.py").read_text(encoding="utf-8")
    assert "VisualEngine" not in launcher
    assert "DROPFILE" in ui and "F10" in ui and "KAYDEDİLİYOR" in ui
    assert ".py" in ui and ".bat" in ui
    assert "PHLOX_IMAGE_PATH" in Path("core/drop_play.py").read_text(encoding="utf-8")
    assert "gdigrab" in recorder and "screen_capture_command" in recorder
    assert "16:9 COVER" in ui and "ORANI KORU" in ui and "ZORLA 16:9" in ui
    assert "GetClientRect" in recorder and "ClientToScreen" in recorder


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
    source = "from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager\n"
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
    studio.force_wide = False
    studio.pending_image_path = None
    studio.pending_preview = None
    studio.notice = ""
    studio.notice_until = 0.0
    studio.bind_image(image)
    assert studio.pending_image_path == str(image.resolve())
    assert studio.pending_preview.get_size() == (12, 8)
    assert "şimdi .py veya .bat" in studio.notice


def test_image_binding_after_python_restarts_scene(tmp_path):
    image = tmp_path / "linked.png"
    pygame.image.save(pygame.Surface((5, 5)), str(image))

    class EngineStub:
        path = tmp_path / "scene.py"
        def bind_image(self, path, force_wide=False):
            self.bound = str(path)
            self.force_wide = force_wide

    studio = CleanStudio.__new__(CleanStudio)
    studio.engine = EngineStub()
    studio.force_wide = False
    studio.pending_image_path = None
    studio.pending_preview = None
    studio.notice = ""
    studio.notice_until = 0.0
    studio.bind_image(image)
    assert studio.engine.bound == str(image.resolve())
    assert studio.pending_image_path == str(image.resolve())
    assert studio.pending_preview is None
    assert "yeniden başlatıldı" in studio.notice
