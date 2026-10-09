import base64
import io

import numpy as np

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from matplotlib import colormaps, colors
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class GridViewer(QWidget):

    planOverlayChanged = pyqtSignal(object)
    selectionChanged = pyqtSignal(object)
    viewStateChanged = pyqtSignal(object)

    def __init__(
        self,
        grid,
        dataset_path=None,
        parent=None,
        section_mode="both",
        show_controls=True,
        emit_map_signals=True,
        show_colorbar=True,
    ):
        super().__init__(parent)

        self.grid = grid
        self.dataset_path = dataset_path
        self.section_mode = section_mode
        self.show_controls = show_controls
        self.emit_map_signals = emit_map_signals
        self.show_colorbar = show_colorbar
        self.field_name = self.get_default_field()
        self.cmap_name = "turbo"
        self.colorbar = None
        self.height_index = None
        self.front_index = None
        self.side_index = None
        self._last_overlay_key = None
        self._syncing_state = False
        self.last_vmin = 0.0
        self.last_vmax = 1.0

        self._build_ui()
        self._load_grid()

    def get_default_field(self):

        preferred = [
            "DBZ",
            "reflectivity",
            "REF",
            "VEL",
            "ZDR",
            "RHOHV",
            "PHIDP",
            "WIDTH",
        ]

        for name in preferred:
            if name in self.grid.data_vars:
                return name

        variables = list(self.grid.data_vars)

        if not variables:
            raise RuntimeError("No data variables found in grid")

        return variables[0]

    def _build_ui(self):

        main_layout = QVBoxLayout(self)

        self.layer_combo = None
        self.slice_summary = QLabel("Use the map above as the plan view")

        if self.show_controls:
            controls = QHBoxLayout()
            controls.addWidget(QLabel("Layer:"))

            self.layer_combo = QComboBox()
            self.layer_combo.addItems(list(self.grid.data_vars))
            self.layer_combo.setCurrentText(self.field_name)
            self.layer_combo.currentTextChanged.connect(self.change_layer)
            controls.addWidget(self.layer_combo)
            controls.addStretch(1)

            controls.addWidget(self.slice_summary)
            main_layout.addLayout(controls)

        content_layout = QHBoxLayout()

        self.figure = Figure(figsize=(11, 7), constrained_layout=True)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        content_layout.addWidget(self.canvas, 1)

        self.height_slider = None
        self.height_label = QLabel("0.00 km")
        self.height_level_label = QLabel("Level 1")
        self.overlay_status_label = QLabel("Grid view ready")
        self.overlay_status_label.setWordWrap(True)
        self.front_label = QLabel("Front slice = -")
        self.side_label = QLabel("Side slice = -")
        self.pixel_label = QLabel("Pixel = -")
        self.click_hint = QLabel(
            "Move over the basemap above to update the side and front sections."
        )
        self.click_hint.setWordWrap(True)

        if self.show_controls:
            side_panel = QFrame()
            side_panel.setMinimumWidth(240)
            side_layout = QVBoxLayout(side_panel)
            side_layout.setSpacing(12)
            side_layout.addWidget(QLabel("Plan Height"))

            height_layout = QHBoxLayout()
            self.height_slider = QSlider(Qt.Vertical)
            self.height_slider.setMinimum(0)
            self.height_slider.setTickPosition(QSlider.TicksRight)
            self.height_slider.valueChanged.connect(self.update_height)
            height_layout.addWidget(self.height_slider, 1)

            info_layout = QVBoxLayout()
            info_layout.addWidget(self.height_label)
            info_layout.addWidget(self.height_level_label)
            info_layout.addWidget(self.overlay_status_label)
            info_layout.addWidget(self.front_label)
            info_layout.addWidget(self.side_label)
            info_layout.addWidget(self.pixel_label)
            info_layout.addWidget(self.click_hint)
            info_layout.addStretch(1)
            height_layout.addLayout(info_layout)

            side_layout.addLayout(height_layout, 1)
            content_layout.addWidget(side_panel)

        main_layout.addLayout(content_layout, 1)

    def _load_grid(self):

        self.data = self.grid[self.field_name]
        self._detect_dimensions()
        self._configure_state()
        self._create_axes()
        self.update_plots()

    def _detect_dimensions(self):

        dims = list(self.data.dims)

        z_candidates = ["z", "altitude", "height", "level", "vertical"]
        y_candidates = ["y", "lat", "latitude"]
        x_candidates = ["x", "lon", "longitude"]

        self.z_dim = next((d for d in dims if d.lower() in z_candidates), None)

        if self.z_dim is None:
            raise RuntimeError(
                f"Could not identify a vertical dimension for '{self.field_name}'."
            )

        self.y_dim = next(
            (d for d in dims if d.lower() in y_candidates and d != self.z_dim),
            None,
        )
        self.x_dim = next(
            (
                d for d in dims
                if d.lower() in x_candidates
                and d != self.z_dim
                and d != self.y_dim
            ),
            None,
        )

        remaining = [d for d in dims if d != self.z_dim]

        if self.y_dim is None and remaining:
            self.y_dim = remaining[0]

        if self.x_dim is None:
            remaining = [d for d in remaining if d != self.y_dim]
            if remaining:
                self.x_dim = remaining[0]

        if self.y_dim is None or self.x_dim is None:
            raise RuntimeError(
                f"'{self.field_name}' does not contain enough dimensions for a 3D grid."
            )

        self.nz = self.data.sizes[self.z_dim]
        self.ny = self.data.sizes[self.y_dim]
        self.nx = self.data.sizes[self.x_dim]

    def _configure_state(self):

        if self.height_slider is not None:
            self.height_slider.blockSignals(True)
            self.height_slider.setMaximum(max(self.nz - 1, 0))

        if self.height_index is None:
            self.height_index = self.nz // 2 if self.nz > 0 else 0
        else:
            self.height_index = min(self.height_index, max(self.nz - 1, 0))

        if self.height_slider is not None:
            self.height_slider.setValue(self.height_index)
            self.height_slider.blockSignals(False)

        if self.front_index is None:
            self.front_index = self.ny // 2 if self.ny > 0 else 0
        else:
            self.front_index = min(self.front_index, max(self.ny - 1, 0))

        if self.side_index is None:
            self.side_index = self.nx // 2 if self.nx > 0 else 0
        else:
            self.side_index = min(self.side_index, max(self.nx - 1, 0))

        self._update_labels()

    def _create_axes(self):

        self.figure.clear()
        self.figure.set_facecolor("#f8fafc")
        self.ax_side = None
        self.ax_front = None
        self.ax_colorbar = None
        self.ax_side_meta = None

        if self.section_mode == "side":
            if self.show_colorbar:
                grid_spec = self.figure.add_gridspec(
                    1,
                    2,
                    width_ratios=[1.0, 0.06],
                )
                self.ax_side = self.figure.add_subplot(grid_spec[0, 0])
                self.ax_colorbar = self.figure.add_subplot(grid_spec[0, 1])
            else:
                self.ax_side = self.figure.add_subplot(111)
            self.ax_side_meta = self.ax_side.twinx()
        elif self.section_mode == "front":
            self.ax_front = self.figure.add_subplot(111)
        else:
            if self.show_colorbar:
                grid_spec = self.figure.add_gridspec(
                    2,
                    2,
                    width_ratios=[1.0, 0.06],
                    height_ratios=[1.0, 1.0],
                )
                self.ax_side = self.figure.add_subplot(grid_spec[0, 0])
                self.ax_front = self.figure.add_subplot(grid_spec[1, 0])
                self.ax_colorbar = self.figure.add_subplot(grid_spec[:, 1])
            else:
                grid_spec = self.figure.add_gridspec(
                    2,
                    1,
                    height_ratios=[1.0, 1.0],
                )
                self.ax_side = self.figure.add_subplot(grid_spec[0, 0])
                self.ax_front = self.figure.add_subplot(grid_spec[1, 0])
            self.ax_side_meta = self.ax_side.twinx()

        self._style_axes()

    def _style_axes(self):

        for axis in self._iter_axes(include_colorbar=True):
            axis.set_facecolor("#ffffff")

        for axis in self._iter_axes():
            axis.tick_params(colors="#111827")
            axis.xaxis.label.set_color("#111827")
            axis.yaxis.label.set_color("#111827")
            axis.title.set_color("#111827")
            for spine in axis.spines.values():
                spine.set_color("#475569")

        if self.ax_side is not None:
            self.ax_side.yaxis.set_label_position("right")
            self.ax_side.yaxis.tick_right()
            self.ax_side.tick_params(
                axis="y",
                left=False,
                right=True,
            )
            self.ax_side.spines["left"].set_visible(False)
            self.ax_side.spines["right"].set_visible(True)

        if self.ax_side_meta is not None:
            self.ax_side_meta.set_facecolor("none")
            self.ax_side_meta.xaxis.set_visible(False)
            self.ax_side_meta.yaxis.set_label_position("left")
            self.ax_side_meta.yaxis.tick_left()
            self.ax_side_meta.tick_params(
                axis="y",
                colors="#111827",
                left=True,
                right=False,
                pad=4,
                labelrotation=90,
            )
            self.ax_side_meta.yaxis.label.set_color("#111827")
            self.ax_side_meta.spines["left"].set_position(("outward", 42))
            self.ax_side_meta.spines["left"].set_color("#475569")
            self.ax_side_meta.spines["left"].set_visible(True)
            self.ax_side_meta.spines["right"].set_visible(False)
            self.ax_side_meta.spines["top"].set_visible(False)
            self.ax_side_meta.spines["bottom"].set_visible(False)
            self.ax_side_meta.set_visible(False)

    def _iter_axes(self, include_colorbar=False):

        axes = []

        for axis in (self.ax_side, self.ax_front):
            if axis is not None:
                axes.append(axis)

        if include_colorbar and self.ax_colorbar is not None:
            axes.append(self.ax_colorbar)

        return axes

    def change_layer(self, field_name):

        if field_name not in self.grid.data_vars:
            return

        self.field_name = field_name
        self.data = self.grid[field_name]
        self._detect_dimensions()
        self._configure_state()
        self.refresh_view()

    def update_height(self, _index):

        self.height_index = self.height_slider.value()
        self._update_labels()
        self.update_plots()

    def set_height_index(self, index):

        index = min(max(int(index), 0), max(self.nz - 1, 0))

        if index == self.height_index:
            return

        self.height_index = index
        self._configure_state()
        self.refresh_view()

    def refresh_view(self):

        self._last_overlay_key = None
        self.update_plots()

    def get_view_state(self):

        return {
            "field_name": self.field_name,
            "height_index": int(self.height_index or 0),
            "front_index": int(self.front_index or 0),
            "side_index": int(self.side_index or 0),
        }

    def get_display_state(self):

        return {
            "field_name": self.field_name,
            "height_text": self.height_label.text(),
            "height_level_text": self.height_level_label.text(),
            "overlay_status_text": self.overlay_status_label.text(),
            "front_text": self.front_label.text(),
            "side_text": self.side_label.text(),
            "pixel_text": self.pixel_label.text(),
            "hint_text": self.click_hint.text(),
            "summary_text": self.slice_summary.text(),
            "vmin": float(self.last_vmin),
            "vmax": float(self.last_vmax),
            "cmap_name": self.cmap_name,
        }

    def set_view_state(self, state):

        if not state:
            return

        self._syncing_state = True

        try:
            field_name = state.get("field_name", self.field_name)

            if field_name in self.grid.data_vars and field_name != self.field_name:
                self.field_name = field_name
                self.data = self.grid[field_name]
                self._detect_dimensions()

                if self.layer_combo is not None:
                    self.layer_combo.blockSignals(True)
                    self.layer_combo.setCurrentText(field_name)
                    self.layer_combo.blockSignals(False)

            self.height_index = min(
                max(int(state.get("height_index", self.height_index or 0)), 0),
                max(self.nz - 1, 0),
            )
            self.front_index = min(
                max(int(state.get("front_index", self.front_index or 0)), 0),
                max(self.ny - 1, 0),
            )
            self.side_index = min(
                max(int(state.get("side_index", self.side_index or 0)), 0),
                max(self.nx - 1, 0),
            )
            self._configure_state()
            self.refresh_view()
        finally:
            self._syncing_state = False

    def set_geo_selection(self, latitude, longitude):

        lat_grid, lon_grid = self.get_geographic_grid()

        if lat_grid is None or lon_grid is None:
            self.overlay_status_label.setText("Map clicks need lat/lon coordinates in the grid")
            return

        distance = (
            np.square(lat_grid - float(latitude))
            + np.square(lon_grid - float(longitude))
        )
        if not np.isfinite(distance).any():
            self.overlay_status_label.setText("Map clicks need valid lat/lon coordinates in the grid")
            return
        flat_index = int(np.nanargmin(distance))
        new_front_index, new_side_index = np.unravel_index(
            flat_index,
            lat_grid.shape
        )

        if (
            new_front_index == self.front_index
            and new_side_index == self.side_index
        ):
            return

        self.front_index = int(new_front_index)
        self.side_index = int(new_side_index)
        self._update_labels()
        self.update_plots()

    def _update_labels(self):

        height_value = self.get_axis_value(self.z_dim, self.nz, self.height_index)
        selection = self.get_selection_details()
        front_value = selection["front_axis_value"]
        side_value = selection["side_axis_value"]

        self.height_label.setText(f"{height_value:.2f} km")
        self.height_level_label.setText(
            f"Level {self.height_index + 1} / {max(self.nz, 1)}"
        )
        self.front_label.setText(
            f"Front slice {selection['front_axis_label']} = {front_value:.3f}"
        )
        self.side_label.setText(
            f"Side slice {selection['side_axis_label']} = {side_value:.3f}"
        )
        if selection["has_geo"]:
            pixel_text = (
                f"Pixel ({self.front_index}, {self.side_index}) | "
                f"Lat {selection['latitude']:.3f} | "
                f"Lon {selection['longitude']:.3f}"
            )
        else:
            pixel_text = (
                f"Pixel ({self.front_index}, {self.side_index}) | "
                f"{selection['front_axis_label']} {front_value:.3f} | "
                f"{selection['side_axis_label']} {side_value:.3f}"
            )
        self.pixel_label.setText(pixel_text)
        self.slice_summary.setText(
            f"Plan @ {height_value:.2f} km | "
            f"{selection['front_axis_label']} = {front_value:.3f} | "
            f"{selection['side_axis_label']} = {side_value:.3f}"
        )

    def get_axis(self, dim_name, size):

        if dim_name in self.grid.coords:
            axis = np.asarray(self.grid[dim_name].values, dtype=float).reshape(-1)
        else:
            axis = np.arange(size, dtype=float)

        if axis.size != size:
            axis = np.arange(size, dtype=float)

        if axis.size == 0:
            return axis

        if dim_name == self.z_dim:
            if np.nanmax(np.abs(axis)) > 100:
                axis = axis / 1000.0
        elif np.nanmax(np.abs(axis)) > 1000:
            axis = axis / 1000.0

        return axis

    def get_axis_value(self, dim_name, size, index):

        axis = self.get_axis(dim_name, size)

        if axis.size == 0:
            return 0.0

        index = min(max(index or 0, 0), len(axis) - 1)
        return float(axis[index])

    def get_horizontal_label(self, dim_name):

        lowered = dim_name.lower()

        if lowered in {"lat", "latitude"}:
            return "Latitude"

        if lowered in {"lon", "longitude"}:
            return "Longitude"

        if lowered == "x":
            return "X"

        if lowered == "y":
            return "Y"

        return dim_name

    def get_x(self):

        return self.get_axis(self.x_dim, self.nx)

    def get_y(self):

        return self.get_axis(self.y_dim, self.ny)

    def get_z(self):

        return self.get_axis(self.z_dim, self.nz)

    def _find_coordinate(self, names):

        for name in names:
            if name in self.grid.coords:
                return self.grid.coords[name]
            if name in self.grid.data_vars:
                return self.grid[name]

        return None

    def _normalize_geographic_coordinate(self, coord, axis_size):

        if coord is None:
            return None

        values = np.asarray(coord.values, dtype=float)
        values = np.squeeze(values)

        if values.ndim == 1 and values.size == axis_size:
            return values

        if values.ndim == 2:
            if values.shape == (self.ny, self.nx):
                return values
            if values.shape == (self.nx, self.ny):
                return values.T

        return None

    def get_geographic_grid(self):

        lat_coord = self._find_coordinate(
            ("lat", "latitude", self.y_dim)
        )
        lon_coord = self._find_coordinate(
            ("lon", "longitude", self.x_dim)
        )

        lat_values = self._normalize_geographic_coordinate(
            lat_coord,
            self.ny,
        )
        lon_values = self._normalize_geographic_coordinate(
            lon_coord,
            self.nx,
        )

        if lat_values is None or lon_values is None:
            return None, None

        if lat_values.ndim == 1 and lon_values.ndim == 1:
            lon_grid, lat_grid = np.meshgrid(lon_values, lat_values)
            return lat_grid, lon_grid

        if lat_values.ndim == 2 and lon_values.ndim == 2:
            if lat_values.shape == lon_values.shape == (self.ny, self.nx):
                return lat_values, lon_values
            return None, None

        if lat_values.ndim == 2 and lon_values.ndim == 1:
            if lat_values.shape == (self.ny, self.nx) and lon_values.size == self.nx:
                lon_grid = np.broadcast_to(lon_values.reshape(1, -1), lat_values.shape)
                return lat_values, lon_grid
            return None, None

        if lat_values.ndim == 1 and lon_values.ndim == 2:
            if lon_values.shape == (self.ny, self.nx) and lat_values.size == self.ny:
                lat_grid = np.broadcast_to(lat_values.reshape(-1, 1), lon_values.shape)
                return lat_grid, lon_values
            return None, None

        return None, None

    def get_geographic_axes(self):

        lat_grid, lon_grid = self.get_geographic_grid()

        if lat_grid is None or lon_grid is None:
            return None, None

        lat_axis = np.nanmean(lat_grid, axis=1)
        lon_axis = np.nanmean(lon_grid, axis=0)

        return lat_axis, lon_axis

    def get_plan_axes(self):

        lat_axis, lon_axis = self.get_geographic_axes()

        if lat_axis is not None and lon_axis is not None:
            return lon_axis, lat_axis, "Longitude", "Latitude"

        return (
            self.get_x(),
            self.get_y(),
            self.get_horizontal_label(self.x_dim),
            self.get_horizontal_label(self.y_dim),
        )

    def get_selection_details(self):

        lat_grid, lon_grid = self.get_geographic_grid()
        plan_x, plan_y, plan_x_label, plan_y_label = self.get_plan_axes()
        z = self.get_z()

        front_index = min(max(self.front_index or 0, 0), self.ny - 1)
        side_index = min(max(self.side_index or 0, 0), self.nx - 1)
        height_index = min(max(self.height_index or 0, 0), self.nz - 1)

        latitude = (
            float(lat_grid[front_index, side_index])
            if lat_grid is not None
            else float(plan_y[front_index])
        )
        longitude = (
            float(lon_grid[front_index, side_index])
            if lon_grid is not None
            else float(plan_x[side_index])
        )

        return {
            "latitude": latitude,
            "longitude": longitude,
            "height": float(z[height_index]),
            "front_axis_value": float(plan_y[front_index]),
            "side_axis_value": float(plan_x[side_index]),
            "front_axis_label": plan_y_label,
            "side_axis_label": plan_x_label,
            "has_geo": lat_grid is not None and lon_grid is not None,
        }

    def _prepare_volume(self):

        data_array = self.data.squeeze(drop=True)

        for dim_name in list(data_array.dims):
            if dim_name not in {self.z_dim, self.y_dim, self.x_dim}:
                data_array = data_array.isel({dim_name: 0})

        dims = list(data_array.dims)
        values = np.asarray(data_array.values)

        if any(dim_name not in dims for dim_name in (self.z_dim, self.y_dim, self.x_dim)):
            raise RuntimeError("Selected layer is not aligned as a 3D grid.")

        if values.ndim != 3:
            raise RuntimeError("Selected variable is not a 3D grid.")

        return np.transpose(
            values,
            (
                dims.index(self.z_dim),
                dims.index(self.y_dim),
                dims.index(self.x_dim),
            ),
        )

    def _get_color_limits(self, data):

        finite = data[np.isfinite(data)]

        if finite.size == 0:
            return 0.0, 1.0

        if self.field_name.upper() == "DBZ":
            return 0.0, 70.0

        vmin = float(np.nanpercentile(finite, 2))
        vmax = float(np.nanpercentile(finite, 98))

        if vmin == vmax:
            vmax = vmin + 1.0

        return vmin, vmax

    def _extent(self, horizontal, vertical):

        return [
            float(horizontal[0]),
            float(horizontal[-1]),
            float(vertical[0]),
            float(vertical[-1]),
        ]

    def _build_overlay_image_url(self, plan, lat_grid, lon_grid, vmin, vmax):

        norm = colors.Normalize(vmin=vmin, vmax=vmax, clip=True)
        rgba = colormaps.get_cmap(self.cmap_name)(norm(np.nan_to_num(plan, nan=vmin)))
        rgba[..., 3] = np.where(np.isfinite(plan), 0.72, 0.0)

        if float(lat_grid[0, 0]) < float(lat_grid[-1, 0]):
            rgba = np.flipud(rgba)

        if float(lon_grid[0, 0]) > float(lon_grid[0, -1]):
            rgba = np.fliplr(rgba)

        image_buffer = io.BytesIO()
        image_buffer.seek(0)
        from matplotlib import image as mpimg

        mpimg.imsave(
            image_buffer,
            rgba,
            format="png",
        )
        encoded = base64.b64encode(image_buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"

    def _emit_plan_overlay(self, plan, vmin, vmax):

        lat_grid, lon_grid = self.get_geographic_grid()

        if not self.dataset_path:
            self.overlay_status_label.setText("Map overlay unavailable: dataset path is missing")
            return

        if lat_grid is None or lon_grid is None:
            self.overlay_status_label.setText(
                "Map overlay unavailable: lat/lon coordinates were not found in the grid"
            )
            return

        lat_min = float(np.nanmin(lat_grid))
        lat_max = float(np.nanmax(lat_grid))
        lon_min = float(np.nanmin(lon_grid))
        lon_max = float(np.nanmax(lon_grid))

        if not np.isfinite([lat_min, lat_max, lon_min, lon_max]).all():
            self.overlay_status_label.setText("Map overlay unavailable: invalid lat/lon bounds")
            return

        bounds = [
            [lat_min, lon_min],
            [lat_max, lon_max],
        ]

        self.overlay_status_label.setText("Plan view synced to the basemap")
        self.planOverlayChanged.emit(
            {
                "dataset_path": self.dataset_path,
                "field_name": self.field_name,
                "height_index": self.height_index,
                "vmin": float(vmin),
                "vmax": float(vmax),
                "cmap_name": self.cmap_name,
                "image_url": self._build_overlay_image_url(
                    plan,
                    lat_grid,
                    lon_grid,
                    vmin,
                    vmax,
                ),
                "bounds": bounds,
                "opacity": 0.72,
            }
        )

    def _emit_selection(self, data):

        if not self.dataset_path:
            return

        lat_grid, lon_grid = self.get_geographic_grid()

        if lat_grid is None or lon_grid is None:
            return

        selection = self.get_selection_details()
        value = float(
            data[
                min(max(self.height_index or 0, 0), data.shape[0] - 1),
                min(max(self.front_index or 0, 0), data.shape[1] - 1),
                min(max(self.side_index or 0, 0), data.shape[2] - 1),
            ]
        )
        bounds = [
            [float(np.nanmin(lat_grid)), float(np.nanmin(lon_grid))],
            [float(np.nanmax(lat_grid)), float(np.nanmax(lon_grid))],
        ]

        self.selectionChanged.emit(
            {
                "dataset_path": self.dataset_path,
                "bounds": bounds,
                "latitude": selection["latitude"],
                "longitude": selection["longitude"],
                "height": selection["height"],
                "value": value,
                "field_name": self.field_name,
                "pixel": [int(self.front_index), int(self.side_index)],
                "label": (
                    f"px ({int(self.front_index)}, {int(self.side_index)})"
                    f"<br>Lat {selection['latitude']:.3f}"
                    f"<br>Lon {selection['longitude']:.3f}"
                    f"<br>Height {selection['height']:.2f} km"
                    f"<br>{self.field_name} {value:.2f}"
                ),
            }
        )

    def update_plots(self):

        if not hasattr(self, "canvas"):
            return

        try:
            data = self._prepare_volume()

            z_index = min(self.height_index, data.shape[0] - 1)
            y_index = min(self.front_index, data.shape[1] - 1)
            x_index = min(self.side_index, data.shape[2] - 1)

            plan = data[z_index, :, :]
            side = data[:, :, x_index]
            front = data[:, y_index, :]

            plan_x, plan_y, plan_x_label, plan_y_label = self.get_plan_axes()
            z = self.get_z()

            x_value = float(plan_x[x_index])
            y_value = float(plan_y[y_index])
            z_value = float(z[z_index])

            vmin, vmax = self._get_color_limits(data)
            self.last_vmin = float(vmin)
            self.last_vmax = float(vmax)
            for axis in self._iter_axes(include_colorbar=True):
                axis.clear()
            if self.ax_side_meta is not None:
                self.ax_side_meta.clear()
            self._style_axes()

            side_image = None
            front_image = None

            if self.ax_side is not None:
                side_image = self.ax_side.imshow(
                    side.T,
                    origin="lower",
                    aspect="auto",
                    extent=self._extent(z, plan_y),
                    vmin=vmin,
                    vmax=vmax,
                    cmap=self.cmap_name,
                    interpolation="nearest",
                )
                self.ax_side.axvline(z_value, color="#111827", linestyle="--", linewidth=1.2)
                self.ax_side.axhline(y_value, color="#334155", linestyle=":", linewidth=1.5)
                self.ax_side.set_title("")
                self.ax_side.set_xlabel("Height (km)")
                self.ax_side.set_ylabel(plan_y_label)
                self.ax_side.text(
                    -0.22,
                    0.5,
                    f"Side View - {plan_x_label} = {x_value:.3f}",
                    rotation=90,
                    va="center",
                    ha="center",
                    color="#111827",
                    fontsize=10,
                    transform=self.ax_side.transAxes,
                    clip_on=False,
                )
                self.ax_side.invert_xaxis()
                if self.ax_side_meta is not None:
                    self.ax_side_meta.set_visible(False)

            if self.ax_front is not None:
                front_image = self.ax_front.imshow(
                    front,
                    origin="lower",
                    aspect="auto",
                    extent=self._extent(plan_x, z),
                    vmin=vmin,
                    vmax=vmax,
                    cmap=self.cmap_name,
                    interpolation="nearest",
                )
                self.ax_front.axhline(z_value, color="#111827", linestyle="--", linewidth=1.2)
                self.ax_front.axvline(x_value, color="#334155", linestyle=":", linewidth=1.5)
                self.ax_front.set_title(
                    f"Front View - {plan_y_label} = {y_value:.3f}"
                )
                self.ax_front.set_xlabel(plan_x_label)
                self.ax_front.set_ylabel("Height (km)")

            if self.ax_colorbar is not None:
                mappable = side_image or front_image
                self.ax_colorbar.clear()
                if mappable is not None:
                    self.colorbar = self.figure.colorbar(
                        mappable,
                        cax=self.ax_colorbar,
                    )
                    self.colorbar.set_label(self.field_name)
                    self.colorbar.ax.yaxis.label.set_color("#111827")
                    self.colorbar.ax.tick_params(colors="#111827")
                    for spine in self.colorbar.ax.spines.values():
                        spine.set_color("#475569")

            self.canvas.draw()
            overlay_key = (
                self.dataset_path,
                self.field_name,
                int(self.height_index or 0),
            )
            if self.emit_map_signals and overlay_key != self._last_overlay_key:
                self._emit_plan_overlay(plan, vmin, vmax)
                self._last_overlay_key = overlay_key
            if self.emit_map_signals:
                self._emit_selection(data)
            if not self._syncing_state:
                self.viewStateChanged.emit(self.get_view_state())

        except Exception as error:
            self.show_error(str(error))

    def show_error(self, message):

        self.colorbar = None

        self.overlay_status_label.setText(message)

        for axis in (
            getattr(self, "ax_front", None),
            getattr(self, "ax_side", None),
        ):
            if axis is not None:
                axis.clear()

        target_axis = self.ax_front or self.ax_side

        if target_axis is not None:
            target_axis.text(
                0.5,
                0.5,
                message,
                ha="center",
                va="center",
                transform=target_axis.transAxes,
            )

        self.canvas.draw()
