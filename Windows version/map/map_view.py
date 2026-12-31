import json
import os
import tempfile
from pathlib import Path

from PyQt5.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtWebEngineWidgets import QWebEnginePage, QWebEngineProfile
from PyQt5.QtWebEngineWidgets import QWebEngineSettings
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import QApplication, QVBoxLayout, QWidget


def create_map_profile(parent):
    """Use a named profile so startup does not depend on Qt's default profile."""
    root = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "RainfallEstimationToolkit" / "QtWebEngine"
    storage = root / "storage"
    cache = root / "cache"
    storage.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    profile = QWebEngineProfile("rainfall-map", parent)
    profile.setPersistentStoragePath(str(storage))
    profile.setCachePath(str(cache))
    return profile


class MapBridge(QObject):

    mapPointSelected = pyqtSignal(float, float)
    mapPointHovered = pyqtSignal(float, float)
    mapPointDoubleClicked = pyqtSignal(float, float)

    @pyqtSlot(float, float)
    def mapClicked(self, latitude, longitude):

        self.mapPointSelected.emit(latitude, longitude)

    @pyqtSlot(float, float)
    def mapMoved(self, latitude, longitude):

        self.mapPointHovered.emit(latitude, longitude)

    @pyqtSlot(float, float)
    def mapDoubleClicked(self, latitude, longitude):

        self.mapPointDoubleClicked.emit(latitude, longitude)


class MapView(QWidget):

    mapPointSelected = pyqtSignal(float, float)
    mapPointHovered = pyqtSignal(float, float)
    mapPointDoubleClicked = pyqtSignal(float, float)

    def __init__(self):

        super().__init__()

        self.layers = {}
        self.pending_js = []
        self.map_ready = False

        if QApplication.instance() is None:
            raise RuntimeError("The map view requires a running QApplication.")

        self.profile = create_map_profile(self)
        self.page = QWebEnginePage(self.profile, self)
        self.web = QWebEngineView()
        self.web.setPage(self.page)
        self.web.loadFinished.connect(self.on_map_loaded)
        settings = self.web.page().settings()
        settings.setAttribute(
            QWebEngineSettings.LocalContentCanAccessFileUrls,
            True
        )
        settings.setAttribute(
            QWebEngineSettings.LocalContentCanAccessRemoteUrls,
            True
        )

        self.bridge = MapBridge()
        self.bridge.mapPointSelected.connect(self.mapPointSelected.emit)
        self.bridge.mapPointHovered.connect(self.mapPointHovered.emit)
        self.bridge.mapPointDoubleClicked.connect(self.mapPointDoubleClicked.emit)

        self.channel = QWebChannel(self.web.page())
        self.channel.registerObject("codexBridge", self.bridge)
        self.web.page().setWebChannel(self.channel)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web)
        self.setLayout(layout)

        self.load_map()

    def load_map(self):

        html = os.path.join(
            os.path.dirname(__file__),
            "leaflet.html",
        )

        self.web.load(
            QUrl.fromLocalFile(
                os.path.abspath(html)
            )
        )

    def on_map_loaded(self, ok):

        self.map_ready = bool(ok)

        if not self.map_ready:
            return

        queued = list(self.pending_js)
        self.pending_js.clear()

        for code in queued:
            self.run_js(code)

    def run_js(self, code):

        if not self.map_ready:
            self.pending_js.append(code)
            return

        self.web.page().runJavaScript(code)

    def add_dataset(self, path):

        self.layers.setdefault(
            path,
            {
                "visible": True,
                "bounds": None,
                "fit_done": False,
            },
        )

    def add_layer(self, path):

        self.add_dataset(path)

    def remove_dataset(self, path):

        self.layers.pop(path, None)
        self.run_js(f"removeDatasetLayer({json.dumps(path)});")

    def clear_grid_selection(self):

        self.run_js("clearSelectionCrosshair();")

    def show_only_dataset(self, active_path):

        for path, layer in self.layers.items():
            visible = path == active_path
            layer["visible"] = visible
            self.run_js(
                f"setDatasetVisibility({json.dumps(path)}, "
                f"{'true' if visible else 'false'});"
            )

    def set_grid_plan_overlay(self, path, image_source, bounds, opacity=0.72, fit=False):

        layer = self.layers.setdefault(
            path,
            {
                "visible": True,
                "bounds": None,
                "fit_done": False,
            },
        )
        layer["bounds"] = bounds

        if isinstance(image_source, str) and image_source.startswith("data:image/"):
            image_url = image_source
        else:
            image_url = QUrl.fromLocalFile(
                os.path.abspath(image_source)
            ).toString()

        self.run_js(
            f"upsertImageOverlay("
            f"{json.dumps(path)}, "
            f"{json.dumps(image_url)}, "
            f"{json.dumps(bounds)}, "
            f"{float(opacity)}, "
            f"{'true' if layer['visible'] else 'false'}"
            f");"
        )

        if fit and not layer["fit_done"]:
            layer["fit_done"] = True
            self.fit_to_layer(path)

    def set_grid_selection(self, path, bounds, latitude, longitude, label, visible=True):

        self.run_js(
            f"setSelectionCrosshair("
            f"{json.dumps(path)}, "
            f"{json.dumps(bounds)}, "
            f"{float(latitude)}, "
            f"{float(longitude)}, "
            f"{json.dumps(label)}, "
            f"{'true' if visible else 'false'}"
            f");"
        )

    def fit_to_layer(self, path):

        self.run_js(f"fitToDatasetLayer({json.dumps(path)});")
