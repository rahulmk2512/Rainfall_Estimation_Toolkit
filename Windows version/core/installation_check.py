"""Offline checks run by the installer before creating application shortcuts."""

from pathlib import Path
import tempfile


def check_map_view():
    print("Checking Qt WebEngine map view", flush=True)
    import sys
    from PyQt5.QtCore import QEventLoop, QTimer
    from PyQt5.QtWidgets import QApplication
    from core.qt_runtime import prepare_qt_application, webengine_process_path
    from map.map_view import MapView

    process = webengine_process_path()
    if process is None:
        raise RuntimeError("QtWebEngineProcess is missing from this installation.")
    print(f"QtWebEngineProcess: {process}", flush=True)

    print("Preparing Qt WebEngine", flush=True)
    prepare_qt_application()
    print("Creating QApplication", flush=True)
    app = QApplication.instance() or QApplication(sys.argv)
    print("Creating MapView", flush=True)
    view = MapView()
    view.resize(640, 480)
    print("Showing MapView", flush=True)
    view.show()

    if not view.map_ready:
        print("Waiting for map load", flush=True)
        loop = QEventLoop()
        view.web.loadFinished.connect(lambda _ok: loop.quit())
        QTimer.singleShot(30000, loop.quit)
        loop.exec_()

    ready = bool(view.map_ready)
    view.close()
    app.processEvents()
    if not ready:
        raise RuntimeError("The map view did not finish loading during the installation check.")
    print("Qt WebEngine map view loaded", flush=True)


def check_installation():
    print("Checking Qt and application imports", flush=True)
    from core.qt_runtime import prepare_qt_application
    prepare_qt_application()
    from ui.main_window import MainWindow
    from PyQt5.QtWebEngineWidgets import QWebEngineView

    check_map_view()

    print("Checking NetCDF/HDF5 libraries", flush=True)
    import netCDF4
    import h5netcdf

    print("Checking radar and projection libraries", flush=True)
    import cartopy.crs as ccrs
    import numpy as np
    import pyart
    import pyiwr
    import pyproj
    import wradlib
    import xarray as xr
    from core import cappi, clutter, grid, ppi, rainfall

    print("Checking bundled resources and NetCDF engines", flush=True)
    root = Path(__file__).resolve().parent.parent
    if not (root / "map" / "leaflet.html").is_file():
        raise RuntimeError("The bundled basemap HTML is missing.")
    if not {"netcdf4", "h5netcdf"}.issubset(xr.backends.list_engines()):
        raise RuntimeError("NetCDF backends were not bundled correctly.")
    print("Checking coordinate transformations", flush=True)
    pyproj.Transformer.from_crs(4326, 3857, always_xy=True).transform(76.0, 10.0)
    ccrs.PlateCarree()
    print("Checking NetCDF write/read round trip", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "check.nc"
        xr.Dataset({"value": ("x", np.array([1.0, 2.0]))}).to_netcdf(path, engine="netcdf4")
        with xr.open_dataset(path, engine="h5netcdf") as dataset:
            np.testing.assert_allclose(dataset["value"].values, [1.0, 2.0])
