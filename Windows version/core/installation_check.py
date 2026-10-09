"""Offline checks run by the installer before creating application shortcuts."""

from pathlib import Path
import tempfile


def check_installation():
    import cartopy.crs as ccrs
    import netCDF4
    import h5netcdf
    import numpy as np
    import pyart
    import pyiwr
    import pyproj
    import wradlib
    import xarray as xr
    from core import cappi, clutter, grid, ppi, rainfall
    from PyQt5.QtWebEngineWidgets import QWebEngineView

    root = Path(__file__).resolve().parent.parent
    if not (root / "map" / "leaflet.html").is_file():
        raise RuntimeError("The bundled basemap HTML is missing.")
    if not {"netcdf4", "h5netcdf"}.issubset(xr.backends.list_engines()):
        raise RuntimeError("NetCDF backends were not bundled correctly.")
    pyproj.Transformer.from_crs(4326, 3857, always_xy=True).transform(76.0, 10.0)
    ccrs.PlateCarree()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "check.nc"
        xr.Dataset({"value": ("x", np.array([1.0, 2.0]))}).to_netcdf(path, engine="netcdf4")
        with xr.open_dataset(path, engine="h5netcdf") as dataset:
            np.testing.assert_allclose(dataset["value"].values, [1.0, 2.0])
