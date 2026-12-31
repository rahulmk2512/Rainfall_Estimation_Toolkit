"""Build recipe checks runnable without Windows or PyInstaller installed."""

import ast
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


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
        self.assertIn("cmweather", packages)
        self.assertIn("xarray", distributions)
        self.assertIn("PyQt5.QtWebEngineWidgets", config["hiddenimports"])
        self.assertFalse(calls["exe"]["console"])
        self.assertTrue(calls["exe"]["exclude_binaries"])
        requirements = (ROOT / "requirements.txt").read_text()
        self.assertIn("PyQt5==5.15.13", requirements)
        self.assertIn("PyQtWebEngine==5.15.8", requirements)

    def test_python_entrypoints_parse(self):
        for name in ("main.py", "core/installation_check.py", "core/qt_runtime.py", "map/map_view.py", "packaging/windows.spec"):
            ast.parse((ROOT / name).read_text(), filename=name)

    def test_batch_launcher_preserves_paths_and_exit_status(self):
        launcher = (ROOT / "install.bat").read_text()
        self.assertIn('"%~dp0install.ps1"', launcher)
        self.assertIn('set "INSTALL_RESULT=%ERRORLEVEL%"', launcher)
        self.assertIn("exit /b %INSTALL_RESULT%", launcher)

    def run_check(self, check, streams_missing=False):
        entry = runpy.run_path(str(ROOT / "main.py"))
        module = ModuleType("core.installation_check")
        module.check_installation = check
        runtime = ModuleType("core.qt_runtime")
        runtime.configure_qt_environment = Mock()
        with tempfile.TemporaryDirectory(prefix="installer path ") as directory:
            report = Path(directory) / "check.json"
            with patch.dict(sys.modules, {"core.installation_check": module, "core.qt_runtime": runtime}):
                with patch.object(sys, "stdout", None if streams_missing else sys.stdout), patch.object(sys, "stderr", None if streams_missing else sys.stderr):
                    code = entry["run_self_test"](report)
            return code, json.loads(report.read_text()), report.with_suffix(".log").read_text()

    def test_self_test_records_success(self):
        code, result, log = self.run_check(Mock())
        self.assertEqual(code, 0)
        self.assertIs(result["success"], True)
        self.assertIn("self-test passed", log)

    def test_policy_failure_exits_without_unhandled_exception_or_console(self):
        error = ImportError("DLL load failed while importing _netCDF4: An Application Control policy has blocked this file.")
        code, result, log = self.run_check(Mock(side_effect=error), streams_missing=True)
        self.assertEqual(code, 1)
        self.assertIs(result["success"], False)
        self.assertIn("Application Control", result["error"])
        self.assertIn("Traceback", log)
        self.assertIn("_netCDF4", log)

    def test_self_test_dispatch_precedes_gui_imports(self):
        entry = runpy.run_path(str(ROOT / "main.py"))
        module = ModuleType("core.installation_check")
        module.check_installation = Mock()
        runtime = ModuleType("core.qt_runtime")
        runtime.configure_qt_environment = Mock()
        with tempfile.TemporaryDirectory() as directory:
            report = str(Path(directory) / "result.json")
            with patch.dict(sys.modules, {"core.installation_check": module, "core.qt_runtime": runtime, "ui.main_window": None}), patch.object(sys, "argv", ["app.exe", "--self-test", report]), patch.dict("os.environ", {"RET_SELF_TEST_CHILD": "1"}, clear=False), patch("multiprocessing.freeze_support") as freeze:
                self.assertEqual(entry["main"](), 0)
                freeze.assert_called_once()
        module.check_installation.assert_called_once()
        runtime.configure_qt_environment.assert_called_once()

    def test_gui_startup_prepares_webengine_before_qapplication(self):
        source = (ROOT / "main.py").read_text()
        self.assertLess(source.index("prepare_qt_application()"), source.index("QApplication(sys.argv)"))
        self.assertIn("AA_ShareOpenGLContexts", (ROOT / "core" / "qt_runtime.py").read_text())
        self.assertIn("check_map_view()", (ROOT / "core" / "installation_check.py").read_text())
        self.assertIn("QWebEnginePage", (ROOT / "map" / "map_view.py").read_text())
        self.assertIn("create_map_profile", (ROOT / "map" / "map_view.py").read_text())
        self.assertNotIn("defaultProfile()", (ROOT / "map" / "map_view.py").read_text())
        self.assertIn("RET_GUI_CHILD", source)
        self.assertIn("RET_SELF_TEST_CHILD", source)
        self.assertIn("QTWEBENGINE_DISABLE_SANDBOX", (ROOT / "core" / "qt_runtime.py").read_text())

    def test_installer_checks_source_before_packaging(self):
        script = (ROOT / "install.ps1").read_text()
        self.assertLess(script.index("Test-Bundle $BuildPython"), script.index("'-m', 'PyInstaller'"))
        self.assertIn("ConvertFrom-Json", script)
        self.assertIn("$process.ExitCode -ne 0", script)
        self.assertIn("$result.success -ne $true", script)

    def test_release_build_uses_fresh_build_only_environment(self):
        script = (ROOT / "build_setup.ps1").read_text()
        self.assertIn(".windows-build\\release-$id", script)
        self.assertIn("'-BuildOnly', '-BuildDirectory', $work", script)
        installer = (ROOT / "install.ps1").read_text()
        self.assertLess(installer.index("if ($BuildOnly) {\n"), installer.index("Show-Step 6"))
        self.assertIn("exit 0", installer[installer.index("if ($BuildOnly) {\n"):installer.index("Show-Step 6")])

    def test_release_requires_signing_and_verifies_all_native_extensions(self):
        script = (ROOT / "build_setup.ps1").read_text()
        self.assertIn("[Parameter(Mandatory = $true)]", script)
        self.assertIn("Cert:\\CurrentUser\\My\\$CertificateThumbprint", script)
        self.assertIn("@('.exe', '.dll', '.pyd')", script)
        self.assertIn("$signature.Status -eq 'NotSigned'", script)
        self.assertIn("$signature.Status -ne 'Valid'", script)
        self.assertIn("Assert-Signature $Path", script)
        self.assertLess(script.index("Assert-Signature $setup"), script.index("Copy-Item -LiteralPath $setup"))
        self.assertIn("$result.success -ne $true", script)
        self.assertIn("'/fd', 'SHA256'", script)
        self.assertIn("'/td', 'SHA256'", script)

    def test_setup_requires_signed_setup_and_uninstaller(self):
        setup = (ROOT / "packaging" / "windows_setup.iss").read_text()
        self.assertIn("SignTool=ret", setup)
        self.assertIn("SignedUninstaller=yes", setup)
        self.assertIn("PrivilegesRequired=lowest", setup)
        self.assertIn("recursesubdirs", setup)
        self.assertNotIn("[UninstallDelete]", setup)
        self.assertNotIn("[Registry]", setup)
        self.assertIn("releases\\{#BuildId}", setup)
        self.assertIn("[Icons]", setup)
        self.assertNotIn("pip install", setup)


if __name__ == "__main__":
    unittest.main()
