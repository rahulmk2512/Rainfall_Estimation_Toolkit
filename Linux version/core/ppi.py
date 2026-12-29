import os
import json

import numpy as np
from PIL import Image
from PIL import TiffImagePlugin
from core.fields import field_filename, select_field


REFLECTIVITY_FIELD_CANDIDATES = ("DBZ", "reflectivity", "REF")


def load_radar(input_path):

    import pyart
    import pyiwr

    input_path = os.path.abspath(input_path)

    if input_path.lower().endswith(".dwr"):
        return pyiwr.raw2nc(input_path, save_file=False)

    try:
        return pyart.io.read_cfradial(input_path)
    except Exception:
        return pyiwr.correctednc(input_path, save_file=False)


def _get_reflectivity_field_name(radar):

    for name in REFLECTIVITY_FIELD_CANDIDATES:
        if name in radar.fields:
            return name

    raise KeyError(
        "No reflectivity field found. Expected one of: "
        + ", ".join(REFLECTIVITY_FIELD_CANDIDATES)
    )


def inspect_ppi_input(input_path):

    if not input_path:
        raise ValueError("Select an input radar file.")

    radar = load_radar(input_path)
    sweep_count = int(getattr(radar, "nsweeps", len(radar.sweep_start_ray_index["data"])))
    fixed_angles = np.asarray(radar.fixed_angle["data"], dtype=float).reshape(-1)

    sweeps = []
    for index in range(sweep_count):
        angle = fixed_angles[index] if index < fixed_angles.size else float(index)
        sweeps.append(
            {
                "index": int(index),
                "label": f"Sweep {index} ({angle:.2f} deg)",
                "angle": float(angle),
            }
        )

    ranges_km = np.asarray(radar.range["data"], dtype=float) / 1000.0
    if ranges_km.size > 1:
        resolution_km = float(np.nanmedian(np.diff(ranges_km)))
    else:
        resolution_km = 1.0

    resolution_km = min(max(resolution_km, 0.1), 20.0)

    return {
        "sweeps": sweeps,
        "suggested_resolution_km": resolution_km,
        "fields": get_radar_fields(radar),
    }


def get_radar_fields(radar):
    shape = (np.asarray(radar.azimuth["data"]).size, np.asarray(radar.range["data"]).size)
    fields = []
    for name, field in radar.fields.items():
        data = np.asanyarray(field.get("data"))
        if data.shape == shape and data.dtype.kind in "iuf":
            fields.append({"name": name, "units": str(field.get("units", ""))})
    return fields


def _compute_sweep_bounds_from_metadata(radar):

    ray_count = int(np.asarray(radar.azimuth["data"]).size)
    starts = np.asarray(radar.sweep_start_ray_index["data"], dtype=int).reshape(-1)
    ends = np.asarray(radar.sweep_end_ray_index["data"], dtype=int).reshape(-1)

    valid_lengths = (
        starts.size > 0
        and starts.size == ends.size
        and np.all(starts >= 0)
        and np.all(ends >= starts)
        and np.all(ends < ray_count)
    )
    monotonic = (
        valid_lengths
        and np.all(np.diff(starts) >= 0)
        and np.all(np.diff(ends) >= 0)
    )
    non_degenerate = valid_lengths and np.any(ends > starts)

    if monotonic and non_degenerate:
        return [(int(start), int(end) + 1) for start, end in zip(starts, ends)]

    azimuth = np.asarray(radar.azimuth["data"], dtype=float).reshape(-1)
    if azimuth.size == 0:
        raise ValueError("Radar file does not contain azimuth rays.")

    wrap_points = np.where(np.diff(azimuth) < -180.0)[0] + 1
    candidate_starts = np.concatenate(([0], wrap_points))
    candidate_ends = np.concatenate((candidate_starts[1:], [azimuth.size]))

    bounds = [
        (int(start), int(end))
        for start, end in zip(candidate_starts, candidate_ends)
        if end - start > 1
    ]
    if bounds:
        return bounds

    elevation = np.asarray(radar.elevation["data"], dtype=float).reshape(-1)
    if elevation.size != azimuth.size:
        raise ValueError("Could not reconstruct sweep boundaries from radar metadata.")

    change_points = np.where(np.abs(np.diff(elevation)) > 0.05)[0] + 1
    candidate_starts = np.concatenate(([0], change_points))
    candidate_ends = np.concatenate((candidate_starts[1:], [elevation.size]))
    bounds = [
        (int(start), int(end))
        for start, end in zip(candidate_starts, candidate_ends)
        if end - start > 1
    ]
    if bounds:
        return bounds

    raise ValueError("Could not determine sweep ray boundaries for this radar file.")


def _get_gate_lat_lon(radar, sweep_index):

    if not hasattr(radar, "gate_latitude") or not hasattr(radar, "gate_longitude"):
        radar.init_gate_longitude_latitude()

    bounds = _compute_sweep_bounds_from_metadata(radar)
    if sweep_index < 0 or sweep_index >= len(bounds):
        raise IndexError(f"Sweep index {sweep_index} is out of range.")

    start, end = bounds[sweep_index]

    lat = np.asarray(radar.gate_latitude["data"][start:end], dtype=float)
    lon = np.asarray(radar.gate_longitude["data"][start:end], dtype=float)
    return start, end, lat, lon


def _resolve_output_path(input_path, output_target, sweep_index, field_name="DBZ"):

    if not output_target:
        raise ValueError("Select an output folder or GeoTIFF file.")

    output_target = os.path.abspath(output_target)
    _, ext = os.path.splitext(output_target)

    if ext.lower() in {".tif", ".tiff"}:
        output_dir = os.path.dirname(output_target)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        return output_target

    os.makedirs(output_target, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    return os.path.join(output_target, f"{base_name}_ppi_{field_filename(field_name)}_sweep_{int(sweep_index)}.tif")


def _fallback_output_path(input_path, sweep_index, field_name="DBZ"):

    fallback_dir = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "generated_ppi",
        )
    )
    os.makedirs(fallback_dir, exist_ok=True)
    return _resolve_output_path(input_path, fallback_dir, sweep_index, field_name)


def _write_geotiff(output_path, data, bounds, description=None):

    south, west = bounds[0]
    north, east = bounds[1]
    array = np.asarray(data, dtype=np.float32)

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


def _build_raster_geometry(lat_valid, lon_valid, resolution_km):

    lat_min = float(np.nanmin(lat_valid))
    lat_max = float(np.nanmax(lat_valid))
    lon_min = float(np.nanmin(lon_valid))
    lon_max = float(np.nanmax(lon_valid))

    mean_lat = float(np.nanmean(lat_valid))
    lat_step = float(resolution_km) / 111.32
    lon_scale = max(np.cos(np.deg2rad(mean_lat)), 0.05)
    lon_step = float(resolution_km) / (111.32 * lon_scale)

    height = max(int(np.ceil((lat_max - lat_min) / lat_step)) + 1, 2)
    width = max(int(np.ceil((lon_max - lon_min) / lon_step)) + 1, 2)

    bounds = [
        [lat_min, lon_min],
        [lat_max, lon_max],
    ]

    return {
        "lat_min": lat_min,
        "lat_max": lat_max,
        "lon_min": lon_min,
        "lon_max": lon_max,
        "lat_step": lat_step,
        "lon_step": lon_step,
        "height": height,
        "width": width,
        "bounds": bounds,
    }


def _resample_raster_nearest(source, target_height, target_width):

    source = np.asarray(source, dtype=np.float32)
    src_height, src_width = source.shape

    if src_height == target_height and src_width == target_width:
        return source

    row_idx = np.linspace(0, src_height - 1, target_height)
    col_idx = np.linspace(0, src_width - 1, target_width)
    row_idx = np.clip(np.rint(row_idx).astype(int), 0, src_height - 1)
    col_idx = np.clip(np.rint(col_idx).astype(int), 0, src_width - 1)

    return source[np.ix_(row_idx, col_idx)]


def rasterize_ppi_sweep(sweep_data, lat, lon, native_resolution_km, output_resolution_km):

    valid_mask = np.isfinite(lat) & np.isfinite(lon) & np.isfinite(sweep_data)
    if not np.any(valid_mask):
        raise ValueError("The selected sweep does not contain valid data for this variable.")

    lat_valid = lat[valid_mask]
    lon_valid = lon[valid_mask]
    value_valid = sweep_data[valid_mask]

    native_geometry = _build_raster_geometry(
        lat_valid,
        lon_valid,
        native_resolution_km,
    )

    row = np.floor(
        (lat_valid - native_geometry["lat_min"]) / native_geometry["lat_step"]
    ).astype(int)
    col = np.floor(
        (lon_valid - native_geometry["lon_min"]) / native_geometry["lon_step"]
    ).astype(int)
    row = np.clip(row, 0, native_geometry["height"] - 1)
    col = np.clip(col, 0, native_geometry["width"] - 1)
    flat_index = row * native_geometry["width"] + col

    sums = np.bincount(
        flat_index,
        weights=value_valid,
        minlength=native_geometry["height"] * native_geometry["width"],
    )
    counts = np.bincount(
        flat_index,
        minlength=native_geometry["height"] * native_geometry["width"],
    )

    raster = np.full(
        native_geometry["height"] * native_geometry["width"],
        np.nan,
        dtype=np.float32,
    )
    valid_cells = counts > 0
    raster[valid_cells] = sums[valid_cells] / counts[valid_cells]
    raster = raster.reshape(
        native_geometry["height"],
        native_geometry["width"],
    )

    output_geometry = _build_raster_geometry(
        lat_valid,
        lon_valid,
        output_resolution_km,
    )
    raster = _resample_raster_nearest(
        raster,
        output_geometry["height"],
        output_geometry["width"],
    )

    return raster, output_geometry["bounds"]


def generate_ppi_geotiff(input_path, output_target, sweep_index, resolution_km, field_name=None):

    if not input_path:
        raise ValueError("Select an input radar file.")

    radar = load_radar(input_path)
    field_name = select_field(get_radar_fields(radar), field_name)
    units = str(radar.fields[field_name].get("units", ""))
    sweep_index = int(sweep_index)
    resolution_km = float(resolution_km)

    sweep_count = len(_compute_sweep_bounds_from_metadata(radar))
    if sweep_index < 0 or sweep_index >= sweep_count:
        raise IndexError(f"Sweep index {sweep_index} is out of range.")

    start, end, lat, lon = _get_gate_lat_lon(radar, sweep_index)
    sweep_data = np.ma.asarray(radar.fields[field_name]["data"][start:end], dtype=float).filled(np.nan)

    ranges_km = np.asarray(radar.range["data"], dtype=float) / 1000.0
    if ranges_km.size > 1:
        native_resolution_km = float(np.nanmedian(np.diff(ranges_km)))
    else:
        native_resolution_km = resolution_km

    native_resolution_km = min(max(native_resolution_km, 0.1), 20.0)

    raster, bounds = rasterize_ppi_sweep(
        sweep_data,
        lat,
        lon,
        native_resolution_km,
        resolution_km,
    )

    output_path = _resolve_output_path(input_path, output_target, sweep_index, field_name)
    description = {"product": "PPI", "field_name": field_name, "units": units}
    try:
        _write_geotiff(output_path, raster, bounds, description=description)
    except PermissionError:
        output_path = _fallback_output_path(input_path, sweep_index, field_name)
        _write_geotiff(output_path, raster, bounds, description=description)

    fixed_angles = np.asarray(radar.fixed_angle["data"], dtype=float).reshape(-1)
    angle = fixed_angles[sweep_index] if sweep_index < fixed_angles.size else float(sweep_index)

    return {
        "output_path": output_path,
        "field_name": field_name,
        "units": units,
        "sweep_index": sweep_index,
        "angle_deg": float(angle),
        "resolution_km": resolution_km,
        "native_resolution_km": native_resolution_km,
        "bounds": bounds,
    }
