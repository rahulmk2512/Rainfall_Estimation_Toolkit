from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel, QProgressBar, QTextEdit, QVBoxLayout, QWidget

class LogPanel(QWidget):

    def __init__(self):
        super().__init__()
        self.active = False
        self.task_name = ""
        self.setObjectName("logPanel")
        self.setMinimumHeight(132)
        self.setStyleSheet("""
            QWidget#logPanel {
                background-color: #111827;
                border: 1px solid #334155;
                border-radius: 12px;
            }
            QWidget#logPanel QLabel {
                background: transparent;
            }
        """)
        self.status_label = QLabel("Ready")
        self.status_label.setTextFormat(Qt.PlainText)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("Ready")
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background: #1e293b; color: #f8fafc;
                border: 1px solid #475569; border-radius: 4px;
                min-height: 18px; text-align: center;
            }
            QProgressBar::chunk { background: #0284c7; border-radius: 3px; }
        """)
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        heading = QLabel("Activity")
        heading.setStyleSheet("color: #94a3b8; font-weight: 600; background: transparent;")
        layout.addWidget(heading)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.text_edit, 1)

    def log(self, msg):
        self.text_edit.append(str(msg))

    def start_task(self, name):
        self.active = True
        self.task_name = name
        self.status_label.setText(name)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat("Working...")

    def update_progress(self, completed, total):
        if not self.active:
            return
        if total <= 0:
            self.progress_bar.setRange(0, 0)
            return
        # Reserve 100% for confirmed completion, even if byte totals are estimates.
        percent = min(99, max(0, int(completed * 100 / total)))
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(percent)
        self.progress_bar.setFormat("%p%")

    def finish_task(self, success=True, message=None):
        self.active = False
        self.status_label.setText(message or f"{self.task_name}: {'complete' if success else 'failed'}")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100 if success else 0)
        self.progress_bar.setFormat("Complete" if success else "Stopped")
