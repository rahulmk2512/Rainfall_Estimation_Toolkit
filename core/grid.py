def create_grid(file_path):
    try:
        import pyiwr
    except Exception as exc:
        raise RuntimeError(
            "pyiwr could not be imported. Check the matplotlib, numpy, and scipy "
            "versions in this Python environment."
        ) from exc

    return pyiwr.sweeps2gridnc(file_path)
