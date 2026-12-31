import os
from datetime import datetime

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.download import prepare_download, run_download_plan


PPI_DEFAULT_RESOLUTION_KM = 0.5


class LeftPanel(QWidget):
    def __init__(self, parent):
        super().__init__()

        self.parent = parent
        self.prepare_thread = None
        self.thread = None
        self.dialog = None
        self.setObjectName("leftPanel")

        layout = QVBoxLayout()
        layout.setSpacing(8)
        layout.setContentsMargins(8, 8, 8, 8)
        self.setMinimumWidth(372)

        self.setStyleSheet("""
            QWidget#leftPanel QLabel {
                color: #f8fafc;
                background: transparent;
                font-weight: 600;
            }
            QListWidget#toolList {
                background-color: #111827;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 6px;
                outline: none;
            }
            QListWidget#toolList::item {
                padding: 9px 12px;
                margin: 2px 0;
                border-radius: 8px;
            }
            QListWidget#toolList::item:selected {
                background: #1e3a5f;
                color: #ffffff;
                border-left: 3px solid #38bdf8;
            }
            QListWidget#toolList::item:hover {
                background: #1e293b;
            }
            QStackedWidget#toolStack {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 12px;
            }
        """)

        download_widget = QWidget()
        d_layout = QVBoxLayout()
        d_layout.setContentsMargins(10, 10, 10, 10)
        d_layout.setSpacing(8)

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
        d_layout.addStretch(1)

        download_widget.setLayout(d_layout)

        grid_widget = self.simple_grid_widget(self.run_raster)
        correction_widget = self.build_file_io_widget(
            self.run_correction,
            "correction_in",
            "correction_out",
            input_dialog_title="Select Radar File",
            output_dialog_title="Select Output Folder",
            run_button_text="Run Clutter Removal",
        )
        rain_widget = self.build_rain_widget()

        ppi_widget = self.build_ppi_widget()

        cappi_widget = self.build_cappi_widget()

        self._install_tools(
            layout,
            (
                ("Download", download_widget),
                ("Grid Conversion", grid_widget),
                ("Clutter Removal", correction_widget),
                ("Convert to Rain", rain_widget),
                ("PPI", ppi_widget),
                ("CAPPI", cappi_widget),
            ),
        )
        self.setLayout(layout)

    def _install_tools(self, layout, tools):
        self.tool_list = QListWidget()
        self.tool_list.setObjectName("toolList")
        self.tool_list.setSpacing(2)
        self.tool_list.setFixedHeight(268)
        self.tool_list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tool_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tool_stack = QStackedWidget()
        self.tool_stack.setObjectName("toolStack")
        self.toolbox = self.tool_stack

        for title, widget in tools:
            self.tool_list.addItem(title)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            scroll.setWidget(widget)
            self.tool_stack.addWidget(scroll)

        self.tool_list.currentRowChanged.connect(self.tool_stack.setCurrentIndex)
        self.tool_list.setCurrentRow(0)
        self.tool_stack.setCurrentIndex(0)
        layout.addWidget(self.tool_list)
        layout.addWidget(self.tool_stack, 1)

    def simple_grid_widget(self, run_func):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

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
        self.Resxy.setRange(0.1, 100.0)
        self.Resxy.setDecimals(2)
        self.Resxy.setSingleStep(0.1)
        self.Resxy.setValue(1.0)
        self.Resxy.setSuffix("kms")       
        
        self.Resz = QDoubleSpinBox()
        self.Resz.setRange(0,100)
        self.Resz.setValue(0.5)
        self.Resz.setSuffix("kms")

        Res_layout=QVBoxLayout()
        Res_layout.addWidget(QLabel("Horizontal Resolution"))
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
        layout.addLayout(Hi_layout)

        layout.addWidget(QLabel("Resolution"))
        layout.addLayout(Res_layout)

        layout.addWidget(QLabel("Output"))
        layout.addLayout(Ho_layout)

        layout.addWidget(btn)
        layout.addStretch(1)
        
        
        widget.setLayout(layout)
        return widget

    def simple_io_widget(self, run_func):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        inp = QLineEdit()
        out = QLineEdit()
        
        inp_btn= QPushButton("Browse")
        inp_btn.clicked.connect(
            lambda: inp.setText(
                QFileDialog.getOpenFileName(
                    self,
                    "Select Input File",
                    "",
                    "NetCDF Files (*.nc *.nc4);;All Files (*)"
                )[0]
            )
        )
        Out_btn= QPushButton("Browse")
        Out_btn.clicked.connect(
            lambda: out.setText(
                QFileDialog.getExistingDirectory(
                    self,
                    "Select Output Folder",
                )
            )
        )

        Hi_layout=QHBoxLayout()
        Hi_layout.addWidget(inp)
        Hi_layout.addWidget(inp_btn)
       
        Ho_layout=QHBoxLayout()
        Ho_layout.addWidget(out)
        Ho_layout.addWidget(Out_btn)
       
        btn = QPushButton("Run")
        btn.clicked.connect(run_func)

        layout.addWidget(QLabel("Input"))
        layout.addLayout(Hi_layout)

        layout.addWidget(QLabel("Output"))
        layout.addLayout(Ho_layout)

        layout.addWidget(btn)
        layout.addStretch(1)
        
        
        widget.setLayout(layout)
        return widget

    def build_rain_widget(self):

        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.rain_in = QLineEdit()
        rain_in_btn = QPushButton("Browse")
        rain_in_btn.clicked.connect(
            lambda: self.rain_in.setText(
                QFileDialog.getOpenFileName(
                    self,
                    "Select Gridded NetCDF File",
                    "",
                    "NetCDF Grid Files (*.nc *.nc4);;All Files (*)"
                )[0]
            )
        )
        rain_input_row = QHBoxLayout()
        rain_input_row.addWidget(self.rain_in)
        rain_input_row.addWidget(rain_in_btn)

        self.rain_out = QLineEdit()
        rain_out_btn = QPushButton("Browse")
        rain_out_btn.clicked.connect(
            lambda: self.rain_out.setText(
                QFileDialog.getExistingDirectory(
                    self,
                    "Select Output Folder",
                )
            )
        )
        rain_output_row = QHBoxLayout()
        rain_output_row.addWidget(self.rain_out)
        rain_output_row.addWidget(rain_out_btn)

        self.rain_a = QDoubleSpinBox()
        self.rain_a.setRange(0.0001, 1000000.0)
        self.rain_a.setDecimals(4)
        self.rain_a.setValue(200.0)

        self.rain_b = QDoubleSpinBox()
        self.rain_b.setRange(0.0001, 100.0)
        self.rain_b.setDecimals(4)
        self.rain_b.setValue(1.6)

        self.rain_height = QDoubleSpinBox()
        self.rain_height.setRange(0.0, 50.0)
        self.rain_height.setDecimals(2)
        self.rain_height.setSuffix(" km")
        self.rain_height.setValue(2.0)

        run_btn = QPushButton("Run Rain Conversion")
        run_btn.clicked.connect(self.run_rain)

        layout.addWidget(QLabel("Input Gridded File"))
        layout.addLayout(rain_input_row)
        layout.addWidget(QLabel("Output Folder"))
        layout.addLayout(rain_output_row)
        layout.addWidget(QLabel("Coefficient a"))
        layout.addWidget(self.rain_a)
        layout.addWidget(QLabel("Coefficient b"))
        layout.addWidget(self.rain_b)
        layout.addWidget(QLabel("Height"))
        layout.addWidget(self.rain_height)
        layout.addWidget(run_btn)
        layout.addStretch(1)

        widget.setLayout(layout)
        return widget

    def build_ppi_widget(self):

        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.ppi_in = QLineEdit()
        self.ppi_in.editingFinished.connect(self.load_ppi_metadata_from_input)
        ppi_in_btn = QPushButton("Browse")
        ppi_in_btn.clicked.connect(self.select_ppi_input_file)
        ppi_input_row = QHBoxLayout()
        ppi_input_row.addWidget(self.ppi_in)
        ppi_input_row.addWidget(ppi_in_btn)

        self.ppi_out = QLineEdit()
        ppi_out_btn = QPushButton("Browse")
        ppi_out_btn.clicked.connect(
            lambda: self.ppi_out.setText(
                QFileDialog.getExistingDirectory(
                    self,
                    "Select Output Folder",
                )
            )
        )
        ppi_output_row = QHBoxLayout()
        ppi_output_row.addWidget(self.ppi_out)
        ppi_output_row.addWidget(ppi_out_btn)

        self.ppi_resolution = QDoubleSpinBox()
        self.ppi_resolution.setRange(0.1, 20.0)
        self.ppi_resolution.setDecimals(2)
        self.ppi_resolution.setSuffix(" km")
        self.ppi_resolution.setValue(PPI_DEFAULT_RESOLUTION_KM)

        self.ppi_resolution_hint = QLabel(
            f"Suggested horizontal resolution: {PPI_DEFAULT_RESOLUTION_KM:.2f} km"
        )

        self.ppi_sweep_combo = QComboBox()
        self.ppi_sweep_combo.addItem("Select radar file first", -1)
        self.ppi_variable_combo = QComboBox()
        self.set_variable_options(self.ppi_variable_combo, [])
        self.ppi_in.textChanged.connect(self.reset_ppi_metadata)

        run_btn = QPushButton("Run PPI")
        run_btn.clicked.connect(self.run_ppi)

        layout.addWidget(QLabel("Input Radar File"))
        layout.addLayout(ppi_input_row)
        layout.addWidget(QLabel("Variable"))
        layout.addWidget(self.ppi_variable_combo)
        layout.addWidget(QLabel("Output Folder"))
        layout.addLayout(ppi_output_row)
        layout.addWidget(QLabel("Horizontal Resolution"))
        layout.addWidget(self.ppi_resolution)
        layout.addWidget(self.ppi_resolution_hint)
        layout.addWidget(QLabel("Sweep Number"))
        layout.addWidget(self.ppi_sweep_combo)
        layout.addWidget(run_btn)
        layout.addStretch(1)

        widget.setLayout(layout)
        return widget

    def build_cappi_widget(self):

        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.cappi_in = QLineEdit()
        self.cappi_in.editingFinished.connect(self.load_cappi_metadata_from_input)
        cappi_in_btn = QPushButton("Browse")
        cappi_in_btn.clicked.connect(self.select_cappi_input_file)
        cappi_input_row = QHBoxLayout()
        cappi_input_row.addWidget(self.cappi_in)
        cappi_input_row.addWidget(cappi_in_btn)

        self.cappi_out = QLineEdit()
        cappi_out_btn = QPushButton("Browse")
        cappi_out_btn.clicked.connect(self.select_cappi_output_file)
        cappi_output_row = QHBoxLayout()
        cappi_output_row.addWidget(self.cappi_out)
        cappi_output_row.addWidget(cappi_out_btn)

        self.altitude = QDoubleSpinBox()
        self.altitude.setRange(0.0, 50.0)
        self.altitude.setDecimals(2)
        self.altitude.setSuffix(" km")
        self.altitude.setValue(2.0)
        self.cappi_height_hint = QLabel("Available height range: 0.00 km to 50.00 km")
        self.cappi_variable_combo = QComboBox()
        self._cappi_fields = {}
        self.cappi_variable_combo.currentIndexChanged.connect(self.update_cappi_variable_height)
        self.cappi_in.textChanged.connect(self.reset_cappi_metadata)
        self.reset_cappi_metadata()

        btn_cappi = QPushButton("Run CAPPI")
        btn_cappi.clicked.connect(self.run_cappi)

        layout.addWidget(QLabel("Input Gridded File"))
        layout.addLayout(cappi_input_row)
        layout.addWidget(QLabel("Variable"))
        layout.addWidget(self.cappi_variable_combo)
        layout.addWidget(QLabel("Output GeoTIFF"))
        layout.addLayout(cappi_output_row)
        layout.addWidget(QLabel("Height"))
        layout.addWidget(self.altitude)
        layout.addWidget(self.cappi_height_hint)
        layout.addWidget(btn_cappi)
        layout.addStretch(1)

        widget.setLayout(layout)
        return widget

    def select_ppi_input_file(self):

        filename = QFileDialog.getOpenFileName(
            self,
            "Select Raw Radar File",
            "",
            "Radar Files (*.dwr *.nc *.nc4);;All Files (*)"
        )[0]

        if not filename:
            return

        self.ppi_in.setText(filename)
        self.parent.populate_ppi_metadata(filename)

    def select_cappi_output_file(self):

        from core.fields import field_filename
        variable = field_filename(self.cappi_variable_combo.currentData() or "DBZ")
        default_name = f"cappi_{variable}_{self.altitude.value():.2f}km.tif"
        filename = QFileDialog.getSaveFileName(
            self,
            "Save CAPPI GeoTIFF",
            self.cappi_out.text().strip() or default_name,
            "GeoTIFF Files (*.tif *.tiff);;All Files (*)"
        )[0]

        if filename:
            self.cappi_out.setText(filename)

    def select_cappi_input_file(self):

        filename = QFileDialog.getOpenFileName(
            self,
            "Select Gridded NetCDF File",
            "",
            "NetCDF Grid Files (*.nc *.nc4);;All Files (*)"
        )[0]

        if not filename:
            return

        self.cappi_in.setText(filename)
        self.parent.populate_cappi_metadata(filename)

    def load_cappi_metadata_from_input(self):

        filename = self.cappi_in.text().strip()

        if not filename:
            self.reset_cappi_metadata()
            return

        if os.path.isfile(filename):
            self.parent.populate_cappi_metadata(filename)
            return

        self.reset_cappi_metadata()

    def set_variable_options(self, combo, fields):
        from core.fields import select_field
        previous = combo.currentData()
        names = [field["name"] for field in fields]
        combo.blockSignals(True)
        combo.clear()
        for field in fields:
            label = field["name"]
            if field.get("units"):
                label += f" ({field['units']})"
            combo.addItem(label, field["name"])
        if fields:
            selected = previous if previous in names else select_field(fields)
            combo.setCurrentIndex(combo.findData(selected))
        else:
            combo.addItem("Select a valid input file first", None)
        combo.setEnabled(bool(fields))
        combo.blockSignals(False)

    def reset_ppi_metadata(self, *_args):
        self.set_ppi_metadata([], PPI_DEFAULT_RESOLUTION_KM)

    def reset_cappi_metadata(self, *_args):
        self._cappi_fields = {}
        self.set_variable_options(self.cappi_variable_combo, [])
        self.altitude.setEnabled(False)
        self.cappi_height_hint.setText("Select a valid grid to load variables and heights.")

    def set_cappi_metadata(self, fields):
        self._cappi_fields = {field["name"]: field for field in fields}
        self.set_variable_options(self.cappi_variable_combo, fields)
        self.update_cappi_variable_height()

    def update_cappi_variable_height(self, *_args):
        field = self._cappi_fields.get(self.cappi_variable_combo.currentData())
        if field is None:
            self.altitude.setEnabled(False)
            return
        self.set_cappi_height_range(field["min_height_km"], field["max_height_km"])
        self.altitude.setEnabled(True)

    def set_cappi_height_range(self, min_height_km, max_height_km):

        min_height_km = float(min_height_km)
        max_height_km = float(max_height_km)

        if max_height_km < min_height_km:
            min_height_km, max_height_km = max_height_km, min_height_km

        self.altitude.blockSignals(True)
        self.altitude.setRange(min_height_km, max_height_km)
        self.altitude.setValue(
            min(
                max(self.altitude.value(), min_height_km),
                max_height_km,
            )
        )
        self.altitude.blockSignals(False)
        self.cappi_height_hint.setText(
            f"Available height range: {min_height_km:.2f} km to {max_height_km:.2f} km"
        )

    def load_ppi_metadata_from_input(self):

        filename = self.ppi_in.text().strip()

        if not filename:
            self.set_ppi_metadata([], PPI_DEFAULT_RESOLUTION_KM)
            return

        if os.path.isfile(filename):
            self.parent.populate_ppi_metadata(filename)
            return

        self.set_ppi_metadata([], PPI_DEFAULT_RESOLUTION_KM)

    def set_ppi_metadata(self, sweeps, suggested_resolution_km, fields=None):

        self.set_variable_options(self.ppi_variable_combo, fields or [])

        self.ppi_sweep_combo.blockSignals(True)
        self.ppi_sweep_combo.clear()

        if sweeps:
            for sweep in sweeps:
                self.ppi_sweep_combo.addItem(
                    sweep["label"],
                    int(sweep["index"]),
                )
        else:
            self.ppi_sweep_combo.addItem("No sweeps available", -1)

        self.ppi_sweep_combo.blockSignals(False)
        self.ppi_resolution_hint.setText(
            f"Suggested horizontal resolution: {float(suggested_resolution_km):.2f} km"
        )

    def build_file_io_widget(
        self,
        run_func,
        input_attr,
        output_attr,
        input_dialog_title,
        output_dialog_title,
        run_button_text="Run",
    ):

        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        input_edit = QLineEdit()
        setattr(self, input_attr, input_edit)
        input_btn = QPushButton("Browse")
        input_btn.clicked.connect(
            lambda: input_edit.setText(
                QFileDialog.getOpenFileName(
                    self,
                    input_dialog_title,
                    "",
                    "NetCDF Files (*.nc *.nc4);;All Files (*)"
                )[0]
            )
        )

        input_row = QHBoxLayout()
        input_row.addWidget(input_edit)
        input_row.addWidget(input_btn)

        output_edit = QLineEdit()
        setattr(self, output_attr, output_edit)
        output_btn = QPushButton("Browse")
        output_btn.clicked.connect(
            lambda: output_edit.setText(
                QFileDialog.getExistingDirectory(
                    self,
                    output_dialog_title,
                )
            )
        )

        output_row = QHBoxLayout()
        output_row.addWidget(output_edit)
        output_row.addWidget(output_btn)

        run_btn = QPushButton(run_button_text)
        run_btn.clicked.connect(run_func)

        layout.addWidget(QLabel("Input"))
        layout.addLayout(input_row)
        layout.addWidget(QLabel("Output"))
        layout.addLayout(output_row)
        layout.addWidget(run_btn)
        layout.addStretch(1)

        widget.setLayout(layout)
        return widget

    def select_download_folder(self):
        folder = QFileDialog.getExistingDirectory(self)
        self.download_out.setText(folder)

    def run_download(self):
        if self.parent.log_panel.active:
            self.parent.log_panel.log("Finish the current operation before starting another.")
            return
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
        self.parent.log_panel.start_task("Checking download availability")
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
        self.prepare_thread.finished.connect(self.release_prepare_thread)
        self.prepare_thread.start()

    def on_prepare_finished(self, plan, output):
        self.close_progress_dialog()
        self.set_download_controls_enabled(True)

        if not plan:
            self.parent.log_panel.finish_task(False, "No files available or availability check failed; see log.")
            return

        self.parent.log_panel.finish_task(True, "Availability check complete")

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
            self.parent.log_panel.finish_task(False, "Download cancelled")
            return

        self.parent.log_panel.log(
            f"⬇ Starting download of {total_files} file(s) ({total_size_mb:.2f} MB)..."
        )
        self.start_download_thread(plan, output)

    def start_download_thread(self, plan, output):
        self.parent.log_panel.start_task("Downloading radar files")
        self.set_download_controls_enabled(False)
        self.dialog = ProgressDialog(self)
        self.dialog.set_total_summary(plan["total_files"], plan["total_size_mb"])

        self.thread = DownloadThread(plan, output)
        self.thread.setParent(self)
        self.thread.log_signal.connect(self.parent.log_panel.log)
        self.thread.file_started.connect(self.dialog.set_current_file)
        self.thread.file_started.connect(self.update_download_file_status)
        self.thread.file_progress.connect(self.dialog.update_file_progress)
        self.thread.total_progress.connect(self.dialog.update_total_progress)
        self.thread.total_progress.connect(self.parent.log_panel.update_progress)
        self.thread.completed.connect(self.on_download_finished)
        self.thread.finished.connect(self.release_download_thread)

        self.dialog.abort_btn.clicked.connect(self.thread.stop)

        self.thread.start()
        self.dialog.show()

    def on_download_finished(self, _success):
        cancelled = self.thread is not None and not self.thread._running
        self.parent.log_panel.finish_task(
            _success,
            "Download cancelled" if cancelled else (
                "Download complete" if _success else "Download failed; see log."
            ),
        )
        self.close_progress_dialog()
        self.set_download_controls_enabled(True)

    def update_download_file_status(self, filename, index, total):
        self.parent.log_panel.status_label.setText(f"Downloading {index}/{total}: {filename}")

    def release_prepare_thread(self):
        worker = self.sender()
        if self.prepare_thread is worker:
            self.prepare_thread = None
        worker.deleteLater()

    def release_download_thread(self):
        worker = self.sender()
        if self.thread is worker:
            self.thread = None
        worker.deleteLater()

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
        self.parent.left_panel_run_correction()

    def run_rain(self):
        self.parent.left_panel_run_rain()

    def run_ppi(self):
        self.parent.left_panel_run_ppi()

    def run_cappi(self):
        self.parent.left_panel_run_cappi()


class DownloadThread(QThread):
    file_started = pyqtSignal(str, int, int)
    file_progress = pyqtSignal(object, object)
    total_progress = pyqtSignal(object, object)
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
