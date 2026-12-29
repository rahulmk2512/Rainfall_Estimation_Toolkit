from PyQt5.QtCore import QThread, pyqtSignal


class ProcessingWorker(QThread):
    """Run file processing off the UI thread; deliver results through Qt signals."""

    message = pyqtSignal(str)
    result_ready = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            result = self.operation(self.message.emit)
        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.result_ready.emit(result)
