from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


class PyInstallerBundleTests(unittest.TestCase):
    def test_build_collects_runtime_packages_and_submodules(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('PYTHON_PACKAGES=("scenes","core","effects","audio")',source)
        self.assertIn('"--collect-submodules"',source)
        self.assertIn('"--collect-all"',source)
        self.assertNotIn("dearpygui",source.lower())

    def test_only_verified_scene_modules_are_hidden_imports(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        for module in ("scenes.source_adapters","scenes.sahne_black_hole","scenes.sahne_star_nest","scenes.neon_contour_sketch"):
            self.assertIn(module,source)
        for module in ("scenes.sahne_ascii_eye","scenes.sahne_crawler","scenes.sahne_liquid_chrome","scenes.welcome"):
            self.assertNotIn(module,source)

    def test_original_sources_and_glsl_files_are_bundled_as_data(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('for folder in ("presets","assets","scenes","scenes/renderers","third_party","effects/shaders")',source)
        self.assertIn('explicit_data',source)
        self.assertIn('command.extend(extra_args)',source)
        self.assertIn('--add-data "scenes;scenes"', (ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8"))
        self.assertIn('--add-data "third_party;third_party"', (ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8"))
        self.assertIn('--add-data "scenes/renderers;scenes/renderers"', (ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8"))
        self.assertIn('"--add-data"',source)

    def test_bootstrap_uses_the_original_clownfish_renderer(self):
        source=(ROOT/"run_engine.py").read_text(encoding="utf-8")
        self.assertIn("from core.engine import VisualEngine",source)
        self.assertNotIn("ClownfishScene",source)
        self.assertNotIn("set_scene(",source)
        self.assertIn("VisualEngine",source)
        self.assertNotIn("dearpygui",source.lower())

    def test_batch_preflights_original_renderers_and_no_dpg(self):
        source=(ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8")
        self.assertIn("source_adapters",source)
        self.assertIn("sahne_star_nest",source)
        self.assertNotIn("dearpygui",source.lower())


if __name__=="__main__":
    unittest.main()
