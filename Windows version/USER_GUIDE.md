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


