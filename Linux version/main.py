import os
import sys

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ret-mplconfig")

from ui.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setDesktopFileName("rainfall-estimation-toolkit")
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "icon.ico")))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
