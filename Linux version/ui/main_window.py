from PyQt5.QtWidgets import *
from PyQt5.QtCore import QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPen
import os

from matplotlib import cm, colors
import numpy as np

# UI modules
from ui.left_panel import LeftPanel
from ui.log_panel import LogPanel
from ui.processing_worker import ProcessingWorker
from ui.dataset_panel import DatasetPanel
from ui.grid_viewer import GridViewer
from map.map_view import MapView

class ColorScaleWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cmap_name = "turbo"
        self.vmin = 0.0
        self.vmax = 1.0
        self.stretch = "linear"
        self.gamma = 1.0
        self.stretch_factor = 1.0
        self.stretch_values = [0.0, 1.0]
        self.stretch_positions = [0.0, 1.0]
        self.setMinimumSize(118, 248)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def sizeHint(self):

        return QSize(118, 248)

    def set_scale(
        self,
        cmap_name,
        vmin,
        vmax,
        stretch="linear",
        gamma=1.0,
        stretch_factor=1.0,
        stretch_values=None,
        stretch_positions=None,
    ):

        self.cmap_name = cmap_name or "turbo"
        self.vmin = float(vmin)
        self.vmax = float(vmax)
        self.stretch = stretch or "linear"
        self.gamma = float(gamma or 1.0)
        self.stretch_factor = float(stretch_factor or 1.0)
        self.stretch_values = list(stretch_values or [self.vmin, self.vmax])
        self.stretch_positions = list(stretch_positions or [0.0, 1.0])
        if self.vmax == self.vmin:
            self.vmax = self.vmin + 1.0
        self.update()

    def _normalize_value(self, value):

        span = self.vmax - self.vmin
        if span <= 0:
            return 0.0

        ratio = (float(value) - self.vmin) / span
        ratio = min(max(ratio, 0.0), 1.0)

        if self.stretch == "power" and self.gamma > 0:
            return ratio ** self.gamma

        if self.stretch == "log1p" and self.stretch_factor > 0:
            return np.log1p(self.stretch_factor * ratio) / np.log1p(self.stretch_factor)

        if self.stretch == "quantile" and len(self.stretch_values) >= 2:
            return float(
                np.interp(
                    float(value),
                    np.asarray(self.stretch_values, dtype=float),
                    np.asarray(self.stretch_positions, dtype=float),
                    left=0.0,
                    right=1.0,
                )
            )

        return ratio

    def _inverse_normalize_value(self, normalized):

        normalized = min(max(float(normalized), 0.0), 1.0)

        if self.stretch == "power" and self.gamma > 0:
            return normalized ** (1.0 / self.gamma)

        if self.stretch == "log1p" and self.stretch_factor > 0:
            return np.expm1(normalized * np.log1p(self.stretch_factor)) / self.stretch_factor

        if self.stretch == "quantile" and len(self.stretch_values) >= 2:
            return float(
                np.interp(
                    normalized,
                    np.asarray(self.stretch_positions, dtype=float),
                    np.asarray(self.stretch_values, dtype=float),
                    left=float(self.stretch_values[0]),
                    right=float(self.stretch_values[-1]),
                )
            )

        return normalized

    def _format_tick_label(self, value):

        magnitude = max(abs(self.vmin), abs(self.vmax), abs(float(value)))

        if magnitude >= 100:
            return f"{value:.0f}"
        if magnitude >= 10:
            return f"{value:.1f}"
        return f"{value:.2f}"

    def _nice_step(self, raw_step):

        if raw_step <= 0:
            return 1.0

        exponent = np.floor(np.log10(raw_step))
        fraction = raw_step / (10 ** exponent)

        if fraction <= 1.0:
            nice_fraction = 1.0
        elif fraction <= 2.0:
            nice_fraction = 2.0
        elif fraction <= 2.5:
            nice_fraction = 2.5
        elif fraction <= 5.0:
            nice_fraction = 5.0
        else:
            nice_fraction = 10.0

        return nice_fraction * (10 ** exponent)

    def _build_tick_values(self):

        span = self.vmax - self.vmin
        if span <= 0:
            return [self.vmin, self.vmax]

        if self.stretch == "quantile" and len(self.stretch_values) >= 2:
            values = [
                float(value)
                for value in self.stretch_values
            ]
            values[0] = self.vmin
            values[-1] = self.vmax
            values = sorted(set(round(value, 6) for value in values))
            return list(reversed(values))

        if self.stretch == "log1p":
            if span >= 1000:
                target_count = 14
            elif span >= 100:
                target_count = 12
            else:
                target_count = 10

            ratios = [
                self._inverse_normalize_value(index / max(target_count - 1, 1))
                for index in range(target_count)
            ]
            values = [
                self.vmin + (span * ratio)
                for ratio in ratios
            ]
            values[0] = self.vmin
            values[-1] = self.vmax
            values = sorted(set(round(float(value), 6) for value in values))
            return list(reversed(values))

        if span >= 1000:
            target_count = 13
        elif span >= 500:
            target_count = 12
        elif span >= 100:
            target_count = 10
        elif span >= 10:
            target_count = 8
        else:
            target_count = 6

        step = self._nice_step(span / max(target_count - 1, 1))
        start = np.floor(self.vmin / step) * step
        end = np.ceil(self.vmax / step) * step
        values = list(np.arange(start, end + (step * 0.5), step))
        values = [value for value in values if self.vmin <= value <= self.vmax]

        if not values or abs(values[0] - self.vmin) > (step * 0.05):
            values.insert(0, self.vmin)
        if abs(values[-1] - self.vmax) > (step * 0.05):
            values.append(self.vmax)

        values = sorted(set(round(float(value), 6) for value in values))
        return list(reversed(values))

    def paintEvent(self, _event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        rect = self.rect().adjusted(0, 0, -1, -1)
        painter.fillRect(rect, QColor(255, 255, 255, 0))

        top_margin = 8.0
        bottom_margin = 8.0
        bar_x = 8.0
        bar_width = 34.0
        bar_height = max(rect.height() - top_margin - bottom_margin, 24.0)
        bar_rect = QRectF(bar_x, top_margin, bar_width, bar_height)

        gradient = QLinearGradient(bar_rect.left(), bar_rect.bottom(), bar_rect.left(), bar_rect.top())
        for stop in np.linspace(0.0, 1.0, 9):
            gradient.setColorAt(float(stop), QColor(colors.to_hex(cm.get_cmap(self.cmap_name)(stop))))

        painter.setPen(QPen(QColor("#475569"), 1.0))
        painter.setBrush(gradient)
        painter.drawRoundedRect(bar_rect, 8.0, 8.0)

        tick_pen = QPen(QColor("#334155"), 1.2)
        text_pen = QPen(QColor("#111827"))
        font_metrics = painter.fontMetrics()
        values = self._build_tick_values()

        for value in values:
            ratio = 1.0 - self._normalize_value(value)
            y = bar_rect.top() + (bar_rect.height() * ratio)
            tick_start = bar_rect.right() + 4.0
            tick_end = tick_start + (12.0 if value in (values[0], values[-1]) else 9.0)
            painter.setPen(tick_pen)
            painter.drawLine(int(tick_start), int(round(y)), int(tick_end), int(round(y)))

            text_rect = QRectF(
                tick_end + 5.0,
                y - (font_metrics.height() / 2.0),
                rect.width() - tick_end - 8.0,
                font_metrics.height(),
            )
            painter.setPen(text_pen)
            painter.drawText(
                text_rect,
                Qt.AlignLeft | Qt.AlignVCenter,
                self._format_tick_label(value),
            )


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        
        self.apply_theme()
        self.setWindowTitle("Rainfall Estimation Toolkit")
        self.setMinimumSize(1100, 680)
        self.resize(1480, 900)
        self.left_panel = LeftPanel(self)
        self.log_panel = LogPanel()
        self.processing_worker = None
        self._processing_callback = None
        self.xg = None  # store grid data
        self.grid_viewer = None
        self.front_viewer = None
        self.current_grid_path = None
        self.side_placeholder = None
        self.front_placeholder = None
        self.bottom_info_panel = None
        self.map_panel = None
        self.map_overlay_panel = None
        self.selection_frozen = False

        self.initUI()

    # ================= UI =================
    def initUI(self):

        central = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        header = QFrame()
        header.setObjectName("appHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 16, 10)
        header_layout.setSpacing(12)

        title_block = QVBoxLayout()
        title_block.setSpacing(2)
        title = QLabel("Rainfall Estimation Toolkit")
        title.setObjectName("appTitle")
        subtitle = QLabel("Radar processing, rainfall products, and map inspection")
        subtitle.setObjectName("appSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header_layout.addLayout(title_block)
        header_layout.addStretch(1)
        main_layout.addWidget(header)
        
        
        # -------- SPLITTERS (Resizable Layout) --------
        main_splitter = QSplitter(Qt.Vertical)
        self.main_splitter = main_splitter

        top_splitter = QSplitter(Qt.Horizontal)
        self.top_splitter = top_splitter

        # CENTER VIEW
        self.map_view = MapView()
        self.map_view.mapPointHovered.connect(
            self.handle_map_point_hovered
        )
        self.map_view.mapPointSelected.connect(
            self.handle_map_point_clicked
        )
        self.map_view.mapPointDoubleClicked.connect(
            self.handle_map_point_double_clicked
        )

        self.map_panel = QFrame()
        self.map_panel.setStyleSheet("background: transparent;")
        map_layout = QHBoxLayout(self.map_panel)
        map_layout.setContentsMargins(0, 0, 0, 0)
        map_layout.addWidget(self.map_view, 1)
        self.map_overlay_panel = self.build_map_overlay_panel(self)
        self.map_overlay_panel.hide()

        self.top_center_splitter = QSplitter(Qt.Horizontal)
        self.top_center_splitter.addWidget(self.map_panel)

        self.side_placeholder = self.create_placeholder(
            "Generate or add a gridded NetCDF dataset to see the side section here."
        )
        self.top_center_splitter.addWidget(self.side_placeholder)
        self.top_center_splitter.addWidget(self.map_overlay_panel)
        self.top_center_splitter.setStretchFactor(0, 5)
        self.top_center_splitter.setStretchFactor(1, 3)
        self.top_center_splitter.setStretchFactor(2, 2)

        self.bottom_center_splitter = QSplitter(Qt.Horizontal)
        self.front_placeholder = self.create_placeholder(
            "Generate or add a gridded NetCDF dataset to see the front section here."
        )
        self.bottom_center_splitter.addWidget(self.front_placeholder)

        self.bottom_info_panel = self.build_bottom_info_panel()
        self.bottom_center_splitter.addWidget(self.bottom_info_panel)
        self.bottom_center_splitter.setStretchFactor(0, 4)
        self.bottom_center_splitter.setStretchFactor(1, 2)

        self.center_splitter = QSplitter(Qt.Vertical)
        self.center_splitter.addWidget(self.top_center_splitter)
        self.center_splitter.addWidget(self.bottom_center_splitter)
        self.center_splitter.setStretchFactor(0, 4)
        self.center_splitter.setStretchFactor(1, 2)

        self.side_placeholder.hide()
        self.bottom_center_splitter.hide()
        self.bottom_info_panel.hide()

        self.dataset_panel = DatasetPanel()
        # Dataset panel signals
        self.dataset_panel.datasetAdded.connect(
            self.add_dataset
        )

        self.dataset_panel.datasetRemoved.connect(
            self.remove_dataset
        )
        self.dataset_panel.datasetSelected.connect(
            self.focus_dataset
        )

        top_splitter.addWidget(self.left_panel)
        top_splitter.addWidget(self.center_splitter)
        top_splitter.addWidget(self.dataset_panel)

        self.left_panel.setMinimumWidth(372)
        self.dataset_panel.setMinimumWidth(260)
        top_splitter.setStretchFactor(0, 1)
        top_splitter.setStretchFactor(1, 5)
        top_splitter.setStretchFactor(2, 1)
        top_splitter.setSizes([360, 860, 280])
        top_splitter.setChildrenCollapsible(False)

        main_splitter.addWidget(top_splitter)
        main_splitter.addWidget(self.log_panel)
        main_splitter.setStretchFactor(0, 5)
        main_splitter.setStretchFactor(1, 1)
        main_splitter.setSizes([680, 160])
        main_splitter.setChildrenCollapsible(False)

        main_layout.addWidget(main_splitter)

        central.setLayout(main_layout)
        self.setCentralWidget(central)
        self.fit_window_to_screen()
        self.apply_splitter_sizes()

    def fit_window_to_screen(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        min_width = min(1100, available.width())
        min_height = min(680, available.height())
        self.setMinimumSize(min_width, min_height)
        width = min(1440, max(min_width, available.width() - 48))
        height = min(860, max(min_height, available.height() - 48))
        self.resize(width, height)
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def apply_splitter_sizes(self):
        width = max(self.top_splitter.width(), self.width() - 24, 800)
        left = min(390, max(372, int(width * 0.26)))
        right = min(280, max(250, int(width * 0.18)))
        center = max(360, width - left - right)
        self.top_splitter.setSizes([left, center, right])
        height = max(self.main_splitter.height(), self.height() - 120, 480)
        log_height = min(176, max(132, int(height * 0.20)))
        self.main_splitter.setSizes([height - log_height, log_height])

    def showEvent(self, event):
        super().showEvent(event)
        self.apply_splitter_sizes()

    def create_placeholder(self, text):

        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("""
            background-color: rgba(15, 23, 42, 0.92);
            border: 1px solid #334155;
            border-radius: 12px;
            color: #cbd5e1;
            padding: 16px;
        """)
        return label

    def build_map_overlay_panel(self, parent):

        panel = QFrame(parent)
        panel.setFixedWidth(250)
        panel.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Maximum)
        panel.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.92);
                border: 1px solid #cbd5e1;
                border-radius: 12px;
            }
            QLabel {
                color: #111827;
                background: transparent;
            }
            QComboBox {
                background-color: #ffffff;
                border: 1px solid #94a3b8;
                border-radius: 6px;
                padding: 6px;
                color: #111827;
            }
        """)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Layer"))
        self.map_layer_combo = QComboBox()
        self.map_layer_combo.currentTextChanged.connect(
            self.handle_map_layer_changed
        )
        layout.addWidget(self.map_layer_combo)

        overlay_body = QHBoxLayout()
        overlay_body.setSpacing(14)

        self.map_height_panel = QWidget()
        slider_column = QVBoxLayout(self.map_height_panel)
        slider_column.setContentsMargins(0, 0, 0, 0)
        slider_column.addWidget(QLabel("Height"))
        self.map_height_slider = QSlider(Qt.Vertical)
        self.map_height_slider.setMinimum(0)
        self.map_height_slider.setTickPosition(QSlider.TicksRight)
        self.map_height_slider.valueChanged.connect(
            self.handle_map_height_changed
        )
        slider_column.addWidget(
            self.map_height_slider,
            1,
            alignment=Qt.AlignHCenter,
        )
        self.map_height_value_label = QLabel("0.00 km")
        self.map_height_level_label = QLabel("Level 1")
        slider_column.addWidget(self.map_height_value_label, alignment=Qt.AlignHCenter)
        slider_column.addWidget(self.map_height_level_label, alignment=Qt.AlignHCenter)
        overlay_body.addWidget(self.map_height_panel)

        legend_column = QVBoxLayout()
        self.map_legend_title = QLabel("DBZ")
        self.map_legend_title.setAlignment(Qt.AlignCenter)
        legend_column.addWidget(self.map_legend_title)

        self.map_scale_widget = ColorScaleWidget()
        legend_column.addWidget(self.map_scale_widget, 1, alignment=Qt.AlignTop)
        overlay_body.addLayout(legend_column)

        layout.addLayout(overlay_body)
        return panel

    def build_bottom_info_panel(self):

        panel = QFrame()
        panel.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 23, 42, 0.92);
                border: 1px solid #334155;
                border-radius: 12px;
            }
            QLabel {
                color: #e2e8f0;
                background: transparent;
            }
        """)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        title = QLabel("Grid Info")
        title.setStyleSheet("font-weight: bold; color: #f8fafc;")
        layout.addWidget(title)

        self.info_height_label = QLabel("0.00 km")
        self.info_height_level_label = QLabel("Level 1")
        self.info_overlay_status_label = QLabel("Load a grid to view sections.")
        self.info_overlay_status_label.setWordWrap(True)
        self.info_front_label = QLabel("Front slice = -")
        self.info_side_label = QLabel("Side slice = -")
        self.info_pixel_label = QLabel("Pixel = -")
        self.info_hint_label = QLabel("Move over the basemap to update the sections.")
        self.info_hint_label.setWordWrap(True)

        for widget in (
            self.info_height_label,
            self.info_height_level_label,
            self.info_overlay_status_label,
            self.info_front_label,
            self.info_side_label,
            self.info_pixel_label,
            self.info_hint_label,
        ):
            layout.addWidget(widget)

        layout.addStretch(1)
        return panel

    def build_gradient_stylesheet(self, cmap_name):

        stops = []

        for idx, value in enumerate((0.0, 0.16, 0.33, 0.5, 0.67, 0.84, 1.0)):
            color = colors.to_hex(cm.get_cmap(cmap_name)(value))
            stops.append(f"stop:{value:.2f} {color}")

        return (
            "background: qlineargradient("
            "x1:0, y1:1, x2:0, y2:0, "
            + ", ".join(stops)
            + ");"
            "border: 1px solid #64748b;"
            "border-radius: 8px;"
        )

    # =========================================================
    # ---------------- TOOL FUNCTIONS ----------------
    # =========================================================

    def run_processing(self, name, operation, on_success):
        if self.processing_worker is not None or self.log_panel.active:
            self.log_panel.log("Finish the current operation before starting another.")
            return
        self.log_panel.start_task(name)
        self.left_panel.setEnabled(False)
        self.dataset_panel.setEnabled(False)
        self.center_splitter.setEnabled(False)
        self._processing_callback = on_success
        self.processing_worker = ProcessingWorker(operation, self)
        self.processing_worker.message.connect(self.log_panel.log)
        self.processing_worker.result_ready.connect(self.processing_result_ready)
        self.processing_worker.failed.connect(self.processing_failed)
        self.processing_worker.finished.connect(self.processing_finished)
        self.processing_worker.start()

    def processing_result_ready(self, result):
        try:
            self.log_panel.status_label.setText("Opening generated output...")
            self._processing_callback(result)
        except Exception as error:
            self.processing_failed(str(error))
        else:
            self.log_panel.finish_task()

    def processing_failed(self, error):
        self.log_panel.log(
            f"{self.log_panel.task_name} error: {self.format_dependency_error(error)}"
        )
        self.log_panel.finish_task(False)

    def processing_finished(self):
        worker = self.processing_worker
        self.processing_worker = None
        self._processing_callback = None
        self.left_panel.setEnabled(True)
        self.dataset_panel.setEnabled(True)
        self.center_splitter.setEnabled(True)
        worker.deleteLater()

    def closeEvent(self, event):
        if (
            self.processing_worker is not None or self.log_panel.active
            or self.left_panel.prepare_thread is not None
            or self.left_panel.thread is not None
        ):
            self.log_panel.log("Wait for processing to finish, or abort the download, before closing.")
            event.ignore()
            return
        super().closeEvent(event)

    def left_panel_run_grid(self):
        """
        Run grid conversion using:
        - Input file selected in LeftPanel
        - Grid shape values entered in LeftPanel
        """

        # -------------------------------------------------
        # Read input file from LeftPanel
        # -------------------------------------------------
        file = self.left_panel.inp.text().strip()

        if not file:
            self.log_panel.log("❌ Select an input radar file in the left panel")
            return
       
        output_dir = self.left_panel.out.text().strip()

        if not output_dir:
            self.log_panel.log("❌ Select an output folder")
            return
        # -------------------------------------------------
        # Read grid dimensions from LeftPanel
        # grid_shape order must be (z, y, x)
        # -------------------------------------------------
        
        vert_res=self.left_panel.Resz.value()  # Z dimension
        horiz_res=self.left_panel.Resxy.value()   # X dimension
        

        def operation(log):
            from core.grid import create_grid, get_grid_extent, fix_time_units

            height, length = get_grid_extent(file)

            import gc
            gc.collect()            

            log(
                f"🔄 Running 3D grid conversion "
                f"(height={height:.2f} km, length={length:.2f} km, "
                f"vert_res={vert_res}, horiz_res={horiz_res})..."
            )
            
            print("Opening original file")
            fixed_file = fix_time_units(str(file))

            print("Fixed file:", fixed_file)

            print("Calling sweeps2gridnc")
                        
            
            
            # Generate the grid
            grid = create_grid(
                fixed_file, height, length, vert_res, horiz_res)

            log("Grid created. Saving NetCDF...")

            output_file = self.save_grid_dataset(
                grid,
                file,
                output_dir,
                log=log,
            )
            return grid, output_file

        def display_result(result):
            self.xg, output_file = result
            self.log_panel.log(
                f"✅ Grid created and saved to:\n{output_file}"
            )

            self.current_grid_path = output_file
            self.dataset_panel.add_dataset_item(
                output_file,
                emit_signal=False
            )
            self.map_view.add_dataset(output_file)

            self.open_grid_viewer(
                self.xg,
                "3D Radar Grid Visualization",
                dataset_path=output_file
            )
        self.run_processing("Grid conversion", operation, display_result)

    # ---------------- CAPPI ----------------
    def left_panel_run_cappi(self):
        input_file = self.left_panel.cappi_in.text().strip()
        output_target = self.left_panel.cappi_out.text().strip()
        height_km = float(self.left_panel.altitude.value())
        field_name = self.left_panel.cappi_variable_combo.currentData()

        if not input_file:
            self.log_panel.log("❌ Select an input gridded NetCDF file for CAPPI")
            return

        if not output_target:
            self.log_panel.log("❌ Select an output GeoTIFF path for CAPPI")
            return

        if not field_name:
            self.log_panel.log("Select a valid input grid and a variable for CAPPI.")
            return

        def operation(log):
            from core.cappi import convert_grid_to_cappi

            log(
                f"📡 Generating CAPPI {field_name} GeoTIFF at {height_km:.2f} km..."
            )

            return convert_grid_to_cappi(
                input_file,
                output_target,
                height_km=height_km,
                field_name=field_name,
            )
        def display_result(result):
            self.dataset_panel.add_dataset_item(
                result["output_path"],
                emit_signal=False,
            )
            self.focus_dataset(
                result["output_path"],
                log_selection=False,
            )
            self.log_panel.log(
                f"✅ CAPPI GeoTIFF saved to:\n{result['output_path']}"
            )
            self.log_panel.log(
                f"ℹ CAPPI {result['field_name']} extracted from {os.path.basename(input_file)} at {result['height_km']:.2f} km"
            )

        self.run_processing("CAPPI", operation, display_result)

    def left_panel_run_correction(self):

        input_file = self.left_panel.correction_in.text().strip()
        output_target = self.left_panel.correction_out.text().strip()

        if not input_file:
            self.log_panel.log("❌ Select an input radar file for clutter removal")
            return

        if not output_target:
            self.log_panel.log("❌ Select an output folder for clutter removal")
            return

        def operation(log):
            from core.clutter import remove_clutter

            log("Running clutter removal...")
            return remove_clutter(input_file, output_target)

        def display_result(output_file):
            self.log_panel.log(
                f"✅ Clutter-removed radar saved to:\n{output_file}"
            )

        self.run_processing("Clutter removal", operation, display_result)

    def populate_ppi_metadata(self, filename):

        if not filename:
            return

        try:
            from core.ppi import inspect_ppi_input

            metadata = inspect_ppi_input(filename)
            self.left_panel.set_ppi_metadata(
                metadata["sweeps"],
                metadata["suggested_resolution_km"],
                metadata["fields"],
            )
            self.log_panel.log(
                f"ℹ PPI sweeps loaded from {os.path.basename(filename)}"
            )
        except Exception as e:
            self.left_panel.set_ppi_metadata([], 1.0)
            self.log_panel.log(
                f"❌ Could not inspect radar file for PPI: {self.format_dependency_error(e)}"
            )

    def populate_cappi_metadata(self, filename, log_message=True):

        if not filename:
            self.left_panel.reset_cappi_metadata()
            return

        try:
            from core.cappi import inspect_grid_height_range

            metadata = inspect_grid_height_range(filename)
            self.left_panel.set_cappi_metadata(metadata["fields"])
            if log_message:
                self.log_panel.log(
                    f"ℹ CAPPI height range loaded: "
                    f"{self.left_panel.altitude.minimum():.2f} to {self.left_panel.altitude.maximum():.2f} km"
                )
        except Exception as e:
            self.left_panel.reset_cappi_metadata()
            if log_message:
                self.log_panel.log(
                    f"❌ Could not inspect grid file for CAPPI: "
                    f"{self.format_dependency_error(e)}"
                )

    # ---------------- PPI ----------------
    def left_panel_run_ppi(self):
        input_file = self.left_panel.ppi_in.text().strip()
        output_target = self.left_panel.ppi_out.text().strip()
        resolution_km = float(self.left_panel.ppi_resolution.value())
        sweep_index = int(self.left_panel.ppi_sweep_combo.currentData())
        field_name = self.left_panel.ppi_variable_combo.currentData()

        if not input_file:
            self.log_panel.log("❌ Select an input radar file for PPI")
            return

        if not output_target:
            self.log_panel.log("❌ Select an output folder for PPI")
            return

        if sweep_index < 0:
            self.log_panel.log("❌ Select a sweep from the dropdown")
            return

        if not field_name:
            self.log_panel.log("Select a valid radar file and a variable for PPI.")
            return

        def operation(log):
            from core.ppi import generate_ppi_geotiff

            log(
                f"📡 Generating PPI {field_name} GeoTIFF from sweep {sweep_index} at {resolution_km:.2f} km resolution..."
            )

            return generate_ppi_geotiff(
                input_file,
                output_target,
                sweep_index=sweep_index,
                resolution_km=resolution_km,
                field_name=field_name,
            )
        def display_result(result):
            self.dataset_panel.add_dataset_item(
                result["output_path"],
                emit_signal=False,
            )
            self.log_panel.log(
                f"✅ PPI GeoTIFF saved to:\n{result['output_path']}"
            )
            self.log_panel.log(
                f"ℹ {result['field_name']} sweep {result['sweep_index']} ({result['angle_deg']:.2f} deg) rendered at {result['resolution_km']:.2f} km"
            )

        self.run_processing("PPI", operation, display_result)

    # ---------------- RAINFALL ----------------
    def left_panel_run_rain(self):
        input_file = self.left_panel.rain_in.text().strip()
        output_target = self.left_panel.rain_out.text().strip()
        a = float(self.left_panel.rain_a.value())
        b = float(self.left_panel.rain_b.value())
        height_km = float(self.left_panel.rain_height.value())

        if not input_file:
            self.log_panel.log("❌ Select an input gridded NetCDF file")
            return

        if not output_target:
            self.log_panel.log("❌ Select an output folder for rain conversion")
            return

        def operation(log):
            from core.rainfall import convert_grid_to_rain

            log(
                f"🌧 Computing rainfall from gridded DBZ at {height_km:.2f} km..."
            )

            return convert_grid_to_rain(
                input_file,
                output_target,
                a=a,
                b=b,
                height_km=height_km,
            )
        def display_result(result):
            self.dataset_panel.add_dataset_item(
                result["output_path"],
                emit_signal=False,
            )
            self.log_panel.log(
                f"✅ Rainfall GeoTIFF saved to:\n{result['output_path']}"
            )
            self.log_panel.log(
                f"ℹ Converted DBZ at height {result['height_km']:.2f} km using a={a:.4f}, b={b:.4f}"
            )

        self.run_processing("Rainfall conversion", operation, display_result)

    # ---------------- 3D ----------------
    def left_panel_run_3d(self):

        if self.xg is None:
            self.log_panel.log("❌ Run grid first")
            return

        try:
            self.log_panel.log("🧊 Opening 3D visualization...")

            self.open_grid_viewer(
                self.xg,
                "3D Radar Grid Visualization",
                dataset_path=self.current_grid_path
            )

            self.log_panel.log("✅ 3D view opened")

        except Exception as e:
            self.log_panel.log(f"❌ 3D error: {self.format_dependency_error(e)}")

   
    def add_dataset(self, filename):

        self.log_panel.log(
            f"📂 Added: {os.path.basename(filename)}"
        )
        self.focus_dataset(filename, log_selection=False)

    def focus_dataset(self, filename, log_selection=True):

        if not filename:
            return

        self.map_view.add_dataset(filename)
        self.map_view.show_only_dataset(filename)

        if self.try_open_raster_dataset(filename):
            if log_selection:
                self.log_panel.log(
                    "🗺 Loaded raster output in the map view"
                )
            else:
                self.log_panel.log(
                    "🗺 Opened raster output in the map view"
                )
            return

        if self.try_open_grid_dataset(filename):
            if log_selection:
                self.log_panel.log(
                    "🧭 Loaded plan, front, and side cross-sections for the selected grid"
                )
            else:
                self.log_panel.log(
                    "🧭 Opened plan, front, and side cross-sections for the added grid"
                )
            return

        if log_selection:
            self.log_panel.log(
                "ℹ Automatic visualization is available for gridded NetCDF and GeoTIFF datasets."
            )
    
    
    def remove_dataset(self, filename):

        was_current_dataset = filename == self.current_grid_path

        self.log_panel.log(
            f"🗑 Removed: {os.path.basename(filename)}"
        )

        self.map_view.remove_dataset(filename)

        if not was_current_dataset:
            return

        if self.current_grid_path != filename:
            return

        remaining_layers = self.dataset_panel.get_layers()

        for layer in remaining_layers:
            next_path = layer.get("path")

            if next_path and next_path != filename:
                self.focus_dataset(next_path)
                return

        self.clear_active_grid_view()
   
    # =========================================================
    # ---------------- DISPLAY FUNCTION ----------------
    # =========================================================

    def apply_theme(self):

        self.setStyleSheet("""


        QWidget {
            background-color: #0f172a;
            color: #f1f5f9;
            font-family: 'Segoe UI';
            font-size: 13px;
        }

        QFrame#appHeader {
            background-color: #111827;
            border: 1px solid #334155;
            border-radius: 12px;
        }

        QLabel#appTitle {
            color: #f8fafc;
            font-size: 20px;
            font-weight: 700;
            background: transparent;
        }

        QLabel#appSubtitle {
            color: #94a3b8;
            font-size: 12px;
            background: transparent;
        }

        QToolBox {
        background-color: #111827;
        }

        QToolBox::tab {
            background: #1f2937;
            color: #f9fafb;
            padding: 14px 16px;
            margin: 4px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 15px;
            min-height: 38px;
        }

        QToolBox::tab:selected {
            background: #374151;
            border-left: 4px solid #3b82f6;
        }

        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
            background-color: #334155;
            border: 1px solid #475569;
            border-radius: 6px;
            padding: 6px;
            color: #f1f5f9;
        }

        QLineEdit:focus, QComboBox:focus {
            border: 1px solid #38bdf8;
        }

        QPushButton {
            background-color: #111827;
            border: 1px solid #3b82f6;
            border-radius: 8px;
            padding: 10px;
            color: #93c5fd;
            font-weight: bold;
        }

        QPushButton:hover {
            border: 1px solid #60a5fa;
            background-color: #1e293b;
        }

        QPushButton:pressed {
            background-color: #3b82f6;
            color: #0f172a;
        }

        QToolBox::tab {
            background: #1e293b;
            color: #f9fafb;
            padding: 14px 16px;
            margin: 3px;
            border-radius: 6px;
            font-weight: bold;
            font-size: 15px;
            min-height: 38px;
        }

        QToolBox::tab:selected {
            background: #334155;
            border-left: 3px solid #38bdf8;
        }

        QTextEdit {
            background-color: #020617;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 6px;
        }

        QSplitter::handle {
            background-color: #334155;
            width: 4px;
        }

        """)


    def display(self, data):

        try:
            import matplotlib.pyplot as plt

            img_path = "temp_layer.png"

            plt.imshow(data, cmap='jet')
            plt.axis('off')
            plt.savefig(img_path, bbox_inches='tight', pad_inches=0)
            plt.close()

            self.map_view.add_layer(os.path.abspath(img_path))

        except Exception as e:
            self.log_panel.log(f"❌ Display error: {self.format_dependency_error(e)}")

    def format_dependency_error(self, error):

        message = str(error)

        if "cannot import name 'docstring' from 'matplotlib'" in message:
            return (
                "pyiwr is failing because this Python environment mixes incompatible "
                "matplotlib, scipy, and numpy packages."
            )

        if "Axes3D" in message or "3D toolkit" in message:
            return "matplotlib 3D support is not available in this environment."

        return message

    def save_grid_dataset(self, grid_dataset, source_file, output_dir, log=None):

        log = log or self.log_panel.log

        base_name = os.path.splitext(
            os.path.basename(source_file)
        )[0]

        target_name = f"{base_name}_grid.nc"
        requested_path = os.path.join(
            output_dir,
            target_name
        )

        try:
            os.makedirs(
                output_dir,
                exist_ok=True
            )
            grid_dataset.to_netcdf(requested_path)
            return requested_path
        except PermissionError:
            fallback_dir = os.path.join(
                os.path.dirname(__file__),
                "..",
                "generated_grids"
            )
            fallback_dir = os.path.abspath(fallback_dir)
            os.makedirs(
                fallback_dir,
                exist_ok=True
            )
            fallback_path = os.path.join(
                fallback_dir,
                target_name
            )
            grid_dataset.to_netcdf(fallback_path)
            log(
                f"⚠ Could not write to {output_dir}. "
                f"Saved grid in fallback folder:\n{fallback_path}"
            )
            return fallback_path

    def clear_active_grid_view(self):

        previous_side_viewer = self.grid_viewer
        previous_front_viewer = self.front_viewer

        if self.grid_viewer is not None:
            self.top_center_splitter.replaceWidget(
                1,
                self.side_placeholder
            )

        if self.front_viewer is not None:
            self.bottom_center_splitter.replaceWidget(
                0,
                self.front_placeholder
            )

        if previous_side_viewer is not None:
            previous_side_viewer.deleteLater()
        if previous_front_viewer is not None:
            previous_front_viewer.deleteLater()

        self.grid_viewer = None
        self.front_viewer = None
        self.xg = None
        self.current_grid_path = None
        self.selection_frozen = False

        self.side_placeholder.hide()
        self.front_placeholder.hide()
        self.bottom_center_splitter.hide()
        self.bottom_info_panel.hide()
        self.map_overlay_panel.hide()
        self.top_center_splitter.setSizes([1200, 0, 0])
        self.center_splitter.setSizes([1, 0])

        self.map_view.clear_grid_selection()

        self.map_layer_combo.blockSignals(True)
        self.map_layer_combo.clear()
        self.map_layer_combo.blockSignals(False)

        self.map_height_slider.blockSignals(True)
        self.map_height_slider.setMaximum(0)
        self.map_height_slider.setValue(0)
        self.map_height_slider.blockSignals(False)
        self.map_height_panel.show()

        self.map_height_value_label.setText("0.00 km")
        self.map_height_level_label.setText("Level 1")
        self.map_legend_title.setText("Value")
        self.map_scale_widget.set_scale("turbo", 0.0, 1.0)
        self.info_height_label.setText("0.00 km")
        self.info_height_level_label.setText("Level 1")
        self.info_overlay_status_label.setText("Load a grid to view sections.")
        self.info_front_label.setText("Front slice = -")
        self.info_side_label.setText("Side slice = -")
        self.info_pixel_label.setText("Pixel = -")
        self.info_hint_label.setText("Move over the basemap to update the sections.")

    def show_raster_overlay(self, raster_path, overlay):

        self.clear_active_grid_view()
        self.current_grid_path = raster_path
        self.map_view.add_dataset(raster_path)
        self.map_view.show_only_dataset(raster_path)
        self.map_view.set_grid_plan_overlay(
            raster_path,
            overlay["image_url"],
            overlay["bounds"],
            opacity=0.82,
            fit=True,
        )
        self.update_map_overlay_scale(overlay)
        self.map_layer_combo.blockSignals(True)
        self.map_layer_combo.clear()
        self.map_layer_combo.addItem(overlay.get("field_name", "Raster"))
        self.map_layer_combo.setCurrentIndex(0)
        self.map_layer_combo.blockSignals(False)
        self.map_height_slider.blockSignals(True)
        self.map_height_slider.setMaximum(0)
        self.map_height_slider.setValue(0)
        self.map_height_slider.blockSignals(False)
        self.map_height_panel.hide()
        self.map_overlay_panel.show()
        self.top_center_splitter.setSizes([980, 0, 260])
        self.center_splitter.setSizes([1, 0])

    def try_open_raster_dataset(self, filename):

        if not filename.lower().endswith((".tif", ".tiff")):
            return False

        try:
            from core.rainfall import build_raster_overlay

            overlay = build_raster_overlay(filename)
        except Exception as error:
            self.log_panel.log(
                f"⚠ Could not open raster dataset: "
                f"{self.format_dependency_error(error)}"
            )
            return False

        self.show_raster_overlay(filename, overlay)
        return True

    def open_grid_viewer(self, grid, title, dataset_path=None):

        previous_side_viewer = self.grid_viewer
        previous_front_viewer = self.front_viewer

        self.current_grid_path = dataset_path or self.current_grid_path
        self.selection_frozen = False

        self.grid_viewer = GridViewer(
            grid,
            dataset_path=self.current_grid_path,
            parent=self,
            section_mode="side",
            show_controls=False,
            emit_map_signals=True,
            show_colorbar=False,
        )
        self.front_viewer = GridViewer(
            grid,
            dataset_path=self.current_grid_path,
            parent=self,
            section_mode="front",
            show_controls=False,
            emit_map_signals=False,
            show_colorbar=False,
        )

        self.grid_viewer.planOverlayChanged.connect(
            self.update_plan_overlay
        )
        self.grid_viewer.selectionChanged.connect(
            self.update_plan_selection
        )
        self.grid_viewer.viewStateChanged.connect(
            self.handle_side_view_state_changed
        )
        self.grid_viewer.setObjectName("sideGridViewer")
        self.front_viewer.setObjectName("frontGridViewer")
        self.top_center_splitter.replaceWidget(
            1,
            self.grid_viewer
        )
        self.bottom_center_splitter.replaceWidget(
            0,
            self.front_viewer
        )

        if previous_side_viewer is not None:
            previous_side_viewer.deleteLater()
        if previous_front_viewer is not None:
            previous_front_viewer.deleteLater()

        self.side_placeholder.hide()
        self.bottom_center_splitter.show()
        self.bottom_info_panel.show()
        self.grid_viewer.show()
        self.front_viewer.show()
        self.map_overlay_panel.show()

        if self.current_grid_path:
            self.left_panel.cappi_in.setText(self.current_grid_path)
            self.populate_cappi_metadata(
                self.current_grid_path,
                log_message=False,
            )
            self.left_panel.rain_in.setText(self.current_grid_path)

        self.grid_viewer.refresh_view()
        self.handle_side_view_state_changed(self.grid_viewer.get_view_state())
        self.top_center_splitter.setSizes([900, 420, 240])
        self.bottom_center_splitter.setSizes([900, 420])
        self.center_splitter.setSizes([520, 240])
        self.log_panel.log(f"🧭 {title} loaded in the main view")

    def try_open_grid_dataset(self, filename):

        if not filename.lower().endswith((".nc", ".nc4")):
            return False

        try:
            dataset = self.load_grid_dataset(filename)
        except Exception as error:
            self.log_panel.log(
                f"⚠ Could not open dataset as NetCDF grid: "
                f"{self.format_dependency_error(error)}"
            )
            return False

        if not self.is_grid_dataset(dataset):
            return False

        self.xg = dataset
        self.current_grid_path = filename
        self.open_grid_viewer(
            dataset,
            f"3D Radar Grid Visualization - {os.path.basename(filename)}",
            dataset_path=filename
        )
        return True

    def load_grid_dataset(self, filename):

        import xarray as xr

        errors = []

        for engine in ("h5netcdf", None, "netcdf4", "scipy"):
            try:
                kwargs = {} if engine is None else {"engine": engine}
                return xr.load_dataset(filename, **kwargs)
            except Exception as error:
                errors.append((engine or "default", error))

        engine_messages = ", ".join(
            f"{name}: {error}"
            for name, error in errors
        )
        raise OSError(engine_messages)

    def is_grid_dataset(self, dataset):

        z_candidates = {"z", "altitude", "height", "level", "vertical"}
        y_candidates = {"y", "lat", "latitude"}
        x_candidates = {"x", "lon", "longitude"}

        for data_array in dataset.data_vars.values():
            dims = [dim.lower() for dim in data_array.dims]

            if len(dims) < 3:
                continue

            if (
                any(dim in z_candidates for dim in dims)
                and any(dim in y_candidates for dim in dims)
                and any(dim in x_candidates for dim in dims)
            ):
                return True

        return False

    def handle_map_layer_changed(self, field_name):

        if self.grid_viewer is None or not field_name:
            return

        if field_name == self.grid_viewer.field_name:
            return

        self.grid_viewer.change_layer(field_name)

    def handle_map_height_changed(self, index):

        if self.grid_viewer is None:
            return

        self.grid_viewer.set_height_index(index)

    def refresh_map_overlay_controls(self, state=None):

        if self.grid_viewer is None:
            return

        display_state = self.grid_viewer.get_display_state()
        state = state or self.grid_viewer.get_view_state()

        field_names = list(self.grid_viewer.grid.data_vars)
        current_items = [
            self.map_layer_combo.itemText(index)
            for index in range(self.map_layer_combo.count())
        ]

        self.map_layer_combo.blockSignals(True)
        if current_items != field_names:
            self.map_layer_combo.clear()
            self.map_layer_combo.addItems(field_names)
        self.map_layer_combo.setCurrentText(state["field_name"])
        self.map_layer_combo.blockSignals(False)

        self.map_height_slider.blockSignals(True)
        self.map_height_slider.setMaximum(max(self.grid_viewer.nz - 1, 0))
        self.map_height_slider.setValue(int(state["height_index"]))
        self.map_height_slider.blockSignals(False)
        self.map_height_panel.show()

        self.map_height_value_label.setText(display_state["height_text"])
        self.map_height_level_label.setText(display_state["height_level_text"])

    def refresh_bottom_info_panel(self):

        if self.grid_viewer is None:
            return

        display_state = self.grid_viewer.get_display_state()
        self.info_height_label.setText(display_state["height_text"])
        self.info_height_level_label.setText(display_state["height_level_text"])
        self.info_overlay_status_label.setText(display_state["overlay_status_text"])
        self.info_front_label.setText(display_state["front_text"])
        self.info_side_label.setText(display_state["side_text"])
        self.info_pixel_label.setText(display_state["pixel_text"])
        self.info_hint_label.setText(display_state["hint_text"])

    def update_map_overlay_scale(self, overlay):

        if not overlay:
            return

        field_name = overlay.get("field_name", "Value")
        cmap_name = overlay.get("cmap_name", "turbo")
        vmin = float(overlay.get("vmin", 0.0))
        vmax = float(overlay.get("vmax", 1.0))
        stretch = overlay.get("stretch", "linear")
        gamma = float(overlay.get("gamma", 1.0))
        stretch_factor = float(overlay.get("stretch_factor", 1.0))
        stretch_values = overlay.get("stretch_values", [vmin, vmax])
        stretch_positions = overlay.get("stretch_positions", [0.0, 1.0])

        self.map_legend_title.setText(field_name)
        self.map_scale_widget.set_scale(
            cmap_name,
            vmin,
            vmax,
            stretch=stretch,
            gamma=gamma,
            stretch_factor=stretch_factor,
            stretch_values=stretch_values,
            stretch_positions=stretch_positions,
        )

    def update_plan_overlay(self, overlay):

        if not overlay:
            return

        dataset_path = overlay.get("dataset_path")

        if not dataset_path:
            return

        self.map_view.add_dataset(dataset_path)
        self.map_view.set_grid_plan_overlay(
            dataset_path,
            overlay.get("image_url") or overlay.get("image_path"),
            overlay["bounds"],
            opacity=overlay.get("opacity", 0.72),
            fit=(dataset_path == self.current_grid_path)
        )
        self.update_map_overlay_scale(overlay)

    def handle_map_point_hovered(self, latitude, longitude):

        if self.grid_viewer is None or self.selection_frozen:
            return

        self.grid_viewer.set_geo_selection(
            latitude,
            longitude
        )

    def handle_map_point_clicked(self, latitude, longitude):

        self.selection_frozen = True

        if self.grid_viewer is None:
            return

        self.grid_viewer.set_geo_selection(
            latitude,
            longitude
        )

    def handle_map_point_double_clicked(self, latitude, longitude):

        self.selection_frozen = False

        if self.grid_viewer is None:
            return

        self.grid_viewer.set_geo_selection(
            latitude,
            longitude
        )

    def update_plan_selection(self, selection):

        if not selection:
            return

        dataset_path = selection.get("dataset_path")

        if not dataset_path:
            return

        self.map_view.set_grid_selection(
            dataset_path,
            selection["bounds"],
            selection["latitude"],
            selection["longitude"],
            selection["label"],
            visible=True
        )

    def handle_side_view_state_changed(self, state):

        if self.front_viewer is None:
            return

        self.front_viewer.set_view_state(state)
        self.refresh_map_overlay_controls(state)
        self.refresh_bottom_info_panel()
