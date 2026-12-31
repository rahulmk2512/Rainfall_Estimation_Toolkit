# Rainfall Estimation Toolkit

A Python desktop application for processing weather radar data, estimating rainfall rate, and inspecting radar grids on an OpenStreetMap basemap. The interface uses PyQt5 and Qt WebEngine, with Matplotlib cross-sections and radar processing through the bundled `pyiwr` code, ARM Py-ART, and wradlib.

This repository contains separate **Linux version** and **Windows version** source trees, each with its own installation script. Processing instructions describe the current Linux implementation; the Windows source tree may differ.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Linux installation](#linux-installation)
- [Running from source](#running-from-source)
- [Application interface](#application-interface)
- [Processing workflow](#processing-workflow)
- [Input and output reference](#input-and-output-reference)
- [Scientific and implementation notes](#scientific-and-implementation-notes)
- [Updating and uninstalling](#updating-and-uninstalling)
- [Troubleshooting](#troubleshooting)
- [Developer reference](#developer-reference)
- [Additional documentation](#additional-documentation)

## Features

- Download configured MOSDAC radar datasets with file discovery, confirmation, progress reporting, and cancellation.
- Remove clutter from supported radar NetCDF files.
- Convert radar volumes into three-dimensional Cartesian NetCDF grids.
- Display a horizontal plan view over a basemap with linked side and front cross-sections.
- Change the plan-view height and displayed data field.
- Inspect pixel values and coordinates using a movable crosshair.
- Export CAPPI and PPI for a selected variable (such as DBZ, ZDR, or velocity), and rainfall-rate products as GeoTIFF.
- Add, select, and remove datasets through the Layers panel.
- Install a Linux application menu entry with the supplied icon.

## Requirements

### System

- A graphical desktop session is required for the GUI.
- The Linux installer targets Debian/Ubuntu systems with `apt-get`, `sudo`, and `/usr/bin/python3`.
- Python must support the packages listed in the selected source tree's `requirements.txt`. The Windows requirements pin the PyQt5 and PyQtWebEngine stack used to start the map view. Other packages remain unpinned, and the repository does not define a full tested Python-version matrix.
- The installer needs internet access for apt and pip downloads, and sufficient disk space for the scientific Python environment.
- Radar volumes and fine grids can require substantial RAM and disk space; no fixed minimum hardware specification has been established.

### Network access

The current code accesses MOSDAC for radar downloads, `unpkg.com` for Leaflet JavaScript/CSS, and OpenStreetMap tile servers for the basemap. A blank map can therefore result from blocked Leaflet downloads as well as unavailable map tiles. There is no bundled offline basemap or fully offline map viewer.

Processing local files does not itself require a MOSDAC login. Installation and map display have their separate network requirements.

### Python dependencies

| Purpose | Packages |
| --- | --- |
| Desktop interface and web map | `PyQt5`, `PyQtWebEngine` |
| Numerical processing and plots | `numpy`, `scipy`, `matplotlib` |
| NetCDF and array data | `xarray`, `netCDF4`, `h5netcdf`, `h5py` |
| Raster image I/O | `Pillow` |
| Downloads | `requests` |
| Radar processing | `arm_pyart`, `wradlib` |
| Geographic processing and maps | `pyproj`, `cartopy` |

The Python import name for `arm_pyart` is `pyart`. The `pyiwr/` package is included in each source tree and is not installed separately from pip.

## Linux installation

### Install

Open a terminal in the repository root, containing `Linux version/`, and run:

```bash
bash "Linux version/install.sh"
```

Run this as your normal desktop user, **without prefixing the command with sudo**. The script requests sudo for system package installation itself.

The script performs these steps:

1. Checks that the application source, requirements, and icons are present.
2. Updates apt metadata and installs Python venv support plus Qt/Chromium runtime libraries.
3. Creates a private Python virtual environment in the application installation directory.
4. Installs dependencies from `Linux version/requirements.txt` and runs `pip check`.
5. Copies the application code and assets into your user account.
6. Creates a command launcher and application menu entry with the icon.

It does not require an existing `.deb`, `build_deb.sh`, or activation of a Conda environment. It uses `/usr/bin/python3` to create its environment, even when launched from an activated environment.

The terminal shows a five-stage progress bar for system libraries, the virtual environment, Python packages, application files/launcher, and desktop integration. This counts completed stages, not estimated installation time. Detailed apt/pip output remains visible. Logs are saved under `${XDG_CACHE_HOME:-$HOME/.cache}/rainfall-estimation-toolkit/install-logs/`; the exact log path is printed on completion or failure after logging starts.

### Launch

Open **Rainfall Estimation Toolkit** from the applications menu, or run:

```bash
"$HOME/.local/bin/rainfall-estimation-toolkit"
```

If `~/.local/bin` is on your shell's `PATH`, the shorter command also works:

```bash
rainfall-estimation-toolkit
```

### Installation locations

| Component | Default location |
| --- | --- |
| Installed application | `~/.local/share/rainfall-estimation-toolkit/` |
| Private Python environment | `~/.local/share/rainfall-estimation-toolkit/venv/` |
| Command launcher | `~/.local/bin/rainfall-estimation-toolkit` |
| Desktop entry | `~/.local/share/applications/rainfall-estimation-toolkit.desktop` |
| Menu icon | `~/.local/share/icons/hicolor/256x256/apps/rainfall-estimation-toolkit.png` |
| Launcher-managed Matplotlib cache | `~/.cache/rainfall-estimation-toolkit/matplotlib/` |

`XDG_DATA_HOME` overrides the default `~/.local/share` base. `XDG_CACHE_HOME` overrides the default `~/.cache` base. The launcher remains in `~/.local/bin`.

### Installer options

```bash
bash "Linux version/install.sh" --help
bash "Linux version/install.sh" --skip-system-deps
```

Use `--skip-system-deps` only when the required system libraries and Python venv support are already installed. It skips apt, but still installs Python packages with pip and creates the launcher.

If `apt-get update` fails, for example because an unrelated third-party repository has a missing signing key, the installer reports the error and attempts dependency installation using existing APT lists. Signature verification remains enabled. If the required packages cannot be installed, the script stops before creating the Python environment. This fallback does not repair the failing repository.

The installer is not an offline installation bundle. If it fails, read the terminal output, resolve the reported problem, and rerun it. A failed run can leave a partially populated installation directory.

## Running from source

### Linux

For development, first ensure the system libraries used by `install.sh` are available. Then use a separate virtual environment in the Linux source directory:

```bash
cd "Linux version"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python main.py
```

An installed copy and a source checkout are separate. Editing the checkout does not change the copy launched from the applications menu until you rerun the installer.

### Windows

For distribution as a signed, self-contained `Setup.exe`, use the [Windows signed-release build process](<Windows version/packaging/SIGNED_RELEASE.md>). It signs bundled native dependencies as well as Setup and its uninstaller, without changing Windows security settings. A Windows build environment, trusted code-signing certificate, Windows SDK, and Inno Setup are required. No prebuilt signed Windows installer is included here; target-machine testing remains required.

For a built executable and shortcuts, extract the complete Windows source folder and double-click [install.bat](<Windows version/install.bat>). It runs [install.ps1](<Windows version/install.ps1>) to install build dependencies, create a PyInstaller executable, check it, install it for the current user, and launch it. It requires 64-bit Windows and internet access; it can install Python 3.12 using WinGet if no supported Python is found. See the [Windows installation guide](<Windows version/USER_GUIDE.md#windows-installation>) for locations, logs, updates, and removal instructions.

To run directly from source instead, these PowerShell commands create an isolated environment without requiring activation:

```powershell
cd "Windows version"
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
$env:MPLCONFIGDIR = Join-Path $env:LOCALAPPDATA "RainfallEstimationToolkit\matplotlib"
.\.venv\Scripts\python.exe main.py
```

The Windows entry point defaults its Matplotlib cache to Local AppData. The commands above are source-run instructions; `install.bat` builds the executable separately. A complete native Windows installation has not been verified on the Linux development machine. The bash installer is for Linux only.

## Application interface

The left toolbox contains **Download**, **Grid Conversion**, **Clutter Removal**, **Convert to Rain**, **PPI**, and **CAPPI**. The center contains the map and visualization panes. The right Layers panel lists datasets, and the bottom Log panel reports progress, output paths, and errors.

Both Linux and Windows Log panels include an operation status and progress bar. Downloads use reported byte totals for percentage progress (totals may be estimates); unknown totals and radar processing show an animated busy indicator. The bar reaches completion only after the operation succeeds. Failures and cancelled downloads stop the indicator and leave the details in the log. Processing controls are disabled while a processing worker is active to prevent overlapping operations.

### Grid views

Initially, the visualization area shows the main map. Loading a compatible 3D grid opens the linked cross-sections:

| View | Location | Content |
| --- | --- | --- |
| Plan | Main map | Horizontal grid slice at the selected height |
| Side | Right of the map | Vertical section at the selected longitude; height runs horizontally from higher values on the left to lower values on the right, with latitude vertically |
| Front | Below the map | Vertical section at the selected latitude; longitude is horizontal and height is vertical |

Geographic labels depend on usable coordinates in the input. The control panel beside the side view contains the field selector, height slider, and color scale. The slider changes the plan slice; it does not select the horizontal location of either vertical section.

### Crosshair controls

- Move the mouse over the plan view to move the crosshair and update the side/front sections.
- Left-click a point to freeze hover-driven selection and the linked sections at that point.
- Double-click the map to release the freeze and resume updates.
- Read pixel index, latitude, longitude, height, and field value beside the crosshair. The text background is transparent.

The freeze affects mouse selection; field and height controls can still change the display. The crosshair represents the intersection of the two vertical section planes.

### Layers

Use **Add Dataset** for gridded NetCDF or supported GeoTIFF files. Selecting an entry focuses that dataset and hides the other dataset overlays. **Remove** removes its entry and map layer; it does not delete the source file from disk.

A gridded file opens the three views. A supported 2D raster opens on the map with a color scale; the vertical section panes and height control are hidden. A raw radar NetCDF may be listed without a direct map rendering: grid it first or generate a PPI.

## Processing workflow

```text
Download or select a radar file
    -> Optional clutter removal
    -> Grid conversion
    -> CAPPI selected-variable or rainfall-rate GeoTIFF
    -> Inspect output in Layers

Radar file -> Select variable and sweep -> PPI GeoTIFF
```

Keep original radar files, working copies, and derived outputs in separate folders. Record the input file, selected height/sweep, resolution, and coefficients alongside each output.

### 1. Download radar data

1. Open **Download** and enter your MOSDAC username and password.
2. Enter the start and end dates in `YYYY-MM-DD` format.
3. Select a radar source and output folder.
4. Click **Run Download** to check available files.
5. Review the file count and estimated total size, then confirm the download.
6. Monitor the per-file and total progress indicators. Use the abort control to cancel.

The source choices currently configured in the application are:

| Source | Dataset ID in the code |
| --- | --- |
| TERLS | `RCTLS_L2B_STD` |
| SHAR | `RSHAR_L2B_STD` |
| CHERRAPUNJI | `RSCHR_L2B_STD` |

These are configured identifiers, not a guarantee of remote data availability for a date range. Local processing can also start from files you already have.

### 2. Remove clutter

1. Open **Clutter Removal**.
2. Browse to a supported radar NetCDF input and select an output folder.
3. Click **Run Clutter Removal**.
4. Use the logged output path as the input for subsequent processing.

The operation processes radar sweeps, masks classified clutter in reflectivity, and writes a NetCDF file with a `clutter_mask` field. In that mask, `1` indicates a clutter-filtered gate. The default filename ends in `_decluttered.nc`.

### 3. Convert to a 3D grid

1. Open **Grid Conversion** and choose a radar NetCDF input.
2. Set horizontal and vertical resolution in kilometers.
3. Select an output folder and click **Run**.
4. Wait for the saved grid path in the Log panel; the generated grid is added to Layers and opened.

| Parameter | Default | Current control |
| --- | --- | --- |
| Horizontal resolution | `1.0 km` | `0.1` to `100 km`, including sub-kilometer values |
| Vertical resolution | `0.5 km` | Enter a value greater than zero; the UI currently also permits zero |
| Grid extent | Automatic | Estimated from input range/elevation; vertical extent is bounded to `5` through `20 km` |

The default output is `<input_stem>_grid.nc`. Smaller spacing increases cell count and can increase memory use and processing time substantially.

The current time-unit repair opens the input file for writing and can modify placeholder time metadata in place. Use a writable working copy if the original must be preserved. The filename must retain its timestamp when that repair is needed.

### 4. Generate CAPPI

CAPPI means **Constant Altitude Plan Position Indicator**. This implementation extracts a horizontal slice of the selected variable from a gridded file.

1. Open **CAPPI** and browse to the generated grid NetCDF.
2. Select **Variable**, such as DBZ, ZDR, or velocity. Only suitable numeric 3D fields present in the file are listed.
3. Check the selected variable's available height range and enter the desired height in kilometers.
4. Browse to an output filename ending in `.tif` or `.tiff`.
5. Click **Run CAPPI**.

After successful input inspection, the height control is limited to the selected variable's minimum and maximum grid heights. Changing the variable updates these limits. The export chooses the **nearest available level**, rather than interpolating between levels. Check the Log panel for the actual exported height.

The output is a 2D GeoTIFF containing the selected variable's values. Its metadata records the variable name and units, which are displayed when reopened. It is added to Layers and opened automatically. Loading a grid also fills the CAPPI input field with that grid's path.

### 5. Convert reflectivity to rainfall rate

1. Open **Convert to Rain** and select a gridded NetCDF input.
2. Choose an output folder.
3. Set coefficients `a` and `b`, and the processing height in kilometers.
4. Click **Run Rain Conversion** and inspect the logged output path and selected height.

The implemented calculation is:

```text
Z = 10 ** (dBZ / 10)
R = (Z / a) ** (1 / b)
```

Here `R` is rainfall rate in mm/hr under the chosen Z-R relationship. Defaults are `a = 200`, `b = 1.6`, and height `2.0 km`. The nearest grid level is selected. Unlike CAPPI, the rain height control currently retains a generic `0` to `50 km` range.

The output is `<input_stem>_rain_<height>km.tif`, added to Layers. This is a rainfall-rate product, **not accumulated rainfall over a time interval**. Coefficients are configurable and should be chosen for the intended analysis.

### 6. Generate PPI

PPI means **Plan Position Indicator**. It uses a radar sweep, whereas CAPPI uses a constant-height grid slice.

1. Open **PPI** and browse to a supported `.dwr`, `.nc`, or `.nc4` radar file.
2. Wait for the variables and sweep list to load, then select **Variable** (for example, DBZ or ZDR).
3. Choose the sweep using its index and elevation angle.
4. Set horizontal output resolution and choose an output folder.
5. Click **Run PPI**.

The resolution control defaults to `0.5 km` and accepts `0.1` through `20 km`. A suggested resolution is displayed after radar inspection. The output is `<input_stem>_ppi_<variable>_sweep_<index>.tif` and is added to Layers. Its data come from the selected variable and elevation sweep; it is not a constant-altitude slice. Variable name and units are saved in the GeoTIFF metadata and shown when reopened.

## Input and output reference

| Operation | Input | Output |
| --- | --- | --- |
| Download | Credentials, date range, source | Remote radar files in selected folder |
| Clutter removal | Supported radar NetCDF | Corrected NetCDF with clutter mask |
| Grid conversion | Supported radar NetCDF | 3D NetCDF grid |
| CAPPI | 3D grid NetCDF | Single-band selected-variable GeoTIFF |
| Convert to Rain | Reflectivity grid NetCDF | Single-band rainfall-rate GeoTIFF |
| PPI | Supported raw radar/sweep file | Single-band selected-variable GeoTIFF |
| Add Dataset | `.nc`, `.nc4`, `.tif`, `.tiff` | Visualization; input is not converted by adding it |

CAPPI and PPI discover compatible numeric variables from the input file, rather than offering a fixed list. Reflectivity (`DBZ`, `reflectivity`, or `REF`) is preferred by default; otherwise the first compatible variable is selected. Rainfall conversion still requires reflectivity. The grid viewer can also display other data variables aligned with its grid dimensions.

Recognized dimension names include:

| Axis | Names |
| --- | --- |
| Vertical | `z`, `altitude`, `height`, `level`, `vertical` |
| North/south | `y`, `lat`, `latitude` |
| East/west | `x`, `lon`, `longitude` |

Geographic plotting/export expects usable latitude and longitude arrays, either one-dimensional axes or arrays matching the horizontal grid. A matching extension alone does not guarantee a file is compatible.

Grid and raster operations attempt fallback output directories inside the application directory in some permission-error cases: `generated_grids/`, `generated_cappi/`, `generated_rain/`, and `generated_ppi/`. Always use the output path reported in the log. Files in those fallback directories need to be backed up before removing the installation.

## Scientific and implementation notes

- The current CAPPI/rainfall routines select one volume when extra dimensions such as time are present; they do not batch-process a time series.
- Height conversion uses a magnitude heuristic: height axes with a maximum absolute value above `100` are divided by `1000`. It does not fully interpret coordinate unit attributes. Check the displayed range against your file's units.
- CAPPI preserves singleton spatial/vertical dimensions. Rainfall volume preparation still squeezes dimensions, so grids containing singleton axes may fail rainfall conversion.
- The GeoTIFF writers store floating-point values with WGS84 geographic tags derived from bounds. The color ramp is display styling, not baked into the scientific raster values.
- The current raster export assumes grid orientation and a regular geographic bounding rectangle. It does not perform general CRS reprojection or full curvilinear-grid georectification. Verify spatial alignment for external grids, descending coordinate axes, and non-geographic input.
- The built-in TIFF reader expects a simple 2D raster with pixel-scale and tie-point tags; it is not a general-purpose reader for every GeoTIFF encoding or CRS.
- Raster display may use a nonlinear color stretch. Use the numeric legend and raster values rather than assuming equal color distances mean equal numeric differences.
- In both versions, grid conversion, CAPPI, PPI, clutter removal, and rainfall calculation run in a worker thread, as do downloads. Metadata inspection and rendering still run on the UI thread and may pause the interface for large datasets. Wait for processing to finish, or abort an active download, before closing the application.
- The map and cross-sections are the integrated visualization workflow; auxiliary 3D code in the repository does not imply a separate complete 3D GUI workflow.

## Updating and uninstalling

### Update an installation

Close the app, update your source files, and rerun:

```bash
bash "Linux version/install.sh"
```

This refreshes the installed source and reinstalls/checks requirements in the existing private environment. It does not guarantee every existing dependency is upgraded, and it does not remove obsolete files from earlier installations.

### Remove the script-installed application

Close the app, then run the uninstaller from the repository root. Preview the removals first if desired:

```bash
bash "Linux version/uninstall.sh" --dry-run
bash "Linux version/uninstall.sh"
```

Run without sudo. The script removes the installed application code, private virtual environment, launcher, and menu icon. It preserves `generated_*` directories and other extra files at the top level of the installation directory, and reports their location. Outputs elsewhere, the source checkout, system packages, and earlier `.deb` installations are not removed. If you stored your own files inside application code directories or `venv/`, back them up first because those directories are removed.

Installer logs and the Matplotlib cache are kept unless you use `--remove-cache`:

```bash
bash "Linux version/uninstall.sh" --remove-cache
```

Use the same `XDG_DATA_HOME` and `XDG_CACHE_HOME` settings as during installation. Future installations also include the uninstaller in the application directory, so it can be run without the checkout:

```bash
bash "${XDG_DATA_HOME:-$HOME/.local/share}/rainfall-estimation-toolkit/uninstall.sh"
```

### Earlier Debian installations

The script installation is independent of earlier `.deb` installations under `/opt`. To inspect whether an old package is installed:

```bash
dpkg -s rainfall-estimation-toolkit
```

To remove that package if it is no longer wanted:

```bash
sudo dpkg -r rainfall-estimation-toolkit
```

An unresolved earlier package installation can block apt operations in `install.sh`. Inspect the actions proposed by `sudo apt --fix-broken install` when repairing package-manager state.

`packaging/build_deb.sh` is a separate, optional packaging helper and is not used by `install.sh`. Its current bundled build defaults to architecture `all` despite including compiled Python dependencies and does not enforce the matching Python ABI. A dependency-disabled build is not self-contained. Treat that helper as development packaging, not a verified portable distribution path.

## Troubleshooting

| Problem | Checks and next steps |
| --- | --- |
| Installer says to run without sudo | Run `bash "Linux version/install.sh"` as your normal desktop user. |
| Apt reports unmet dependencies | Inspect any earlier unpacked `.deb` installation; remove it if unwanted or repair apt state before rerunning the installer. |
| A third-party repository reports `NO_PUBKEY` | The installer can try existing APT lists without disabling signature checks. Repair that repository's signing-key configuration separately, or disable it through your system's Software Sources settings if it is no longer needed. |
| Pip cannot find/install a package | Read the failing package and Python version from the output. Windows pins the Qt packages; other requirements are unpinned, and wheel availability depends on Python and platform. |
| `No module named pyart` | The pip distribution is `arm_pyart`; install the full requirements in the environment used to launch the app. |
| Matplotlib, NumPy, or SciPy import errors | Use the private launcher/environment rather than mixing system, user-site, and Conda packages. |
| Qt cannot load the `xcb` plugin | Run the installer with system dependencies enabled and launch in a graphical desktop session. Inspect terminal output for the missing shared library. |
| Menu entry missing | Try the full launcher path, rerun the installer, and refresh the desktop session if the menu cache has not updated. |
| Icon missing | Keep `icon.ico` and `icon.png` in the Linux source directory and rerun the installer. |
| Blank map or missing tiles | Check access to Leaflet on `unpkg.com` and OpenStreetMap tile servers, as well as internet connectivity. |
| Windows app installs but closes at launch | Rebuild with the current Windows source so the installer self-test creates the map view. Inspect `%LOCALAPPDATA%\RainfallEstimationToolkit\logs\startup.log` and the latest `self-test-*.log`. The GUI retries once with software rendering if map startup crashes. |
| Grid listed but not visualized | Confirm a true 3D data variable and usable coordinates. A raw radar NetCDF must first be gridded or processed as PPI. |
| Crosshair stops following the mouse | Double-click the map to release the selection freeze. |
| Grid conversion reports permission denied | Use writable input/output locations. Time repair opens the input for writing, not just the output. |
| Invalid time units or timestamp extraction error | Preserve the radar filename timestamp required by the placeholder-time repair and inspect the file's time metadata. |
| CAPPI variables or height control disabled | Input metadata inspection failed or found no suitable fields; inspect the log, dimensions, and height coordinates before exporting. |
| CAPPI exports a nearby height | The current implementation selects the nearest grid level. The actual level is logged. |
| PPI sweep dropdown is empty | Check that the input is a supported radar sweep file rather than a Cartesian grid, and inspect the read error in the log. |
| GeoTIFF does not open | The reader supports a limited geographic single-band format; use an output produced by this app to check the display path. |
| No radar downloads found | Check source, credentials, date format/order, remote availability, and the log. |
| Slow gridding or cross-sections | Try coarser grid spacing and a smaller input. Fine grids increase memory and redraw costs. |

### Capture diagnostics

Launch from a terminal to capture errors that do not appear in the Log panel:

```bash
"$HOME/.local/bin/rainfall-estimation-toolkit" 2>&1 | tee rainfall-toolkit.log
```

Inspect installed dependencies:

```bash
APP_DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
"${APP_DATA_DIR}/rainfall-estimation-toolkit/venv/bin/python" --version
"${APP_DATA_DIR}/rainfall-estimation-toolkit/venv/bin/python" -m pip check
"${APP_DATA_DIR}/rainfall-estimation-toolkit/venv/bin/python" -m pip freeze
```

When reporting a problem, include the operating system, Python version, installation method, processing tool, parameters, input dimensions/field names, and full error text. Remove credentials or tokens from shared logs.

## Developer reference

### Repository structure

```text
README.md
Linux version/
    install.sh                 User installation, environment, and launcher
    uninstall.sh               User uninstallation with data preservation and dry run
    main.py                    Qt application entry point and window icon
    requirements.txt           External Python dependencies
    icon.ico                   Qt application icon
    icon.png                   Linux menu icon
    ui/
        main_window.py         Workflow integration and visualization layout
        left_panel.py          Processing forms and download workers
        grid_viewer.py         Grid slicing and Matplotlib cross-sections
        dataset_panel.py       Dataset selection and removal
        log_panel.py           UI log output
        processing_worker.py   Background processing and result/error signals
    map/
        map_view.py            Qt WebEngine and Python/JavaScript bridge
        leaflet.html           Basemap, raster overlays, and crosshair
    core/
        download.py, mdapi.py   Download planning and MOSDAC requests
        grid.py                Grid conversion and time metadata repair
        clutter.py             Clutter filtering
        cappi.py               Height slice export and range inspection
        fields.py              Shared field selection and filename helpers
        rainfall.py            Z-R calculation, GeoTIFF I/O, raster styling
        ppi.py                 Sweep inspection and PPI rasterization
        viewer3d.py, web/      Auxiliary visualization code/assets
    pyiwr/                     Bundled radar utilities and processing
    packaging/build_deb.sh     Optional development packaging helper
Windows version/
    main.py, requirements.txt
    install.bat, install.ps1    Build and install a Windows executable
    packaging/windows.spec    PyInstaller resources and dependency configuration
    core/, ui/, map/, pyiwr/
    USER_GUIDE.md
    User_guide.pdf
```

The two source trees are separate copies. A change to the Linux implementation is not automatically applied to Windows.

### Basic checks

From the repository root:

```bash
bash -n "Linux version/install.sh"
bash "Linux version/install.sh" --help
```

From a Linux source environment with dependencies installed:

```bash
cd "Linux version"
.venv/bin/python -m pip check
.venv/bin/python -m compileall -q main.py core ui map pyiwr
```

Compilation checks syntax only and creates `__pycache__` directories. A complete functional check should use a small representative radar file, verify grid creation, move/freeze/release the crosshair, export CAPPI/PPI/rainfall, and reopen the outputs to inspect numeric values and spatial alignment.

Run the variable-selection regression tests from the repository root, with the app dependencies installed:

```bash
RET_TEST_SOURCE="Linux version" python3 tests/test_product_variables.py -v
RET_TEST_SOURCE="Windows version" python3 tests/test_product_variables.py -v
```

These headless tests use synthetic grids and radar fixtures to check selectors, height limits, worker exports, values, and GeoTIFF labels in both source trees. They do not replace testing real radar files or running the application on Windows.

Dependency versions are not locked. For reproducible processing, record `pip freeze`, your Python version, the source revision, and the processing parameters used. Installer syntax/launcher checks do not establish that all radar operations work on every supported-looking dataset or operating system.

## Additional documentation

- [Linux installer](<Linux version/install.sh>)
- [Linux uninstaller](<Linux version/uninstall.sh>)
- [Linux dependency list](<Linux version/requirements.txt>)
- [Windows user guide](<Windows version/USER_GUIDE.md>)
- [Windows user guide PDF](<Windows version/User_guide.pdf>)

The Windows guide provides additional interface walkthroughs. Where its behavior differs from the current Linux source, use the Linux-specific instructions in this README.
