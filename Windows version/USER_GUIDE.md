# Rainfall Estimation Toolkit

## User Guide

---

# 1. Introduction

Rainfall Estimation Toolkit is a desktop application designed for processing weather radar data and generating rainfall estimation products.

The application provides tools for:

* Downloading radar datasets
* Removing radar clutter
* Converting radar data into a gridded format
* Estimating rainfall from radar reflectivity
* Generating PPI products
* Generating CAPPI products
* Managing and visualizing datasets

The application supports radar processing workflows using NetCDF datasets and generates outputs such as NetCDF and GeoTIFF files.

---

# 2. Application Interface

## Windows Installation

For a single signed `Setup.exe` that bundles Python and dependencies, see the [signed-release build instructions](packaging/SIGNED_RELEASE.md). This is the distribution route for keeping Smart App Control enabled, subject to trusted signing and testing on the target Windows configuration. A Windows build machine and a trusted signing certificate are required; the repository does not contain a prebuilt signed installer.

The steps below describe the older **unsigned source-build installer**, which cannot resolve Smart App Control blocks by itself.

1. Extract the complete **Windows version** folder to a writable local folder. Do not run the installer inside a ZIP archive.
2. Connect to the internet and double-click **install.bat**. Run it as your normal user, not as administrator.
3. Wait for the seven installation stages to finish. The script installs dependencies from `requirements.txt`, builds a Windows executable, checks it, installs it, and creates Desktop and Start Menu shortcuts.
4. The application opens automatically. Future launches use the **Rainfall Estimation Toolkit** shortcut; the source folder and build environment are not needed to run the installed copy.

Use 64-bit Windows 10/11 with several GB of free space. The build uses 64-bit Python 3.12 or 3.11. If neither is found, the script attempts to install Python 3.12 for the current user using WinGet, accepting its source and package agreements. If WinGet is unavailable, install 64-bit Python 3.12 from [python.org](https://www.python.org/downloads/windows/) and rerun the script. Internet access is needed for dependency downloads; a first build can take several minutes or longer.

The installed executable is located at:

```text
%LOCALAPPDATA%\Programs\RainfallEstimationToolkit\releases\<build timestamp>\RainfallEstimationToolkit.exe
```

Keep the executable and its adjacent `_internal` folder together. This is a self-contained, folder-based PyInstaller application, not a single portable EXE or an MSI installer. Python is needed for building but not for running the installed bundle. The script installs only for the current user and does not change machine-wide execution policy or register file associations.

The installer uses `icon.ico` from the Windows source folder if present, otherwise the existing icon in the adjacent Linux source folder. If neither is available, it uses the default executable icon.

Installation progress appears in the terminal. Logs are saved under `%LOCALAPPDATA%\RainfallEstimationToolkit\logs\`: `install-<timestamp>.log` for installation, and `startup.log` for errors from the windowed executable. Errors stop installation rather than creating shortcuts to an unchecked executable. The offline self-test checks imports, creates the Qt WebEngine map view, and verifies map resources, projection data, and NetCDF reading/writing; it does not test online map tiles or real radar datasets.

The installer also runs this self-test in the build environment before packaging. Each check writes `self-test-<id>.log` with progress and tracebacks and `self-test-<id>.json` with its result in the same logs folder. Python errors are reported directly in the installation log instead of leaving a windowed error dialog waiting for dismissal. A native crash or hang still has a three-minute timeout; the check log identifies the last operation reached.

The map uses Qt WebEngine. Startup shares OpenGL contexts, locates the bundled `QtWebEngineProcess`, and disables the Chromium sandbox in the frozen Windows build so the map can start on machines with different graphics drivers. If the first GUI launch exits during map creation, the application retries once with software rendering. Rebuild and reinstall after pulling this source so the installed copy includes these startup checks.

If a log says **An Application Control policy has blocked this file**, Windows has prevented a dependency from loading. For example, blocking `_netCDF4` prevents radar libraries from importing even when `pip check` reports no broken requirements. Ask the PC administrator to inspect **Event Viewer > Applications and Services Logs > Microsoft > Windows > CodeIntegrity > Operational**, identify the exact blocked binary, and approve a trusted package/build under the applicable policy. See [Microsoft's App Control event documentation](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations). The installer does not disable or bypass security policies. After the dependency is approved, rerun `install.bat` to rebuild; do not reuse the previous incomplete bundle.

For installation without automatically launching the application, run from PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -NoLaunch
```

To update, close the application and run `install.bat` again. A new timestamped release is installed and the shortcuts are updated; older releases and generated files are retained. The `.windows-build` folder holds the build environment and intermediate files and can be deleted after a successful installation.

To remove the application, close it, back up generated files (including any `generated_*` folders inside old releases), delete its Desktop and Start Menu shortcuts, then remove `%LOCALAPPDATA%\Programs\RainfallEstimationToolkit`. Remove `%LOCALAPPDATA%\RainfallEstimationToolkit` separately if you also want to remove logs and caches. Python is shared software and is not automatically removed.

The Windows build must run on Windows, as explained in the [PyInstaller platform requirements](https://pyinstaller.org/en/stable/operating-mode.html). A script check on Linux is not verification of the installed Windows application.

The application interface consists of the following main components:

## Processing Toolbox

The Processing Toolbox provides access to the main processing modules:

* Download
* Grid Conversion
* Clutter Removal
* Convert to Rain
* PPI
* CAPPI

## Layers Panel

The Layers Panel displays datasets currently loaded in the application.

Users can:

* Add a dataset
* Select a dataset
* Remove a dataset
* View generated processing outputs

## Visualization and Map Area

The visualization area displays radar datasets and generated products.

The map area may use an online basemap for geographic visualization.

## Log Panel

The Log Panel displays:

* Processing progress
* Success messages
* Warnings
* Error messages

If an operation fails, check the Log Panel for details.

---

# 3. Internet Connection for Basemap Loading

> **Important:** An active internet connection is required whenever the application needs to load or display an online basemap.

Before using map visualization features that require a basemap:

1. Connect the computer to the internet.
2. Confirm that the internet connection is working.
3. Open or refresh the map visualization.

If the basemap does not appear:

* Check the internet connection.
* Confirm that the network allows access to online map services.
* Refresh or reopen the map.

Radar processing operations using locally available files may continue to work without an internet connection. However, **online basemap loading requires an active internet connection**.

---

# 4. Recommended Processing Workflow

A typical workflow is:

```text
Download Radar Data
        ↓
Clutter Removal (Optional)
        ↓
Grid Conversion
        ↓
Rainfall Estimation / CAPPI Generation
        ↓
Visualization and Analysis
```

PPI generation can be performed directly from a supported radar file.

---

# 5. Downloading Radar Data

The Download module allows users to download supported radar datasets.

## Required Information

* Username
* Password
* Start Date
* End Date
* Radar Source
* Output Folder

## Supported Sources

Depending on the configured application:

* TERLS
* SHAR
* CHERRAPUNJI

## Procedure

1. Open the **Download** tab.
2. Enter your username.
3. Enter your password.
4. Enter the Start Date using:

```text
YYYY-MM-DD
```

5. Enter the End Date using:

```text
YYYY-MM-DD
```

6. Select the radar source.
7. Select the output folder.
8. Click **Run Download**.
9. Review the file availability information.
10. Confirm the download.

The application displays download progress and status information.

---

# 6. Clutter Removal

Clutter Removal is used to reduce unwanted non-meteorological radar echoes.

## Procedure

1. Open **Clutter Removal**.
2. Select the input radar file.
3. Select an output folder.
4. Click **Run Clutter Removal**.
5. Monitor the Log Panel.
6. Wait for the processing completion message.

The clutter-corrected output can be used for further radar processing.

---

# 7. Grid Conversion

Grid Conversion transforms radar data into a three-dimensional gridded dataset.

## Required Inputs

* Input Radar File
* Horizontal Resolution
* Vertical Resolution
* Output Folder

## Procedure

1. Select the radar input file.
2. Enter the horizontal grid resolution.
3. Enter the vertical grid resolution.
4. Select an output folder.
5. Click **Run**.
6. Wait for processing to complete.

The generated grid is saved as a NetCDF dataset.

> Smaller grid spacing can provide more detailed output but may increase processing time and storage requirements.

---

# 8. Rainfall Estimation

The **Convert to Rain** module estimates rainfall rate from gridded radar reflectivity data.

The application uses a Z-R relationship.

## Required Inputs

* Input Gridded NetCDF File
* Output Folder
* Z-R Coefficient `a`
* Z-R Coefficient `b`
* Processing Height

## Default Values

```text
a = 200
b = 1.6
Height = 2.0 km
```

## Procedure

1. Select a gridded NetCDF dataset.
2. Select the output folder.
3. Review or modify the Z-R coefficients.
4. Select the processing height.
5. Click **Run Rain Conversion**.
6. Wait for processing to complete.

The rainfall estimation product is saved as a GeoTIFF file.

---

# 9. PPI Generation

PPI stands for **Plan Position Indicator**.

The PPI module generates a horizontal radar product from a selected radar sweep.

## Required Inputs

* Input Radar File
* Variable (available fields such as DBZ, ZDR, or velocity)
* Output Folder
* Horizontal Resolution
* Sweep Number

## Procedure

1. Open the **PPI** module.
2. Select the radar file.
3. Wait for the application to inspect available variables and sweeps.
4. Select the required variable and sweep number.
5. Select or adjust the horizontal resolution.
6. Select the output folder.
7. Click **Run PPI**.

The generated PPI is saved as `<input_stem>_ppi_<variable>_sweep_<index>.tif` and opened automatically. It contains the selected variable's values; its name and units are recorded in the GeoTIFF and displayed when reopened.

---

# 10. CAPPI Generation

CAPPI stands for **Constant Altitude Plan Position Indicator**.

It generates a horizontal radar product at a selected constant altitude.

## Required Inputs

* Input Gridded NetCDF File
* Variable (a numeric 3D field present in the grid)
* Processing Height
* Output GeoTIFF File

## Procedure

1. Select the gridded NetCDF input.
2. Wait for the application to inspect the input, then select the required variable.
3. Select a processing height within that variable's available range. Changing the variable updates the height limits.
4. Select the output GeoTIFF filename and location.
5. Click **Run CAPPI**.

The resulting CAPPI product is saved as a GeoTIFF and opened automatically. It contains the selected variable at the nearest available height level. The variable name and units are saved in the file and displayed when reopened. Both PPI and CAPPI prefer reflectivity by default when available, but can export other compatible fields without reflectivity being present.

---

# 11. Managing Layers and Datasets

The Layers Panel allows users to manage datasets loaded into the application.

## Add Dataset

1. Click **Add Dataset**.
2. Select a supported dataset.
3. The dataset is added to the Layers Panel.

## Remove Dataset

1. Select the dataset.
2. Click **Remove**.

Generated datasets may also be automatically added after successful processing.

---

# 12. Supported File Formats

## Input Formats

Common supported input formats include:

```text
.nc
.nc4
```

Supported radar datasets may also use application-specific radar file formats.

## Output Formats

| Product             | Format  |
| ------------------- | ------- |
| Gridded Radar Data  | NetCDF  |
| Rainfall Estimation | GeoTIFF |
| PPI                 | GeoTIFF |
| CAPPI               | GeoTIFF |

Common GeoTIFF extensions:

```text
.tif
.tiff
```

---

# 13. Understanding the Log Panel

The Log Panel includes a status label and progress bar above the messages.

* Downloads show percentage progress when a byte total is available. The total may be an estimate; 100% is shown only after successful completion.
* Grid conversion, clutter removal, CAPPI, PPI, rainfall conversion, and downloads with unknown totals show an animated busy indicator.
* Successful operations show **Complete**. Failed or cancelled operations stop the bar and retain details in the log.
* Processing runs in a background thread so the interface can update. Processing controls are temporarily disabled to prevent overlapping jobs.
* Wait for processing to finish before closing the application. For downloads, use the abort control and wait for cancellation to finish.

The Log Panel provides important information about application operations.

It may display:

* Processing progress
* Download progress
* Output file locations
* Validation messages
* Warnings
* Error messages

When troubleshooting an issue, always check the Log Panel.

When reporting a problem, include:

1. The processing module used.
2. The input file type.
3. The error message displayed in the Log Panel.

---

# 14. Troubleshooting

## Download Does Not Start

Check:

* Username
* Password
* Date format
* Date range
* Output folder permissions

Date format must be:

```text
YYYY-MM-DD
```

---

## No Files Found

The selected source and date range may not contain available radar data.

Try:

* Checking the selected source.
* Checking the date range.
* Using another valid date range.

---

## PPI Sweep List Is Empty

Confirm that:

* The selected radar file is supported.
* The radar file contains readable sweeps.
* The input file is not corrupted.

---

## CAPPI Cannot Be Generated

Ensure that the selected height is within the available height range of the gridded dataset.

---

## Rainfall Conversion Fails

Confirm that:

* The input is a valid gridded NetCDF dataset.
* Reflectivity data is available.
* Geographic coordinates are available.
* The output folder is writable.

---

## Basemap Does Not Load

Check:

* Internet connectivity.
* Network restrictions.
* Firewall settings.
* Availability of the online basemap service.

An active internet connection is required for online basemap loading.

---

# 15. Best Practices

* Keep raw data and processed data in separate folders.
* Use descriptive filenames.
* Record processing parameters.
* Record grid resolutions.
* Record Z-R coefficients.
* Record processing height.
* Inspect generated datasets before scientific analysis.
* Keep Log Panel messages for reproducibility.
* Maintain an active internet connection when online basemaps are required.

---

# 16. Quick Reference

## Download

```text
Credentials
→ Date Range
→ Radar Source
→ Output Folder
→ Run Download
```

## Clutter Removal

```text
Radar File
→ Output Folder
→ Run Clutter Removal
```

## Grid Conversion

```text
Radar File
→ Horizontal Resolution
→ Vertical Resolution
→ Output Folder
→ Run
```

## Rainfall Estimation

```text
Gridded NetCDF
→ Output Folder
→ Z-R Coefficients
→ Processing Height
→ Run Rain Conversion
```

## PPI

```text
Radar File
→ Sweep
→ Resolution
→ Output Folder
→ Run PPI
```

## CAPPI

```text
Gridded NetCDF
→ Processing Height
→ Output GeoTIFF
→ Run CAPPI
```

---

# 17. Support

When reporting an issue, please provide:

* Operating system
* Application version
* Processing module used
* Input file type
* Steps performed
* Error message from the Log Panel

## Documentation

📥 **Download User Manual (PDF)**

[📥 Download User Manual (PDF)](User_guide.pdf)
