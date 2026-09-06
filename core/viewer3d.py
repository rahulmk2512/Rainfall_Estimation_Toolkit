import numpy as np

def show_3d(dbz):
    try:
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
    except Exception as exc:
        raise RuntimeError(
            "3D plotting is unavailable because matplotlib's 3D toolkit could not be loaded."
        ) from exc

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')

    z_idx, y_idx, x_idx = np.indices(dbz.shape)
    mask = np.isfinite(dbz)

    ax.scatter(
        x_idx[mask],
        y_idx[mask],
        z_idx[mask],
        c=dbz[mask],
        cmap='jet',
        s=1,
    )

    plt.show()
