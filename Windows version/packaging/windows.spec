from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_all, copy_metadata

root = Path(SPECPATH).parent
sys.path.insert(0, str(root))
datas = [(str(root / "map" / "leaflet.html"), "map")]
datas += [(str(root / "core" / "web"), "core/web")]
for filename, destination in (
    ("LICENSE", "."),
    ("THIRD_PARTY_NOTICES.md", "."),
    ("licenses/ARM-PyART-LICENSE.txt", "licenses"),
    ("licenses/PYIWR-LICENSE.txt", "licenses"),
    ("pyiwr/LICENSE", "pyiwr"),
):
    path = root / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required license file missing: {path}")
    datas.append((str(path), destination))
for document in ("USER_GUIDE.md", "User_guide.pdf"):
    if (root / document).exists():
        datas.append((str(root / document), "."))

# Prefer an icon shipped with this tree; also support the repository's existing icon.
icon = next((path for path in (root / "icon.ico", root.parent / "Linux version" / "icon.ico") if path.exists()), None)
if icon:
    datas.append((str(icon), "."))

binaries = []
hiddenimports = ["PyQt5.QtWebEngineWidgets", "PyQt5.QtWebChannel", "h5netcdf", "netCDF4"]
# Radar readers and xarray engines include dynamic imports and package resources.
for package in ("pyart", "wradlib", "xradar", "xarray", "pyiwr"):
    package_data, package_binaries, package_imports = collect_all(package)
    datas += package_data
    binaries += package_binaries
    hiddenimports += package_imports
for distribution in ("xarray", "arm_pyart", "wradlib", "xradar", "h5netcdf", "netCDF4"):
    datas += copy_metadata(distribution)

a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["PySide2", "PySide6", "PyQt6"],
    hooksconfig={"matplotlib": {"backends": ["Qt5Agg", "Agg"]}},
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="RainfallEstimationToolkit",
    console=False,
    icon=str(icon) if icon else None,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="RainfallEstimationToolkit", upx=False)
