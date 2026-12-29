import contextlib
import json
import os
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
                from core.installation_check import check_installation
                check_installation()
                result["success"] = True
                print("Installation self-test passed", flush=True)
            except Exception as error:
                result["error"] = f"{type(error).__name__}: {error}"
                traceback.print_exc()
    report_path.write_text(json.dumps(result), encoding="utf-8")
    return 0 if result["success"] else 1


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

    # Windowed executables have no console streams; retain startup diagnostics.
    if sys.stdout is None or sys.stderr is None:
        (cache_root / "logs").mkdir(parents=True, exist_ok=True)
        startup_log = open(cache_root / "logs" / "startup.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or startup_log
        sys.stderr = sys.stderr or startup_log

    from PyQt5.QtGui import QIcon
    from PyQt5.QtWidgets import QApplication
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    icon = Path(__file__).resolve().parent / "icon.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    window = MainWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
