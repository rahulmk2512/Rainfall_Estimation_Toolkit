from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QFileDialog,
    QWidget,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)
import os


class DatasetPanel(QWidget):
    # -----------------------------------------
    # Signals
    # -----------------------------------------
    datasetAdded = pyqtSignal(str)
    datasetRemoved = pyqtSignal(str)
    datasetSelected = pyqtSignal(str)

    def __init__(self):

        super(DatasetPanel, self).__init__()
        self.setMinimumWidth(260)
        self.resize(280, 700)

        self.datasets = []

        self.initUI()
        
    # -----------------------------------------
    # UI
    # -----------------------------------------
    def initUI(self):

        self.setStyleSheet("""

        QWidget{
            background:#1e293b;
            border-left:1px solid #334155;
        }

        QLabel{
            color:white;
            font-size:16px;
            font-weight:bold;
        }

        QTreeWidget{

            background:#0f172a;

            color:white;

            border:1px solid #334155;

            border-radius:8px;

            font-size:13px;

        }

        QTreeWidget::header, QHeaderView::section{

            background:#1e293b;

            color:#e2e8f0;

            border:none;

            border-bottom:1px solid #334155;

            padding:8px;

            font-weight:bold;

        }

        QPushButton{

            background:#2563eb;

            color:white;

            padding:8px;

            border-radius:8px;

            font-weight:bold;

        }

        QPushButton:hover{

            background:#1d4ed8;

        }

        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("Layers")

        layout.addWidget(title)

        self.tree = QTreeWidget()

        self.tree.setHeaderLabels(["Dataset"])
        self.tree.currentItemChanged.connect(
            self.current_dataset_changed
        )

        layout.addWidget(self.tree, 1)

        button_row = QHBoxLayout()
        button_row.setSpacing(8)
        self.btnAdd = QPushButton("Add Dataset")
        self.btnRemove = QPushButton("Remove")
        button_row.addWidget(self.btnAdd, 1)
        button_row.addWidget(self.btnRemove)
        layout.addLayout(button_row)

        self.setLayout(layout)

        # -----------------------
        # Signals
        # -----------------------

        self.btnAdd.clicked.connect(self.add_dataset)

        self.btnRemove.clicked.connect(self.remove_dataset)

    # -----------------------------------------
    # Add Dataset
    # -----------------------------------------
    def add_dataset(self):

        filename, _ = QFileDialog.getOpenFileName(

            self,

            "Open Dataset",

            "",

            "Supported Files (*.nc *.nc4 *.tif *.tiff);;All Files (*)"

        )

        if not filename:

            return

        self.add_dataset_item(filename)

    def add_dataset_item(self, filename, emit_signal=True):

        existing_item = self.find_dataset_item(filename)

        if existing_item is not None:
            self.tree.setCurrentItem(existing_item)
            self.datasetSelected.emit(filename)
            return False

        name = os.path.basename(filename)

        item = QTreeWidgetItem([name])

        item.setData(0, Qt.UserRole, filename)

        self.tree.addTopLevelItem(item)
        self.tree.setCurrentItem(item)

        self.datasets.append(filename)

        if emit_signal:
            self.datasetAdded.emit(filename)

        return True

    # -----------------------------------------
    # Remove Dataset
    # -----------------------------------------
    def remove_dataset(self):

        item = self.tree.currentItem()

        if item is None:

            QMessageBox.information(

                self,

                "Dataset",

                "Select a dataset."

            )

            return

        path = item.data(0, Qt.UserRole)

        row = self.tree.indexOfTopLevelItem(item)

        self.tree.takeTopLevelItem(row)

        if path in self.datasets:

            self.datasets.remove(path)

        self.datasetRemoved.emit(path)

    def current_dataset_changed(self, current, _previous):
        if current is None:
            return

        path = current.data(0, Qt.UserRole)

        if path:
            self.datasetSelected.emit(path)

    def get_layers(self):

        layers = []

        for i in range(

            self.tree.topLevelItemCount()

        ):

            item = self.tree.topLevelItem(i)

            layers.append({

                "path": item.data(0, Qt.UserRole),

                "visible": True

            })

        return layers

    def find_dataset_item(self, filename):

        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)

            if item.data(0, Qt.UserRole) == filename:
                return item

        return None
