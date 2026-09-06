import numpy as np
import xarray as xr
from pathlib import Path
import os
import re
import tempfile
from netCDF4 import Dataset

def get_grid_extent(file_path):
    """
    Determine suitable height and length from the radar file.

    Returns
    -------
    height : float
        Vertical extent in km.

    length : float
        Maximum radar range in km.
    """
    raw = xr.open_dataset(file_path, decode_times=False)        # Maximum radar range (km)
    length = float(raw["range"].max()) / 1000.0
    
    # Estimate vertical extent
    if "elevation" in raw:
        max_elev = float(raw["elevation"].max())
        height = length * np.sin(np.deg2rad(max_elev))
    else:
        height = 15.0

    # Practical bounds
    height = min(20.0, max(5.0, height))

    return height, length




def fix_time_units(file_path):

    nc = Dataset(file_path, "r+")

    try:

        units = nc.variables["time"].units

        if units == "seconds since yyyy-mm-ddThh:mm:ssZ":

            filename = file_path.split("/")[-1].upper()

            match = re.search(
                r"_(\d{2})([A-Z]{3})(\d{4})_(\d{2})(\d{2})(\d{2})_",
                filename,
            )

            if not match:

                raise ValueError(
                    f"Cannot extract timestamp from filename: {filename}"
                )

            day, month_txt, year, hh, mm, ss = match.groups()

            months = {
                "JAN": "01",
                "FEB": "02",
                "MAR": "03",
                "APR": "04",
                "MAY": "05",
                "JUN": "06",
                "JUL": "07",
                "AUG": "08",
                "SEP": "09",
                "OCT": "10",
                "NOV": "11",
                "DEC": "12",
            }

            month = months[month_txt]

            new_units = (
                f"seconds since "
                f"{year}-{month}-{day} "
                f"{hh}:{mm}:{ss}"
            )

            nc.variables["time"].units = new_units

            print(f"✅ Time units fixed: {new_units}")

    finally:

        nc.close()

    return file_path





def create_grid(
    file_path,
    height=15,
    length=250,
    vert_res=0.5,
    horiz_res=1.0,
    save_file=False
):
    
    ds = xr.open_dataset(file_path)

    print(ds)
    print(ds.attrs)

    for v in ds.variables:
        try:
            print(v, ds[v].attrs)
        except:
            pass
        
    
    
    
    
    """
    Create a Cartesian grid using pyiwr.
    """
    try:
        from pyiwr.transform import sweeps2gridnc
    except Exception as exc:
        raise RuntimeError(
            "Could not import pyiwr.transform.sweeps2gridnc."
        ) from exc

    return sweeps2gridnc(
        file_path,
        height,
        length,
        vert_res=vert_res,
        horiz_res=horiz_res,
        save_file=save_file
    )