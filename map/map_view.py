import os

from PyQt5.QtCore import QUrl
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import QWidget, QVBoxLayout


class MapView(QWidget):

    def __init__(self):

        super().__init__()

        self.layers = {}

        self.web = QWebEngineView()

        layout = QVBoxLayout()

        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(self.web)

        self.setLayout(layout)

        self.load_map()

    # ---------------------------------------------------------
    # Load Leaflet Map
    # ---------------------------------------------------------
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

    # ---------------------------------------------------------
    # Execute JavaScript
    # ---------------------------------------------------------
    def run_js(self, code):

        self.web.page().runJavaScript(code)

    # ---------------------------------------------------------
    # Placeholder methods
    # (implemented in Part 2)
    # ---------------------------------------------------------
    def add_dataset(self, path):

        print("Add:", path)

    def remove_dataset(self, path):

        print("Remove:", path)

    def set_layer_visibility(self, path, visible):

        print("Visibility:", path, visible)

    def reorder_layers(self, layers):

        print("Reorder:", layers)