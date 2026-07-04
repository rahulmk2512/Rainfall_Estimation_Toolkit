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
    visibilityChanged = pyqtSignal(str, bool)
    layerOrderChanged = pyqtSignal()

    def __init__(self):

        super(DatasetPanel, self).__init__()
        self.setMinimumWidth(250)
        self.resize(300, 700)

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

        title = QLabel("Layers")

        layout.addWidget(title)

        self.tree = QTreeWidget()

        self.tree.setHeaderLabels(["Dataset"])

        self.tree.itemChanged.connect(
            self.item_visibility_changed
        )

        layout.addWidget(self.tree)

        # -----------------------
        # Buttons
        # -----------------------

        self.btnAdd = QPushButton("Add Dataset")

        self.btnRemove = QPushButton("Remove")

        self.btnUp = QPushButton("Move Up")

        self.btnDown = QPushButton("Move Down")

        layout.addWidget(self.btnAdd)

        layout.addWidget(self.btnRemove)

        layout.addWidget(self.btnUp)

        layout.addWidget(self.btnDown)

        layout.addStretch()

        self.setLayout(layout)

        # -----------------------
        # Signals
        # -----------------------

        self.btnAdd.clicked.connect(self.add_dataset)

        self.btnRemove.clicked.connect(self.remove_dataset)

        self.btnUp.clicked.connect(self.move_up)

        self.btnDown.clicked.connect(self.move_down)

    # -----------------------------------------
    # Add Dataset
    # -----------------------------------------
    def add_dataset(self):

        filename, _ = QFileDialog.getOpenFileName(

            self,

            "Open Dataset",

            "",

            "Supported Files (*.nc *.nc4 *.tif *.tiff *.png *.jpg)"

        )

        if not filename:

            return

        name = os.path.basename(filename)

        item = QTreeWidgetItem([name])

        item.setCheckState(0, Qt.Checked)

        item.setData(0, Qt.UserRole, filename)

        self.tree.addTopLevelItem(item)

        self.datasets.append(filename)

        self.datasetAdded.emit(filename)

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

    # -----------------------------------------
    # Visibility
    # -----------------------------------------
    def item_visibility_changed(self, item, column):

        visible = item.checkState(0) == Qt.Checked

        path = item.data(0, Qt.UserRole)

        self.visibilityChanged.emit(

            path,

            visible

        )

    # -----------------------------------------
    # Move Up
    # -----------------------------------------
    def move_up(self):

        item = self.tree.currentItem()

        if item is None:

            return

        row = self.tree.indexOfTopLevelItem(item)

        if row == 0:

            return

        self.tree.takeTopLevelItem(row)

        self.tree.insertTopLevelItem(

            row-1,

            item

        )

        self.tree.setCurrentItem(item)

        self.layerOrderChanged.emit()

    # -----------------------------------------
    # Move Down
    # -----------------------------------------
    def move_down(self):

        item = self.tree.currentItem()

        if item is None:

            return

        row = self.tree.indexOfTopLevelItem(item)

        if row == self.tree.topLevelItemCount()-1:

            return

        self.tree.takeTopLevelItem(row)

        self.tree.insertTopLevelItem(

            row+1,

            item

        )

        self.tree.setCurrentItem(item)

        self.layerOrderChanged.emit()

    # -----------------------------------------
    # Return Layer Order
    # -----------------------------------------
    def get_layers(self):

        layers = []

        for i in range(

            self.tree.topLevelItemCount()

        ):

            item = self.tree.topLevelItem(i)

            layers.append({

                "path": item.data(0, Qt.UserRole),

                "visible": item.checkState(0)==Qt.Checked

            })

        return layers