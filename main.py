import os
import sys

from PyQt5.QtWidgets import QApplication

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ret-mplconfig")

from ui.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
