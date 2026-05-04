from datetime import datetime

from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QToolBox,
    QVBoxLayout,
    QWidget,
)

from core.download import prepare_download, run_download_plan


class LeftPanel(QWidget):
    def __init__(self, parent):
        super().__init__()

        self.parent = parent
        self.thread = None
        self.dialog = None

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        self.toolbox = QToolBox()

        download_widget = QWidget()
        d_layout = QVBoxLayout()

        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)

        self.start_date = QLineEdit()
        self.start_date.setPlaceholderText("YYYY-MM-DD")
        self.end_date = QLineEdit()
        self.end_date.setPlaceholderText("YYYY-MM-DD")

        self.source = QComboBox()
        self.source.addItems(["TERLS", "SHAR", "CHERRAPUNJI"])

        self.download_out = QLineEdit()
        btn_out = QPushButton("Browse")
        btn_out.clicked.connect(self.select_download_folder)

        h_layout = QHBoxLayout()
        h_layout.addWidget(self.download_out)
        h_layout.addWidget(btn_out)

        run_btn = QPushButton("Run Download")
        run_btn.clicked.connect(self.run_download)

        d_layout.addWidget(QLabel("Username"))
        d_layout.addWidget(self.username)
        d_layout.addWidget(QLabel("Password"))
        d_layout.addWidget(self.password)
        d_layout.addWidget(QLabel("Start Date"))
        d_layout.addWidget(self.start_date)
        d_layout.addWidget(QLabel("End Date"))
        d_layout.addWidget(self.end_date)
        d_layout.addWidget(QLabel("Source"))
        d_layout.addWidget(self.source)
        d_layout.addWidget(QLabel("Output Folder"))
        d_layout.addLayout(h_layout)
        d_layout.addWidget(run_btn)

        download_widget.setLayout(d_layout)

        raster_widget = self.simple_io_widget(self.run_raster)
        correction_widget = self.simple_io_widget(self.run_correction)
        rain_widget = self.simple_io_widget(self.run_rain)

        ppi_widget = QWidget()
        ppi_layout = QVBoxLayout()

        self.ppi_in = QLineEdit()
        self.ppi_out = QLineEdit()
        self.sweep = QSpinBox()

        ppi_layout.addWidget(QLabel("Input"))
        ppi_layout.addWidget(self.ppi_in)
        ppi_layout.addWidget(QLabel("Output"))
        ppi_layout.addWidget(self.ppi_out)
        ppi_layout.addWidget(QLabel("Sweep Number"))
        ppi_layout.addWidget(self.sweep)

        btn_ppi = QPushButton("Run PPI")
        btn_ppi.clicked.connect(self.run_ppi)
        ppi_layout.addWidget(btn_ppi)

        ppi_widget.setLayout(ppi_layout)

        cappi_widget = QWidget()
        cappi_layout = QVBoxLayout()

        self.cappi_in = QLineEdit()
        self.cappi_out = QLineEdit()
        self.altitude = QDoubleSpinBox()
        self.altitude.setValue(2.0)

        cappi_layout.addWidget(QLabel("Input"))
        cappi_layout.addWidget(self.cappi_in)
        cappi_layout.addWidget(QLabel("Output"))
        cappi_layout.addWidget(self.cappi_out)
        cappi_layout.addWidget(QLabel("Altitude (km)"))
        cappi_layout.addWidget(self.altitude)

        btn_cappi = QPushButton("Run CAPPI")
        btn_cappi.clicked.connect(self.run_cappi)
        cappi_layout.addWidget(btn_cappi)

        cappi_widget.setLayout(cappi_layout)

        self.toolbox.addItem(download_widget, "Download")
        self.toolbox.addItem(raster_widget, "Raster Conversion")
        self.toolbox.addItem(correction_widget, "Correction")
        self.toolbox.addItem(rain_widget, "Convert to Rain")
        self.toolbox.addItem(ppi_widget, "PPI")
        self.toolbox.addItem(cappi_widget, "CAPPI")

        layout.addWidget(self.toolbox)
        self.setLayout(layout)

    def simple_io_widget(self, run_func):
        widget = QWidget()
        layout = QVBoxLayout()

        inp = QLineEdit()
        out = QLineEdit()

        btn = QPushButton("Run")
        btn.clicked.connect(run_func)

        layout.addWidget(QLabel("Input"))
        layout.addWidget(inp)
        layout.addWidget(QLabel("Output"))
        layout.addWidget(out)
        layout.addWidget(btn)

        widget.setLayout(layout)
        return widget

    def select_download_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        self.download_out.setText(folder)

    def run_download(self):
        if self.thread is not None and self.thread.isRunning():
            self.parent.log_panel.log("⚠ A download is already running")
            return

        username = self.username.text().strip()
        password = self.password.text().strip()
        start_raw = self.start_date.text().strip()
        end_raw = self.end_date.text().strip()
        source = self.source.currentText()
        output = self.download_out.text().strip()

        if not username:
            self.parent.log_panel.log("❌ Enter username")
            return

        if not password:
            self.parent.log_panel.log("❌ Enter password")
            return

        if not output:
            self.parent.log_panel.log("❌ Select output folder")
            return

        start = format_date(start_raw)
        end = format_date(end_raw)

        if not start or not end:
            self.parent.log_panel.log("❌ Invalid date format (use YYYY-MM-DD)")
            return

        if start > end:
            self.parent.log_panel.log("❌ Start date must be before end date")
            return

        self.parent.log_panel.log("🔍 Checking available files...")
        plan = prepare_download(username, password, start, end, source, self.parent.log_panel.log)
        if not plan:
            return

        total_files = plan["total_files"]
        total_size_mb = plan["total_size_mb"]
        message = (
            f"Found {total_files} file(s)\n"
            f"Total size: {total_size_mb:.2f} MB\n\n"
            "Continue download?"
        )

        answer = QMessageBox.question(
            self,
            "Confirm Download",
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if answer != QMessageBox.Yes:
            self.parent.log_panel.log("ℹ Download cancelled before start")
            return

        self.parent.log_panel.log(
            f"⬇ Starting download of {total_files} file(s) ({total_size_mb:.2f} MB)..."
        )
        self.start_download_thread(plan, output)

    def start_download_thread(self, plan, output):
        self.dialog = ProgressDialog(self)
        self.dialog.set_total_summary(plan["total_files"], plan["total_size_mb"])

        self.thread = DownloadThread(plan, output)
        self.thread.setParent(self)
        self.thread.log_signal.connect(self.parent.log_panel.log)
        self.thread.file_started.connect(self.dialog.set_current_file)
        self.thread.file_progress.connect(self.dialog.update_file_progress)
        self.thread.total_progress.connect(self.dialog.update_total_progress)
        self.thread.completed.connect(self.on_download_finished)

        self.dialog.abort_btn.clicked.connect(self.thread.stop)

        self.thread.start()
        self.dialog.show()

    def on_download_finished(self, _success):
        if self.dialog is not None:
            self.dialog.close()
            self.dialog = None

        self.thread = None

    def run_raster(self):
        self.parent.left_panel_run_grid()

    def run_correction(self):
        self.parent.log_panel.log("ℹ Correction workflow is not implemented yet")

    def run_rain(self):
        self.parent.left_panel_run_rain()

    def run_ppi(self):
        self.parent.left_panel_run_ppi()

    def run_cappi(self):
        self.parent.left_panel_run_cappi()


class DownloadThread(QThread):
    file_started = pyqtSignal(str, int, int)
    file_progress = pyqtSignal(int, int)
    total_progress = pyqtSignal(int, int)
    completed = pyqtSignal(bool)
    log_signal = pyqtSignal(str)

    def __init__(self, plan, output):
        super().__init__()
        self.plan = plan
        self.output = output
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        try:
            success = run_download_plan(
                self.plan,
                self.output,
                self.log_signal.emit,
                file_started=self.file_started.emit,
                file_progress=self.file_progress.emit,
                total_progress=self.total_progress.emit,
                is_running=lambda: self._running,
            )
            if not self._running:
                self.log_signal.emit("⏹ Download aborted")
            self.completed.emit(bool(success) and self._running)
        except Exception as exc:
            self.log_signal.emit(f"❌ Download error: {exc}")
            self.completed.emit(False)


def format_date(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None


class ProgressDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Downloading...")
        self.setMinimumWidth(300)
        self.setModal(True)

        layout = QVBoxLayout()

        self.summary_label = QLabel("Preparing download...")
        self.current_file_label = QLabel("Current file: waiting")
        self.current_file_details = QLabel("0 B / 0 B")
        self.total_label = QLabel("Total download: waiting")
        self.total_details = QLabel("0 B / 0 B")

        self.file_progress = QProgressBar()
        self.progress = QProgressBar()
        self.file_progress.setMinimum(0)
        self.file_progress.setMaximum(0)
        self.progress.setMinimum(0)
        self.progress.setMaximum(0)

        self.abort_btn = QPushButton("Abort")

        layout.addWidget(self.summary_label)
        layout.addWidget(self.current_file_label)
        layout.addWidget(self.current_file_details)
        layout.addWidget(self.file_progress)
        layout.addWidget(self.total_label)
        layout.addWidget(self.total_details)
        layout.addWidget(self.progress)
        layout.addWidget(self.abort_btn)
        self.setLayout(layout)

    def set_total_summary(self, total_files, total_size_mb):
        self.summary_label.setText(
            f"Downloading {total_files} file(s) | {total_size_mb:.2f} MB total"
        )

    def set_current_file(self, filename, index, total_files):
        self.current_file_label.setText(f"Current file ({index}/{total_files}): {filename}")
        self.current_file_details.setText("0 B / unknown")
        self.file_progress.setMaximum(0)
        self.file_progress.setValue(0)

    def update_file_progress(self, downloaded_bytes, total_bytes):
        total_text = format_bytes(total_bytes) if total_bytes > 0 else "unknown"
        self.current_file_details.setText(f"{format_bytes(downloaded_bytes)} / {total_text}")

        if total_bytes > 0:
            self.file_progress.setMaximum(100)
            self.file_progress.setValue(int((downloaded_bytes / total_bytes) * 100))
        else:
            self.file_progress.setMaximum(0)

    def update_total_progress(self, downloaded_bytes, total_bytes):
        total_text = format_bytes(total_bytes) if total_bytes > 0 else "unknown"
        self.total_details.setText(f"{format_bytes(downloaded_bytes)} / {total_text}")

        if total_bytes > 0:
            self.progress.setMaximum(100)
            self.progress.setValue(min(100, int((downloaded_bytes / total_bytes) * 100)))
            self.total_label.setText("Total download progress")
        else:
            self.progress.setMaximum(0)
            self.total_label.setText("Total download progress (size unavailable)")


def format_bytes(num_bytes):
    if num_bytes <= 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num_bytes)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024
