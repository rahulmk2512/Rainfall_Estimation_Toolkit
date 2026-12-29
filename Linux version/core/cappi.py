import os

import numpy as np

from core.fields import field_filename, select_field

from core.rainfall import (
    get_geographic_grid,
    get_raster_bounds,
    load_grid_dataset,
    _write_geotiff,
)


def grid_field_dimensions(data):
    candidates = (
        {"z", "altitude", "height", "level", "vertical"},
        {"y", "lat", "latitude"},
        {"x", "lon", "longitude"},
    )
    dims = tuple(next((d for d in data.dims if d.lower() in names), None) for names in candidates)
    if data.dtype.kind not in "iuf" or None in dims or any(size == 0 for size in data.sizes.values()):
        raise ValueError("Variable must be numeric and contain height, y/latitude and x/longitude dimensions.")
    return dims


def get_grid_fields(dataset):
    fields = []
    for name, data in dataset.data_vars.items():
        try:
            z_dim, _, _ = grid_field_dimensions(data)
            axis = _get_height_axis(dataset, z_dim, data.sizes[z_dim])
            finite = axis[np.isfinite(axis)]
            if finite.size == 0:
                continue
        except ValueError:
            continue
        fields.append({
            "name": name,
            "units": str(data.attrs.get("units", "")),
            "min_height_km": float(finite.min()),
            "max_height_km": float(finite.max()),
            "levels": int(axis.size),
        })
    return fields


def prepare_field_volume(dataset, field_name=None):
    field_name = select_field(get_grid_fields(dataset), field_name)
    data = dataset[field_name]
    z_dim, y_dim, x_dim = grid_field_dimensions(data)
    # Select one time/ensemble member without squeezing singleton spatial axes.
    data = data.isel({dim: 0 for dim in data.dims if dim not in (z_dim, y_dim, x_dim)})
    volume = np.asarray(data.transpose(z_dim, y_dim, x_dim).values, dtype=float)
    return field_name, z_dim, y_dim, x_dim, volume


def generate_cappi(xg, level=4, field_name=None):

    field_name, z_dim, _y_dim, _x_dim, volume = prepare_field_volume(xg, field_name)
    z_axis = _get_height_axis(xg, z_dim, volume.shape[0])
    level_index = _find_height_index(z_axis, level)
    return volume[level_index]


def convert_grid_to_cappi(input_path, output_target, height_km=2.0, field_name=None):

    if not input_path:
        raise ValueError("Select an input gridded file.")

    dataset = load_grid_dataset(os.path.abspath(input_path))
    field_name, z_dim, y_dim, x_dim, volume = prepare_field_volume(dataset, field_name)
    units = str(dataset[field_name].attrs.get("units", ""))
    z_axis = _get_height_axis(dataset, z_dim, volume.shape[0])

    if z_axis.size == 0:
        raise ValueError("The grid does not contain a valid height axis.")

    height_index = _find_height_index(z_axis, height_km)
    cappi = np.asarray(volume[height_index], dtype=np.float32)

    lat_grid, lon_grid = get_geographic_grid(dataset, y_dim, x_dim)
    if lat_grid is None or lon_grid is None:
        raise ValueError(
            "The gridded file does not contain usable latitude/longitude coordinates."
        )

    bounds = get_raster_bounds(lat_grid, lon_grid)
    resolved_height = float(z_axis[height_index])
    output_path = _resolve_output_path(input_path, output_target, resolved_height, field_name)
    description = {"product": "CAPPI", "field_name": field_name, "units": units}

    try:
        _write_geotiff(output_path, cappi, bounds, description=description)
    except PermissionError:
        output_path = _fallback_output_path(input_path, resolved_height, field_name)
        _write_geotiff(output_path, cappi, bounds, description=description)

    return {
        "output_path": output_path,
        "height_km": resolved_height,
        "height_index": int(height_index),
        "cappi": cappi,
        "field_name": field_name,
        "units": units,
        "bounds": bounds,
    }


def inspect_grid_height_range(input_path, field_name=None):

    if not input_path:
        raise ValueError("Select an input gridded file.")

    dataset = load_grid_dataset(os.path.abspath(input_path))
    fields = get_grid_fields(dataset)
    field_name = select_field(fields, field_name)
    selected = next(field for field in fields if field["name"] == field_name)
    return dict(selected, field_name=field_name, fields=fields)


def _get_height_axis(dataset, z_dim, size):

    if z_dim in dataset.coords:
        axis = np.asarray(dataset[z_dim].values, dtype=float).reshape(-1)
    else:
        axis = np.arange(size, dtype=float)

    if axis.size != size:
        axis = np.arange(size, dtype=float)

    if axis.size and np.nanmax(np.abs(axis)) > 100.0:
        axis = axis / 1000.0

    return axis


def _find_height_index(z_axis, height_km):

    return int(np.nanargmin(np.abs(np.asarray(z_axis, dtype=float) - float(height_km))))


def _resolve_output_path(input_path, output_target, height_km, field_name="DBZ"):

    if not output_target:
        raise ValueError("Select an output GeoTIFF path.")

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
    return os.path.join(output_target, f"{base_name}_cappi_{field_filename(field_name)}_{safe_height}km.tif")


def _fallback_output_path(input_path, height_km, field_name="DBZ"):

    fallback_dir = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "generated_cappi",
        )
    )
    os.makedirs(fallback_dir, exist_ok=True)
    return _resolve_output_path(input_path, fallback_dir, height_km, field_name)
