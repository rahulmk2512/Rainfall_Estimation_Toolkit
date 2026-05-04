import numpy as np

def generate_cappi(xg, level=4):
    dbz = xg['DBZ'].values

    if dbz.ndim != 4:
        raise ValueError("Expected DBZ data with shape [time, level, y, x]")

    level_index = max(0, min(int(level), dbz.shape[1] - 1))
    return dbz[0, level_index, :, :]
