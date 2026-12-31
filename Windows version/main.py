import contextlib
import faulthandler
import json
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path


def run_self_test(report_path):
    """Report failures without triggering PyInstaller's blocking error dialog."""
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = report_path.with_suffix(".log")
    result = {"success": False, "log_path": str(log_path)}
    with log_path.open("w", encoding="utf-8", buffering=1) as log:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            try:
                print("Starting installation self-test", flush=True)
                from core.qt_runtime import configure_qt_environment
                configure_qt_environment()
                from core.installation_check import check_installation
                check_installation()
                result["success"] = True
                print("Installation self-test passed", flush=True)
            except Exception as error:
                result["error"] = f"{type(error).__name__}: {error}"
                traceback.print_exc()
    report_path.write_text(json.dumps(result), encoding="utf-8")
    return 0 if result["success"] else 1


def _launch_command():
    if getattr(sys, "frozen", False):
        return [sys.executable, *sys.argv[1:]]
    return [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]]


def run_windows_gui_watchdog():
    """Relaunch once with software rendering if map startup crashes natively."""
    from core.qt_runtime import crashed_during_gui_start

    env = os.environ.copy()
    env["RET_GUI_CHILD"] = "1"
    completed = subprocess.run(_launch_command(), env=env)
    if completed.returncode == 0 or env.get("RET_QT_SOFTWARE_GL") == "1":
        return completed.returncode
    if not crashed_during_gui_start(completed.returncode):
        return completed.returncode
    env["RET_QT_SOFTWARE_GL"] = "1"
    retry = subprocess.run(_launch_command(), env=env)
    return retry.returncode


def main():
    from multiprocessing import freeze_support
    # Dispatch multiprocessing children before importing Qt or scientific libraries.
    freeze_support()
    cache_root = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "RainfallEstimationToolkit"
    os.environ.setdefault("MPLCONFIGDIR", str(cache_root / "matplotlib"))
    if "--self-test" in sys.argv:
        if len(sys.argv) != 3 or sys.argv[1] != "--self-test":
            return 2
        return run_self_test(sys.argv[2])

    if sys.platform == "win32" and os.environ.get("RET_GUI_CHILD") != "1":
        return run_windows_gui_watchdog()

    from core.qt_runtime import (
        configure_qt_environment,
        mark_gui_started,
        mark_gui_starting,
        prepare_qt_application,
    )
    configure_qt_environment()

    # Windowed executables have no console streams; retain startup diagnostics.
    if sys.stdout is None or sys.stderr is None:
        (cache_root / "logs").mkdir(parents=True, exist_ok=True)
        startup_log = open(cache_root / "logs" / "startup.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or startup_log
        sys.stderr = sys.stderr or startup_log
        faulthandler.enable(startup_log, all_threads=True)
    else:
        faulthandler.enable(all_threads=True)

    prepare_qt_application()
    from PyQt5.QtGui import QIcon
    from PyQt5.QtWidgets import QApplication
    from ui.main_window import MainWindow

    mark_gui_starting()
    app = QApplication(sys.argv)
    icon = Path(__file__).resolve().parent / "icon.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    window = MainWindow()
    window.show()
    mark_gui_started()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
