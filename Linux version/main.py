import os
import sys

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ret-mplconfig")
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

from PyQt5.QtCore import QCoreApplication, Qt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon

from ui.main_window import MainWindow

if __name__ == "__main__":
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setDesktopFileName("rainfall-estimation-toolkit")
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.ico")))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
