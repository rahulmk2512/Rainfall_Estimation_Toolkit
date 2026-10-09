import os
import sys
import tempfile
from pathlib import Path

cache_root = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "RainfallEstimationToolkit"
os.environ.setdefault("MPLCONFIGDIR", str(cache_root / "matplotlib"))

# Windowed executables have no console streams; keep dependency/startup errors visible in a log.
if sys.stdout is None or sys.stderr is None:
    (cache_root / "logs").mkdir(parents=True, exist_ok=True)
    startup_log = open(cache_root / "logs" / "startup.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or startup_log
    sys.stderr = sys.stderr or startup_log

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

from ui.main_window import MainWindow

if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        from core.installation_check import check_installation
        check_installation()
        Path(sys.argv[2]).write_text("OK\n", encoding="ascii")
        sys.exit(0)
    app = QApplication(sys.argv)
    icon = Path(__file__).resolve().parent / "icon.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
