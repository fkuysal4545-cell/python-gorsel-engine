from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class PyInstallerBundleTests(unittest.TestCase):
    def test_build_collects_runtime_packages_and_submodules(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('PYTHON_PACKAGES=("scenes","core","effects","audio")',source)
        self.assertIn('COLLECT_PACKAGES=("pygame","numpy","cv2","PIL","moderngl","soundcard","winrt","imageio_ffmpeg","syncedlyrics")',source)
        self.assertIn('"--collect-submodules"',source)
        self.assertIn('"--collect-all"',source)
        self.assertNotIn("dearpygui",source.lower())
    def test_all_v10_scenes_are_hidden_imports(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        for module in ("scenes.sahne_ocean_drive","scenes.sahne_glowing_lilies","scenes.sahne_upside_down","scenes.sahne_gotham_noir","scenes.sahne_titan_omnitrix"):
            self.assertIn(module,source)
    def test_assets_are_added_as_data(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('for folder in ("presets","assets")',source)
        self.assertIn('"--add-data"',source)
    def test_bootstrap_uses_v10_runtime_and_no_dpg(self):
        source=(ROOT/"run_engine.py").read_text(encoding="utf-8")
        self.assertIn("from core.engine import VisualEngine",source)
        self.assertIn("from scenes.welcome import WelcomeScene",source)
        self.assertNotIn("dearpygui",source.lower())
    def test_batch_preflights_v10_runtime(self):
        source=(ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8")
        self.assertIn("GlassControlPanel",source)
        self.assertIn("sahne_ocean_drive",source)
        self.assertNotIn("dearpygui",source.lower())

if __name__=="__main__":unittest.main()
