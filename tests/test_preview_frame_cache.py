from types import SimpleNamespace

from scenes.source_adapters import _PreviewFrameCache


class FakeSurface:
    def __init__(self, value=0):
        self.value = value

    def copy(self):
        return FakeSurface(self.value)

    def blit(self, source, position):
        self.value = source.value


class CachedScene(_PreviewFrameCache):
    def __init__(self, engine):
        self.engine = engine
        self._init_preview_cache()


def test_preview_stride_reuses_alternate_frame():
    engine = SimpleNamespace(
        global_exporter=None,
        wallpaper_publisher=SimpleNamespace(state="idle"),
        active_scene=None,
    )
    scene = CachedScene(engine)
    target = FakeSurface()
    calls = []

    def render(surface, preview_fast):
        calls.append(preview_fast)
        surface.value += 1

    scene._draw_cached(target, render)
    first = target.value
    scene._draw_cached(target, render)
    assert target.value == first
    scene._draw_cached(target, render)
    assert target.value == first + 1
    assert calls == [True, True]


def test_recording_forces_full_quality_stride_one():
    engine = SimpleNamespace(
        global_exporter=object(),
        wallpaper_publisher=SimpleNamespace(state="idle"),
        active_scene=None,
    )
    scene = CachedScene(engine)
    target = FakeSurface()
    calls = []

    def render(surface, preview_fast):
        calls.append(preview_fast)
        surface.value += 1

    scene._draw_cached(target, render)
    scene._draw_cached(target, render)
    assert calls == [False, False]
    assert target.value == 2
