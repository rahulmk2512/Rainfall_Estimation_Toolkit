import numpy as np
import xarray as xr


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

def create_grid(
    file_path,
    height=15,
    length=250,
    vert_res=0.5,
    horiz_res=1.0,
    save_file=False
):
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