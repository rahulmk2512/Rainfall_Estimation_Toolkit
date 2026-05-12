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
        self.prepare_thread = None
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
        self.btn_out = QPushButton("Browse")
        self.btn_out.clicked.connect(self.select_download_folder)

        h_layout = QHBoxLayout()
        h_layout.addWidget(self.download_out)
        h_layout.addWidget(self.btn_out)

        self.run_btn = QPushButton("Run Download")
        self.run_btn.clicked.connect(self.run_download)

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
        d_layout.addWidget(self.run_btn)

        download_widget.setLayout(d_layout)

        grid_widget = self.simple_grid_widget(self.run_raster)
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
        self.toolbox.addItem(grid_widget, "Grid Conversion")
        self.toolbox.addItem(correction_widget, "Correction")
        self.toolbox.addItem(rain_widget, "Convert to Rain")
        self.toolbox.addItem(ppi_widget, "PPI")
        self.toolbox.addItem(cappi_widget, "CAPPI")

        layout.addWidget(self.toolbox)
        self.setLayout(layout)

    def simple_grid_widget(self, run_func):
        widget = QWidget()
        layout = QVBoxLayout()

        self.inp = QLineEdit()
        inp_btn= QPushButton("Browse")
        inp_btn.clicked.connect(
            lambda: self.inp.setText(
                QFileDialog.getOpenFileName(
                    self,
                    "Select Radar File",
                    "",
                    "NetCDF Files (*.nc);;All Files (*)"
                )[0]   # getOpenFileName returns (filename, selected_filter)
            )
            )       
        Hi_layout=QHBoxLayout()
        Hi_layout.addWidget(self.inp)
        Hi_layout.addWidget(inp_btn)
        
        self.Resxy = QDoubleSpinBox()
        self.Resxy.setRange(1,100)
        self.Resxy.setValue(1)
        self.Resxy.setSuffix("kms")       
        
        self.Resz = QDoubleSpinBox()
        self.Resz.setRange(0,100)
        self.Resz.setValue(0.5)
        self.Resz.setSuffix("kms")

        Res_layout=QVBoxLayout()
        Res_layout.addWidget(QLabel("Horizondal Resolution"))
        Res_layout.addWidget(self.Resxy)
        Res_layout.addWidget(QLabel("Vertical Resolution"))
        Res_layout.addWidget(self.Resz)

        self.out = QLineEdit()
        Out_btn= QPushButton("Browse")
        Out_btn.clicked.connect(lambda: self.out.setText(QFileDialog.getExistingDirectory(self)))
        Ho_layout=QHBoxLayout()
        Ho_layout.addWidget(self.out)
        Ho_layout.addWidget(Out_btn)
       
        btn = QPushButton("Run")
        btn.clicked.connect(run_func)


        layout.addWidget(QLabel("Input"))
        layout.addWidget(self.inp)
        layout.addLayout(Hi_layout)

        layout.addWidget(QLabel("Resolution"))
        layout.addLayout(Res_layout)

        layout.addWidget(QLabel("Output"))
        layout.addWidget(self.out)
        layout.addLayout(Ho_layout)

        layout.addWidget(btn)
        
        
        widget.setLayout(layout)
        return widget

    def simple_io_widget(self, run_func):
        widget = QWidget()
        layout = QVBoxLayout()

        inp = QLineEdit()
        out = QLineEdit()
        
        inp_btn= QPushButton("Browse")
        inp_btn.clicked.connect(self.select_inp_folder)
        Out_btn= QPushButton("Browse")
        Out_btn.clicked.connect(self.select_out_folder)

        Hi_layout=QHBoxLayout()
        Hi_layout.addWidget(inp)
        Hi_layout.addWidget(inp_btn)
       
        Ho_layout=QHBoxLayout()
        Ho_layout.addWidget(out)
        Ho_layout.addWidget(Out_btn)
       
        btn = QPushButton("Run")
        btn.clicked.connect(
            lambda: run_func(
             grid_shape=(
                 self.Resz.value(),  # Z
                 self.Resy.value(),  # Y
                 self.Resx.value()   # X
                )
            )
        )

        layout.addWidget(QLabel("Input"))
        layout.addWidget(inp)
        layout.addLayout(Hi_layout)

        layout.addWidget(QLabel("Output"))
        layout.addWidget(out)
        layout.addLayout(Ho_layout)

        layout.addWidget(btn)
        
        
        widget.setLayout(layout)
        return widget

    def select_inp_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        inp.setText(folder)
    def select_out_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        out.setText(folder)
    def select_download_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        self.download_out.setText(folder)

    def run_download(self):
        if self.prepare_thread is not None and self.prepare_thread.isRunning():
            self.parent.log_panel.log("⚠ File availability check is already running")
            return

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
        self.start_prepare_thread(username, password, start, end, source, output)

    def start_prepare_thread(self, username, password, start, end, source, output):
        self.set_download_controls_enabled(False)
        self.dialog = ProgressDialog(self)
        self.dialog.set_preparing()
        self.dialog.show()

        self.prepare_thread = PrepareDownloadThread(
            username,
            password,
            start,
            end,
            source,
            output,
        )
        self.prepare_thread.setParent(self)
        self.prepare_thread.log_signal.connect(self.parent.log_panel.log)
        self.prepare_thread.prepared.connect(self.on_prepare_finished)
        self.prepare_thread.start()

    def on_prepare_finished(self, plan, output):
        self.close_progress_dialog()
        self.prepare_thread = None
        self.set_download_controls_enabled(True)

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
        self.set_download_controls_enabled(False)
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
        self.close_progress_dialog()
        self.thread = None
        self.set_download_controls_enabled(True)

    def close_progress_dialog(self):
        if self.dialog is not None:
            self.dialog.close()
            self.dialog = None

    def set_download_controls_enabled(self, enabled):
        self.username.setEnabled(enabled)
        self.password.setEnabled(enabled)
        self.start_date.setEnabled(enabled)
        self.end_date.setEnabled(enabled)
        self.source.setEnabled(enabled)
        self.download_out.setEnabled(enabled)
        self.btn_out.setEnabled(enabled)
        self.run_btn.setEnabled(enabled)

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


class PrepareDownloadThread(QThread):
    prepared = pyqtSignal(object, str)
    log_signal = pyqtSignal(str)

    def __init__(self, username, password, start, end, source, output):
        super().__init__()
        self.username = username
        self.password = password
        self.start_date = start
        self.end_date = end
        self.source = source
        self.output = output

    def run(self):
        try:
            plan = prepare_download(
                self.username,
                self.password,
                self.start_date,
                self.end_date,
                self.source,
                self.log_signal.emit,
            )
            self.prepared.emit(plan, self.output)
        except Exception as exc:
            self.log_signal.emit(f"❌ Preparation error: {exc}")
            self.prepared.emit(None, self.output)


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

    def set_preparing(self):
        self.setWindowTitle("Checking Files...")
        self.summary_label.setText("Checking available files on MOSDAC...")
        self.current_file_label.setText("Current step: login and search")
        self.current_file_details.setText("The app will stay responsive while this runs.")
        self.total_label.setText("Server status")
        self.total_details.setText("Waiting for response...")
        self.file_progress.setMaximum(0)
        self.file_progress.setValue(0)
        self.progress.setMaximum(0)
        self.progress.setValue(0)
        self.abort_btn.setText("Please wait")
        self.abort_btn.setEnabled(False)

    def set_total_summary(self, total_files, total_size_mb):
        self.setWindowTitle("Downloading...")
        self.summary_label.setText(
            f"Downloading {total_files} file(s) | {total_size_mb:.2f} MB total"
        )
        self.abort_btn.setText("Abort")
        self.abort_btn.setEnabled(True)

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
