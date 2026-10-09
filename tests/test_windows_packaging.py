"""Build recipe checks runnable without Windows or PyInstaller installed."""

import ast
from pathlib import Path
import runpy
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1] / "Windows version"


class PackagingTests(unittest.TestCase):
    def test_recipe_includes_resources_and_dynamic_dependencies(self):
        calls = {}
        hooks = ModuleType("PyInstaller.utils.hooks")
        packages = []
        distributions = []

        def collect_all(package):
            packages.append(package)
            return [], [], [package]

        def copy_metadata(distribution):
            distributions.append(distribution)
            return []

        def analysis(scripts, **kwargs):
            calls["analysis"] = dict(scripts=scripts, **kwargs)
            return SimpleNamespace(pure=[], scripts=scripts, binaries=[], datas=kwargs["datas"])

        def exe(*args, **kwargs):
            calls["exe"] = kwargs
            return "executable"

        hooks.collect_all = collect_all
        hooks.copy_metadata = copy_metadata
        modules = {
            "PyInstaller": ModuleType("PyInstaller"),
            "PyInstaller.utils": ModuleType("PyInstaller.utils"),
            "PyInstaller.utils.hooks": hooks,
        }
        original_path = sys.path[:]
        try:
            with patch.dict(sys.modules, modules):
                runpy.run_path(str(ROOT / "packaging" / "windows.spec"), init_globals={
                    "SPECPATH": str(ROOT / "packaging"),
                    "Analysis": analysis,
                    "PYZ": lambda *args: None,
                    "EXE": exe,
                    "COLLECT": lambda *args, **kwargs: None,
                })
        finally:
            sys.path[:] = original_path
        config = calls["analysis"]
        self.assertEqual(config["scripts"], [str(ROOT / "main.py")])
        self.assertIn((str(ROOT / "map" / "leaflet.html"), "map"), config["datas"])
        for source, _destination in config["datas"]:
            self.assertTrue(Path(source).exists(), source)
        self.assertIn("pyiwr", packages)
        self.assertIn("xarray", distributions)
        self.assertIn("PyQt5.QtWebEngineWidgets", config["hiddenimports"])
        self.assertFalse(calls["exe"]["console"])
        self.assertTrue(calls["exe"]["exclude_binaries"])

    def test_python_entrypoints_parse(self):
        for name in ("main.py", "core/installation_check.py", "packaging/windows.spec"):
            ast.parse((ROOT / name).read_text(), filename=name)

    def test_batch_launcher_preserves_paths_and_exit_status(self):
        launcher = (ROOT / "install.bat").read_text()
        self.assertIn('"%~dp0install.ps1"', launcher)
        self.assertIn('set "INSTALL_RESULT=%ERRORLEVEL%"', launcher)
        self.assertIn("exit /b %INSTALL_RESULT%", launcher)


if __name__ == "__main__":
    unittest.main()
