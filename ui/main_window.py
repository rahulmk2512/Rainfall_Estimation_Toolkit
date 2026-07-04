from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
import os

# UI modules
from ui.left_panel import LeftPanel
from ui.log_panel import LogPanel
from ui.dataset_panel import DatasetPanel
from map.map_view import MapView

from core.cappi import generate_cappi
from core.rainfall import marshall_palmer


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        
        self.apply_theme()
        self.setWindowTitle("Rainfall Estimation Toolkit")
        self.setGeometry(100, 50, 1400, 850)
        self.left_panel = LeftPanel(self)
        self.log_panel = LogPanel()
        self.xg = None  # store grid data

        self.initUI()

    # ================= UI =================
    def initUI(self):

        central = QWidget()
        main_layout = QVBoxLayout()

        title = QLabel("Rainfall Estimation Toolkit")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #00d4ff;
            padding: 10px;
        """)

        main_layout.addWidget(title)
        
        
        # -------- SPLITTERS (Resizable Layout) --------
        main_splitter = QSplitter(Qt.Vertical)

        top_splitter = QSplitter(Qt.Horizontal)

        # LEFT PANEL (TOOLS)
        self.left_panel.setStyleSheet("""
        background-color: rgba(18, 24, 41, 0.85);
        border-radius: 12px;
        """)

        # MAP VIEW
        self.map_view = MapView()

        self.dataset_panel = DatasetPanel()
        print("Dataset Panel Created")
        print(self.dataset_panel.sizeHint())
        # Dataset panel signals
        self.dataset_panel.datasetAdded.connect(
            self.add_dataset
        )

        self.dataset_panel.datasetRemoved.connect(
            self.remove_dataset
        )

        self.dataset_panel.visibilityChanged.connect(
            self.toggle_dataset
        )

        self.dataset_panel.layerOrderChanged.connect(
            self.reorder_datasets
        )

        top_splitter.addWidget(self.left_panel)
        top_splitter.addWidget(self.map_view)
        top_splitter.addWidget(self.dataset_panel)

        top_splitter.setStretchFactor(0, 1)
        top_splitter.setStretchFactor(1, 4)
        top_splitter.setStretchFactor(2, 1)

        # LOG PANEL
        self.log_panel.setStyleSheet("""
        background-color: rgba(5, 7, 15, 0.9);
        border-radius: 12px;
        padding: 5px;
        """)
  
        main_splitter.addWidget(top_splitter)
        main_splitter.addWidget(self.log_panel)

        main_splitter.setStretchFactor(0, 4)
        main_splitter.setStretchFactor(1, 1)

        main_layout.addWidget(main_splitter)

        central.setLayout(main_layout)
        self.setCentralWidget(central)

    # =========================================================
    # ---------------- TOOL FUNCTIONS ----------------
    # =========================================================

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
        

        try:
            from core.grid import create_grid, get_grid_extent, fix_time_units

            height, length = get_grid_extent(file)

            import gc
            gc.collect()            

            self.log_panel.log(
                f"🔄 Running 3D grid conversion "
                f"(height={height:.2f} km, length={length:.2f} km, "
                f"vert_res={vert_res}, horiz_res={horiz_res})..."
            )
            
            print("Opening original file")
            fixed_file = fix_time_units(str(file))

            print("Fixed file:", fixed_file)

            print("Calling sweeps2gridnc")
                        
            
            
            # Generate the grid
            self.xg = create_grid(
                fixed_file, height, length, vert_res, horiz_res)

            self.log_panel.log("✅ Grid created successfully")

            base_name = os.path.splitext(os.path.basename(file))[0]
            output_file = os.path.join(
                output_dir,
                f"{base_name}_grid.nc"
            )

            self.xg.to_netcdf(output_file)

            self.log_panel.log(
                f"✅ Grid created and saved to:\n{output_file}"
            )           
        except Exception as e:
            self.log_panel.log(
                f"❌ Grid error: {self.format_dependency_error(e)}"
            )

    # ---------------- CAPPI ----------------
    def left_panel_run_cappi(self):

        if self.xg is None:
            self.log_panel.log("❌ Run grid first")
            return

        try:
            self.log_panel.log("📡 Generating CAPPI...")

            dbz = generate_cappi(self.xg)

            self.display(dbz)

            self.log_panel.log("✅ CAPPI displayed")

        except Exception as e:
            self.log_panel.log(f"❌ CAPPI error: {e}")

    # ---------------- PPI ----------------
    def left_panel_run_ppi(self):

        file = QFileDialog.getOpenFileName(self, "Select NC File", "", "*.nc")[0]

        if not file:
            return

        try:
            import pyiwr

            self.log_panel.log("📡 Generating PPI...")

            radar = pyiwr.correctednc(file)
            dbz = radar['DBZ'][0]

            self.display(dbz)

            self.log_panel.log("✅ PPI displayed")

        except Exception as e:
            self.log_panel.log(f"❌ PPI error: {self.format_dependency_error(e)}")

    # ---------------- RAINFALL ----------------
    def left_panel_run_rain(self):

        if self.xg is None:
            self.log_panel.log("❌ Run grid first")
            return

        try:
            self.log_panel.log("🌧 Computing rainfall (Marshall-Palmer)...")

            dbz = generate_cappi(self.xg)
            rain = marshall_palmer(dbz)

            self.display(rain)

            self.log_panel.log("✅ Rainfall displayed")

        except Exception as e:
            self.log_panel.log(f"❌ Rainfall error: {e}")

    # ---------------- 3D ----------------
    def left_panel_run_3d(self):

        if self.xg is None:
            self.log_panel.log("❌ Run grid first")
            return

        try:
            from core.viewer3d import show_3d

            self.log_panel.log("🧊 Opening 3D visualization...")

            show_3d(self.xg['DBZ'].values[0])

            self.log_panel.log("✅ 3D view opened")

        except Exception as e:
            self.log_panel.log(f"❌ 3D error: {self.format_dependency_error(e)}")

   
    def add_dataset(self, filename):

        self.log_panel.log(
            f"📂 Added: {os.path.basename(filename)}"
        )

        self.map_view.add_dataset(filename)
    
    
    def remove_dataset(self, filename):

        self.log_panel.log(
            f"🗑 Removed: {os.path.basename(filename)}"
        )

        self.map_view.remove_dataset(filename)
   
    def toggle_dataset(self, filename, visible):

        self.map_view.set_layer_visibility(
            filename,
            visible
        )

    def reorder_datasets(self):

        layers = self.dataset_panel.get_layers()

        self.map_view.reorder_layers(layers)
   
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

        QToolBox {
        background-color: #111827;
        }

        QToolBox::tab {
            background: #1f2937;
            color: #f9fafb;
            padding: 20px;
            margin: 4px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 14px;
        }

        QToolBox::tab:selected {
            background: #374151;
            border-left: 4px solid #3b82f6;
        }
                color: #cbd5f5;
                font-size: 10px;
                font-weight: 500;
                margin-bottom: 2px;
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
            padding: 10px;
            margin: 3px;
            border-radius: 6px;
            font-weight: bold;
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
