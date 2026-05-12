def create_grid(
    file_path,
    vert_res=0.25,
    horiz_res=1
):

    try:
        from pyiwr import transform
    except Exception as exc:
        raise RuntimeError(
            "Could not import pyiwr.transform. "
            "Check your pyiwr installation."
        ) from exc

    return transform.sweeps2gridnc(
        file_path,
        vert_res=vert_res,
        horiz_res=horiz_res,
        save_file=False
    )