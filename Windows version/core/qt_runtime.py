"""Prepare Qt WebEngine so the map view can start on varied Windows PCs."""

import os
import sys
from pathlib import Path


GUI_STARTING_FLAG = "gui-starting.flag"
ACCESS_VIOLATION_CODES = {3221225477, -1073741819}


def cache_root():
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "RainfallEstimationToolkit"
    return Path(os.environ.get("TEMP", ".")) / "RainfallEstimationToolkit"


def gui_starting_flag():
    return cache_root() / "logs" / GUI_STARTING_FLAG


def add_chromium_flags(*flags):
    existing = [flag for flag in os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").split() if flag]
    for flag in flags:
        if flag not in existing:
            existing.append(flag)
    if existing:
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(existing)


def software_rendering_requested():
    return os.environ.get("RET_QT_SOFTWARE_GL") == "1" or gui_starting_flag().exists()


def configure_qt_environment():
    """Set process environment before any PyQt5 GUI module is imported."""
    if sys.platform != "win32":
        return

    if software_rendering_requested():
        os.environ["RET_QT_SOFTWARE_GL"] = "1"
        os.environ["QT_OPENGL"] = "software"
        add_chromium_flags("--disable-gpu", "--disable-gpu-compositing")
    else:
        # ANGLE is the portable Qt 5 backend on Windows desktops, VMs, and RDP.
        os.environ.setdefault("QT_OPENGL", "angle")

    # Keep Qt widgets in the same pixel space as the scaled Windows desktop.
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

    # Chromium's sandbox can abort QtWebEngineProcess on ordinary Windows
    # desktops, elevated sessions, and PyInstaller layouts under AppData.
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    add_chromium_flags(
        "--no-sandbox",
        "--disable-gpu-sandbox",
        "--disable-features=RendererCodeIntegrity",
    )


def _qt_roots():
    roots = []
    if getattr(sys, "frozen", False):
        bundle = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        roots.extend((bundle / "PyQt5" / "Qt5", bundle / "PyQt5" / "Qt", bundle))
    try:
        import PyQt5
        package = Path(PyQt5.__file__).resolve().parent
        roots.extend((package / "Qt5", package / "Qt", package))
    except Exception:
        pass
    unique = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return unique


def webengine_process_path():
    names = ("QtWebEngineProcess.exe", "QtWebEngineProcess")
    folders = []
    for root in _qt_roots():
        folders.extend((root / "bin", root / "libexec", root))
    for folder in folders:
        for name in names:
            candidate = folder / name
            if candidate.is_file():
                return candidate
    return None


def _first_existing(paths):
    for path in paths:
        if path.exists():
            return path
    return None


def configure_webengine_paths():
    process = webengine_process_path()
    if process is None:
        raise RuntimeError(
            "QtWebEngineProcess is missing. Rebuild the application so Qt WebEngine is bundled."
        )
    os.environ.setdefault("QTWEBENGINEPROCESS_PATH", str(process))

    resource_dirs = []
    locale_dirs = []
    for root in _qt_roots():
        resource_dirs.extend((root / "resources", root / "resources" / "qtwebengine"))
        locale_dirs.extend((
            root / "translations" / "qtwebengine_locales",
            root / "qtwebengine_locales",
        ))
    resources = _first_existing(resource_dirs)
    locales = _first_existing(locale_dirs)
    if resources is None or not (resources / "icudtl.dat").is_file():
        raise RuntimeError(
            "Qt WebEngine resources are missing. Rebuild the application so icudtl.dat is bundled."
        )
    os.environ.setdefault("QTWEBENGINE_RESOURCES_PATH", str(resources))
    if locales is not None:
        os.environ.setdefault("QTWEBENGINE_LOCALES_PATH", str(locales))
    return process


def prepare_qt_application():
    """Import Qt WebEngine and set attributes required before QApplication."""
    configure_qt_environment()
    from PyQt5.QtCore import QCoreApplication, Qt

    QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    if software_rendering_requested():
        QCoreApplication.setAttribute(Qt.AA_UseSoftwareOpenGL, True)
    QCoreApplication.setOrganizationName("RainfallEstimationToolkit")
    QCoreApplication.setApplicationName("RainfallEstimationToolkit")
    import PyQt5.QtWebEngineWidgets  # noqa: F401  # must precede QApplication
    configure_webengine_paths()


def mark_gui_starting():
    flag = gui_starting_flag()
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text(str(os.getpid()), encoding="utf-8")


def mark_gui_started():
    flag = gui_starting_flag()
    if flag.exists():
        flag.unlink()


def crashed_during_gui_start(exit_code):
    return exit_code in ACCESS_VIOLATION_CODES or gui_starting_flag().exists()
