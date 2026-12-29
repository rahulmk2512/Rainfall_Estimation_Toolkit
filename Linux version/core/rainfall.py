import base64
import io
import json
import os

import numpy as np
import xarray as xr
from PIL import Image
from PIL import TiffImagePlugin

from matplotlib import cm, colors


DBZ_FIELD_CANDIDATES = ("DBZ", "reflectivity", "REF")
Z_DIM_CANDIDATES = {"z", "altitude", "height", "level", "vertical"}
Y_DIM_CANDIDATES = {"y", "lat", "latitude"}
X_DIM_CANDIDATES = {"x", "lon", "longitude"}


def _scaled_ratio(
    data,
    vmin,
    vmax,
    stretch="linear",
    gamma=1.0,
    stretch_factor=1.0,
    stretch_values=None,
    stretch_positions=None,
):

    span = float(vmax) - float(vmin)

    if span <= 0:
        return np.zeros_like(np.asarray(data, dtype=float))

    ratio = (np.asarray(data, dtype=float) - float(vmin)) / span
    ratio = np.clip(ratio, 0.0, 1.0)

    if stretch == "power" and float(gamma) > 0.0:
        return ratio ** float(gamma)

    if stretch == "log1p" and float(stretch_factor) > 0.0:
        return np.log1p(float(stretch_factor) * ratio) / np.log1p(float(stretch_factor))

    if (
        stretch == "quantile"
        and stretch_values is not None
        and stretch_positions is not None
    ):
        return np.interp(
            np.asarray(data, dtype=float),
            np.asarray(stretch_values, dtype=float),
            np.asarray(stretch_positions, dtype=float),
            left=0.0,
            right=1.0,
        )

    return ratio


def marshall_palmer(dbz, a=200.0, b=1.6):

    if float(a) == 0.0:
        raise ValueError("Coefficient 'a' must be non-zero.")

    if float(b) == 0.0:
        raise ValueError("Coefficient 'b' must be non-zero.")

    z_linear = 10.0 ** (np.asarray(dbz, dtype=float) / 10.0)
    return np.power(z_linear / float(a), 1.0 / float(b))


def convective(dbz):

    z_linear = 10.0 ** (np.asarray(dbz, dtype=float) / 10.0)
    return (z_linear / 300.0) ** (1 / 1.4)


def load_grid_dataset(filename):

    errors = []

    for engine in ("h5netcdf", None, "netcdf4", "scipy"):
        try:
            kwargs = {} if engine is None else {"engine": engine}
            return xr.load_dataset(filename, **kwargs)
        except Exception as error:
            errors.append((engine or "default", error))

    engine_messages = ", ".join(
        f"{name}: {error}"
        for name, error in errors
    )
    raise OSError(engine_messages)


def get_dbz_field_name(dataset):

    for name in DBZ_FIELD_CANDIDATES:
        if name in dataset.data_vars:
            return name

    raise KeyError(
        "No reflectivity field found. Expected one of: "
        + ", ".join(DBZ_FIELD_CANDIDATES)
    )


def detect_grid_dimensions(data_array):

    dims = list(data_array.dims)
    z_dim = next((dim for dim in dims if dim.lower() in Z_DIM_CANDIDATES), None)

    if z_dim is None:
        raise ValueError("Could not identify the vertical dimension in the grid.")

    y_dim = next(
        (dim for dim in dims if dim.lower() in Y_DIM_CANDIDATES and dim != z_dim),
        None,
    )
    x_dim = next(
        (
            dim for dim in dims
            if dim.lower() in X_DIM_CANDIDATES
            and dim != z_dim
            and dim != y_dim
        ),
        None,
    )

    remaining = [dim for dim in dims if dim != z_dim]

    if y_dim is None and remaining:
        y_dim = remaining[0]

    if x_dim is None:
        remaining = [dim for dim in remaining if dim != y_dim]
        if remaining:
            x_dim = remaining[0]

    if y_dim is None or x_dim is None:
        raise ValueError("The selected DBZ field is not aligned as a 3D grid.")

    return z_dim, y_dim, x_dim


def prepare_dbz_volume(dataset):

    field_name = get_dbz_field_name(dataset)
    data_array = dataset[field_name].squeeze(drop=True)
    z_dim, y_dim, x_dim = detect_grid_dimensions(data_array)

    for dim_name in list(data_array.dims):
        if dim_name not in {z_dim, y_dim, x_dim}:
            data_array = data_array.isel({dim_name: 0})

    dims = list(data_array.dims)
    values = np.asarray(data_array.values, dtype=float)

    if values.ndim != 3:
        raise ValueError("The selected DBZ field is not a 3D volume.")

    volume = np.transpose(
        values,
        (
            dims.index(z_dim),
            dims.index(y_dim),
            dims.index(x_dim),
        ),
    )

    return field_name, z_dim, y_dim, x_dim, volume


def get_axis(dataset, dim_name, size):

    if dim_name in dataset.coords:
        axis = np.asarray(dataset[dim_name].values, dtype=float).reshape(-1)
    else:
        axis = np.arange(size, dtype=float)

    if axis.size != size:
        axis = np.arange(size, dtype=float)

    if axis.size and np.nanmax(np.abs(axis)) > 100:
        axis = axis / 1000.0

    return axis


def select_dbz_slice(dataset, height_km):

    field_name, z_dim, y_dim, x_dim, volume = prepare_dbz_volume(dataset)
    z_axis = get_axis(dataset, z_dim, volume.shape[0])

    if z_axis.size == 0:
        raise ValueError("The grid does not contain a valid height axis.")

    height_index = int(np.nanargmin(np.abs(z_axis - float(height_km))))
    dbz_slice = volume[height_index]

    return {
        "field_name": field_name,
        "z_dim": z_dim,
        "y_dim": y_dim,
        "x_dim": x_dim,
        "height_index": height_index,
        "height_km": float(z_axis[height_index]),
        "dbz": dbz_slice,
    }


def _normalize_coordinate_array(dataset, names, axis_size, y_dim, x_dim):

    for name in names:
        if name in dataset.coords:
            coord = dataset.coords[name]
        elif name in dataset.data_vars:
            coord = dataset[name]
        else:
            continue

        values = np.asarray(coord.values, dtype=float)
        values = np.squeeze(values)

        if values.ndim == 1 and values.size == axis_size:
            return values

        if values.ndim == 2:
            if values.shape == (dataset.sizes[y_dim], dataset.sizes[x_dim]):
                return values
            if values.shape == (dataset.sizes[x_dim], dataset.sizes[y_dim]):
                return values.T

    return None


def get_geographic_grid(dataset, y_dim, x_dim):

    lat_values = _normalize_coordinate_array(
        dataset,
        ("lat", "latitude", y_dim),
        dataset.sizes[y_dim],
        y_dim,
        x_dim,
    )
    lon_values = _normalize_coordinate_array(
        dataset,
        ("lon", "longitude", x_dim),
        dataset.sizes[x_dim],
        y_dim,
        x_dim,
    )

    if lat_values is None or lon_values is None:
        return None, None

    if lat_values.ndim == 1 and lon_values.ndim == 1:
        lon_grid, lat_grid = np.meshgrid(lon_values, lat_values)
        return lat_grid, lon_grid

    if lat_values.ndim == 2 and lon_values.ndim == 2:
        if lat_values.shape == lon_values.shape:
            return lat_values, lon_values
        return None, None

    if lat_values.ndim == 2 and lon_values.ndim == 1:
        if lat_values.shape[1] == lon_values.size:
            lon_grid = np.broadcast_to(lon_values.reshape(1, -1), lat_values.shape)
            return lat_values, lon_grid
        return None, None

    if lat_values.ndim == 1 and lon_values.ndim == 2:
        if lon_values.shape[0] == lat_values.size:
            lat_grid = np.broadcast_to(lat_values.reshape(-1, 1), lon_values.shape)
            return lat_grid, lon_values
        return None, None

    return None, None


def get_raster_bounds(lat_grid, lon_grid):

    return [
        [float(np.nanmin(lat_grid)), float(np.nanmin(lon_grid))],
        [float(np.nanmax(lat_grid)), float(np.nanmax(lon_grid))],
    ]


def _resolve_output_path(input_path, output_target, height_km):

    if not output_target:
        raise ValueError("Select an output folder or output NetCDF file.")

    output_target = os.path.abspath(output_target)
    root, ext = os.path.splitext(output_target)

    if ext.lower() in {".tif", ".tiff"}:
        output_dir = os.path.dirname(output_target)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        return output_target

    os.makedirs(output_target, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    safe_height = str(round(float(height_km), 2)).replace(".", "p")
    return os.path.join(output_target, f"{base_name}_rain_{safe_height}km.tif")


def _write_geotiff(output_path, rain_rate, bounds, description=None):

    south, west = bounds[0]
    north, east = bounds[1]
    array = np.asarray(rain_rate, dtype=np.float32)

    if array.ndim != 2:
        raise ValueError("GeoTIFF output expects a 2D rain-rate array.")

    north_up = array
    if south < north:
        north_up = np.flipud(north_up)

    height, width = north_up.shape
    pixel_width = (float(east) - float(west)) / max(width, 1)
    pixel_height = (float(north) - float(south)) / max(height, 1)

    tiffinfo = TiffImagePlugin.ImageFileDirectory_v2()
    if description is not None:
        tiffinfo[270] = json.dumps(description)
    tiffinfo[33550] = (float(pixel_width), float(pixel_height), 0.0)
    tiffinfo[33922] = (0.0, 0.0, 0.0, float(west), float(north), 0.0)
    tiffinfo[34735] = (
        1, 1, 0, 4,
        1024, 0, 1, 2,
        1025, 0, 1, 1,
        2048, 0, 1, 4326,
        2054, 0, 1, 9102,
    )

    image = Image.fromarray(north_up, mode="F")
    image.save(output_path, format="TIFF", tiffinfo=tiffinfo)
    return output_path


def _fallback_output_path(input_path, height_km):

    fallback_dir = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "generated_rain",
        )
    )
    os.makedirs(fallback_dir, exist_ok=True)
    return _resolve_output_path(input_path, fallback_dir, height_km)


def read_geotiff(path):

    with Image.open(path) as image:
        data = np.array(image, dtype=float)
        scale = image.tag_v2.get(33550)
        tiepoint = image.tag_v2.get(33922)

    if scale is None or tiepoint is None or len(scale) < 2 or len(tiepoint) < 6:
        raise ValueError("GeoTIFF georeferencing tags are missing.")

    pixel_width = float(scale[0])
    pixel_height = float(scale[1])
    west = float(tiepoint[3])
    north = float(tiepoint[4])
    height, width = data.shape
    east = west + (pixel_width * width)
    south = north - (pixel_height * height)

    bounds = [
        [south, west],
        [north, east],
    ]

    return data, bounds


def build_raster_overlay(path, cmap_name="turbo"):

    data, bounds = read_geotiff(path)
    file_name = os.path.basename(path).lower()
    finite = data[np.isfinite(data)]

    if finite.size == 0:
        vmin, vmax = 0.0, 1.0
        stretch = "linear"
        gamma = 1.0
        stretch_factor = 1.0
        stretch_values = [0.0, 1.0]
        stretch_positions = [0.0, 1.0]
    else:
        vmin = float(np.nanmin(finite))
        vmax = float(np.nanmax(finite))
        if vmin == vmax:
            vmax = vmin + 1.0
        span = vmax - vmin
        p90 = float(np.nanpercentile(finite, 90))
        p90_ratio = (p90 - vmin) / span if span > 0 else 1.0

        if vmin >= 0.0 and p90_ratio < 0.12:
            stretch = "quantile"
            gamma = 1.0
            stretch_factor = 1.0
            quantiles = np.array(
                [0.0, 1.0, 2.0, 5.0, 10.0, 20.0, 35.0, 50.0, 65.0, 80.0, 90.0, 95.0, 98.0, 99.5, 100.0],
                dtype=float,
            )
            stretch_values = np.nanpercentile(finite, quantiles)
            stretch_positions = quantiles / 100.0
        elif vmin >= 0.0 and span > 25.0:
            stretch = "power"
            gamma = 0.45
            stretch_factor = 1.0
            stretch_values = [vmin, vmax]
            stretch_positions = [0.0, 1.0]
        else:
            stretch = "linear"
            gamma = 1.0
            stretch_factor = 1.0
            stretch_values = [vmin, vmax]
            stretch_positions = [0.0, 1.0]

    scaled = _scaled_ratio(
        np.nan_to_num(data, nan=vmin),
        vmin,
        vmax,
        stretch=stretch,
        gamma=gamma,
        stretch_factor=stretch_factor,
        stretch_values=stretch_values,
        stretch_positions=stretch_positions,
    )
    rgba = cm.get_cmap(cmap_name)(scaled)
    rgba[..., 3] = np.where(np.isfinite(data), 0.82, 0.0)

    rgba_uint8 = np.clip(rgba * 255.0, 0, 255).astype(np.uint8)
    image = Image.fromarray(rgba_uint8, mode="RGBA")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")

    if "_ppi_" in file_name:
        field_name = "PPI DBZ"
    elif "_cappi_" in file_name:
        field_name = "CAPPI DBZ"
    elif "_rain_" in file_name:
        field_name = "Rain Rate (mm/hr)"
    else:
        field_name = "Raster"

    with Image.open(path) as source:
        try:
            metadata = json.loads(source.tag_v2.get(270, "{}"))
        except (ValueError, TypeError):
            metadata = {}
    if isinstance(metadata, dict) and metadata.get("product") in ("CAPPI", "PPI"):
        variable = metadata.get("field_name")
        if isinstance(variable, str) and variable:
            field_name = f"{metadata['product']} {variable}"
            if metadata.get("units"):
                field_name += f" ({metadata['units']})"

    return {
        "image_url": f"data:image/png;base64,{encoded}",
        "bounds": bounds,
        "vmin": vmin,
        "vmax": vmax,
        "cmap_name": cmap_name,
        "field_name": field_name,
        "stretch": stretch,
        "gamma": gamma,
        "stretch_factor": stretch_factor,
        "stretch_values": [float(value) for value in np.asarray(stretch_values, dtype=float)],
        "stretch_positions": [float(value) for value in np.asarray(stretch_positions, dtype=float)],
    }


def convert_grid_to_rain(input_path, output_target, a=200.0, b=1.6, height_km=2.0):

    if not input_path:
        raise ValueError("Select an input gridded file.")

    dataset = load_grid_dataset(os.path.abspath(input_path))
    selection = select_dbz_slice(dataset, height_km=height_km)
    rain_rate = marshall_palmer(selection["dbz"], a=a, b=b)
    lat_grid, lon_grid = get_geographic_grid(
        dataset,
        selection["y_dim"],
        selection["x_dim"],
    )
    if lat_grid is None or lon_grid is None:
        raise ValueError("The gridded file does not contain usable latitude/longitude coordinates.")

    bounds = get_raster_bounds(lat_grid, lon_grid)
    output_path = _resolve_output_path(input_path, output_target, selection["height_km"])

    try:
        _write_geotiff(output_path, rain_rate, bounds)
    except PermissionError:
        output_path = _fallback_output_path(input_path, selection["height_km"])
        _write_geotiff(output_path, rain_rate, bounds)

    return {
        "output_path": output_path,
        "height_km": float(selection["height_km"]),
        "rain_rate": rain_rate,
        "dbz": selection["dbz"],
        "field_name": selection["field_name"],
        "bounds": bounds,
    }
