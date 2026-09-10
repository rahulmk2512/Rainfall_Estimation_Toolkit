import copy
import os

import numpy as np
import pyart
import pyiwr


def _resolve_output_path(input_path, output_target):

    if not output_target:
        raise ValueError("Select an output folder or output NetCDF file.")

    output_target = os.path.abspath(output_target)
    root, ext = os.path.splitext(output_target)

    if ext.lower() in {".nc", ".nc4"}:
        output_dir = os.path.dirname(output_target)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        return output_target

    os.makedirs(output_target, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    return os.path.join(output_target, f"{base_name}_decluttered.nc")


def _get_reflectivity_field_name(radar):

    aliases = pyiwr.field_aliases.get("dbzh", ["DBZ", "reflectivity", "REF"])

    for name in aliases:
        if name in radar.fields:
            return name

    raise KeyError(
        "No reflectivity field found. Expected one of: "
        + ", ".join(aliases)
    )


def remove_clutter(input_path, output_target):

    if not input_path:
        raise ValueError("Select an input radar file.")

    input_path = os.path.abspath(input_path)

    if not os.path.isfile(input_path):
        raise FileNotFoundError(input_path)

    radar = pyiwr.correctednc(input_path, save_file=False)
    reflectivity_field = _get_reflectivity_field_name(radar)

    original_data = np.ma.array(
        radar.fields[reflectivity_field]["data"],
        copy=True,
    )
    cleaned_data = np.ma.array(original_data, copy=True)
    clutter_mask = np.zeros(original_data.shape, dtype=np.uint8)

    sweep_count = int(
        getattr(
            radar,
            "nsweeps",
            len(radar.sweep_start_ray_index["data"]),
        )
    )

    for elevation_index in range(sweep_count):
        start = int(radar.sweep_start_ray_index["data"][elevation_index])
        end = int(radar.sweep_end_ray_index["data"][elevation_index]) + 1

        cleaned_sweep, sweep_mask = pyiwr.classify_echo_filter_dbzh(
            radar,
            elevation_index=elevation_index,
        )

        combined_mask = np.logical_or(
            np.ma.getmaskarray(original_data[start:end]),
            np.asarray(sweep_mask, dtype=bool),
        )

        cleaned_data[start:end] = np.ma.array(
            np.ma.getdata(cleaned_sweep),
            mask=combined_mask,
        )
        clutter_mask[start:end] = np.asarray(sweep_mask, dtype=np.uint8)

    updated_field = copy.deepcopy(radar.fields[reflectivity_field])
    updated_field["data"] = cleaned_data
    radar.fields[reflectivity_field] = updated_field

    radar.fields["clutter_mask"] = {
        "data": np.ma.array(clutter_mask, copy=False),
        "units": "1",
        "long_name": "clutter_classification_mask",
        "standard_name": "clutter_mask",
        "comment": "1 indicates clutter-filtered gates.",
    }

    output_path = _resolve_output_path(input_path, output_target)
    pyart.io.write_cfradial(output_path, radar, format="NETCDF4")
    return output_path
