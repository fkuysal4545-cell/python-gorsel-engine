from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class PyInstallerBundleTests(unittest.TestCase):
    def test_build_collects_runtime_packages_and_submodules(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('PACKAGES=("scenes","core","effects","audio","dearpygui")',source)
        self.assertIn('command.extend(["--collect-all",package])',source)
        self.assertIn('command.extend(["--collect-submodules",package])',source)
        self.assertIn('command.extend(["--hidden-import",package])',source)

    def test_build_keeps_asset_data_separate_from_python_modules(self):
        source=(ROOT/"build_exe.py").read_text(encoding="utf-8")
        self.assertIn('("presets","assets")',source)
        self.assertIn('"--add-data"',source)

    def test_bootstrap_uses_v9_entry_scene(self):
        source=(ROOT/"run_engine.py").read_text(encoding="utf-8")
        self.assertIn("from core.engine import VisualEngine",source)
        self.assertIn("from scenes.welcome import WelcomeScene",source)
        self.assertNotIn("scenes.master_showcase",source)

    def test_batch_preflights_all_runtime_packages(self):
        source=(ROOT/"KUR_VE_EXE_YAP.bat").read_text(encoding="utf-8")
        for package in ("scenes","core","effects","audio","dearpygui"):
            self.assertIn(package,source)

if __name__=="__main__":
    unittest.main()
