"""Run once per source tree with RET_TEST_SOURCE='Linux version' or 'Windows version'."""
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / os.environ.get("RET_TEST_SOURCE", "Linux version")
sys.path.insert(0, str(SOURCE))

import numpy as np
import xarray as xr
from core.cappi import convert_grid_to_cappi, inspect_grid_height_range, prepare_field_volume
from core.ppi import generate_ppi_geotiff, inspect_ppi_input
from core.rainfall import build_raster_overlay, read_geotiff, convert_grid_to_rain


def make_grid():
    shape = (3, 2, 3)
    return xr.Dataset(
        {
            "DBZ": (("z", "y", "x"), np.full(shape, 30.), {"units": "dBZ"}),
            "ZDR": (("time", "z", "y", "x"), np.broadcast_to(
                np.array([-2., 1., 4.])[None, :, None, None], (1, *shape)).copy(), {"units": "dB"}),
            "VEL": (("height", "y", "x"), np.full((2, 2, 3), -5.), {"units": "m/s"}),
            "surface": (("y", "x"), np.ones((2, 3))),
            "labels": (("z", "y", "x"), np.full(shape, "text")),
        },
        coords={"time": [0], "z": [0., 1., 2.], "height": [0., 5.],
                "y": [10., 11.], "x": [76., 77., 78.],
                "lat": ("y", [10., 11.]), "lon": ("x", [76., 77., 78.])},
    )


def make_radar():
    zdr = np.ma.array(np.full((2, 3), 2, dtype=int), mask=[[0, 1, 0], [0, 0, 0]])
    return types.SimpleNamespace(
        fields={"DBZ": {"data": np.full((2, 3), 30.), "units": "dBZ"},
                "ZDR": {"data": zdr, "units": "dB"},
                "VEL": {"data": np.full((2, 3), -5.), "units": "m/s"},
                "bad_shape": {"data": np.ones(3)}},
        nsweeps=1, fixed_angle={"data": [1.]}, range={"data": [0., 100., 200.]},
        azimuth={"data": [0., 90.]}, elevation={"data": [1., 1.]},
        sweep_start_ray_index={"data": [0]}, sweep_end_ray_index={"data": [1]},
        gate_latitude={"data": np.array([[10., 10., 10.], [10.002, 10.002, 10.002]])},
        gate_longitude={"data": np.array([[76., 76.001, 76.002], [76., 76.001, 76.002]])},
    )


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.source = self.directory / "grid.nc"
        make_grid().to_netcdf(self.source, engine="h5netcdf")

    def test_cappi_variables_and_height_ranges(self):
        meta = inspect_grid_height_range(self.source)
        self.assertEqual(meta["field_name"], "DBZ")
        self.assertEqual([f["name"] for f in meta["fields"]], ["DBZ", "ZDR", "VEL"])
        self.assertEqual(inspect_grid_height_range(self.source, "VEL")["max_height_km"], 5.)

    def test_cappi_export_selected_values_and_metadata(self):
        output = self.directory / "custom-name.tif"
        result = convert_grid_to_cappi(self.source, output, 1.7, field_name="ZDR")
        self.assertEqual(result["height_km"], 2.)
        np.testing.assert_array_equal(read_geotiff(output)[0], np.full((2, 3), 4.))
        self.assertEqual(build_raster_overlay(output)["field_name"], "CAPPI ZDR (dB)")
        with self.assertRaises(ValueError):
            convert_grid_to_cappi(self.source, output, field_name="missing")

    def test_cappi_without_reflectivity_and_single_level(self):
        grid = make_grid().drop_vars(["DBZ", "VEL", "labels", "surface"]).isel(z=[0])
        grid.to_netcdf(self.source, engine="h5netcdf")
        self.assertEqual(inspect_grid_height_range(self.source)["field_name"], "ZDR")
        self.assertEqual(prepare_field_volume(grid)[-1].shape, (1, 2, 3))
        result = convert_grid_to_cappi(self.source, self.directory, 0., "ZDR")
        self.assertIn("_cappi_ZDR_", result["output_path"])

    def test_default_reflectivity_and_rainfall_unchanged(self):
        result = convert_grid_to_cappi(self.source, self.directory)
        self.assertEqual(result["field_name"], "DBZ")
        np.testing.assert_allclose(result["cappi"], 30.)
        rain = convert_grid_to_rain(self.source, self.directory)
        np.testing.assert_allclose(rain["rain_rate"], (10 ** 3 / 200) ** (1 / 1.6))
        with patch("core.ppi.load_radar", return_value=make_radar()):
            result = generate_ppi_geotiff("radar.nc", self.directory, 0, .1)
            self.assertEqual(result["field_name"], "DBZ")

    def test_ppi_selection_masked_integer_and_metadata(self):
        radar = make_radar()
        with patch("core.ppi.load_radar", return_value=radar):
            meta = inspect_ppi_input("radar.nc")
            self.assertEqual([f["name"] for f in meta["fields"]], ["DBZ", "ZDR", "VEL"])
            paths = []
            for field, expected in (("ZDR", 2.), ("VEL", -5.)):
                result = generate_ppi_geotiff("radar.nc", self.directory, 0, .1, field)
                paths.append(result["output_path"])
                data, _ = read_geotiff(result["output_path"])
                np.testing.assert_allclose(data[np.isfinite(data)], expected)
                self.assertIn(field, build_raster_overlay(result["output_path"])["field_name"])
            self.assertNotEqual(*paths)
            with self.assertRaises(ValueError):
                generate_ppi_geotiff("radar.nc", self.directory, 0, .1, "missing")
            del radar.fields["DBZ"]
            result = generate_ppi_geotiff("radar.nc", self.directory, 0, .1)
            self.assertEqual(result["field_name"], "ZDR")


class SelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt5.QtCore import pyqtSignal
        from PyQt5.QtWidgets import QApplication, QWidget

        class MapStub(QWidget):
            mapPointHovered = pyqtSignal(float, float)
            mapPointSelected = pyqtSignal(float, float)
            mapPointDoubleClicked = pyqtSignal(float, float)
            def add_dataset(self, *args, **kwargs): pass
            def show_only_dataset(self, *args, **kwargs): pass
            def set_grid_plan_overlay(self, *args, **kwargs): pass
            def clear_grid_selection(self, *args, **kwargs): pass

        cls.app = QApplication.instance() or QApplication([])
        module = types.ModuleType("map.map_view")
        module.MapView = MapStub
        cls.map_patch = patch.dict(sys.modules, {"map.map_view": module})
        cls.map_patch.start()
        cls.addClassCleanup(cls.map_patch.stop)
        from ui.main_window import MainWindow
        cls.Window = MainWindow

    def setUp(self):
        self.window = self.Window()
        self.addCleanup(self.window.close)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.source = self.directory / "grid.nc"
        make_grid().to_netcdf(self.source, engine="h5netcdf")

    def wait_for_worker(self):
        deadline = time.monotonic() + 10
        while self.window.processing_worker is not None:
            self.app.processEvents()
            time.sleep(.002)
            self.assertLess(time.monotonic(), deadline)
        self.app.processEvents()
        self.assertEqual(self.window.log_panel.progress_bar.value(), 100,
                         self.window.log_panel.text_edit.toPlainText())

    def test_cappi_combo_changes_height_and_exports_selected_field(self):
        panel = self.window.left_panel
        panel.cappi_in.setText(str(self.source))
        self.window.populate_cappi_metadata(str(self.source))
        combo = panel.cappi_variable_combo
        self.assertEqual(combo.currentData(), "DBZ")
        combo.setCurrentIndex(combo.findData("VEL"))
        self.assertEqual(panel.altitude.maximum(), 5.)
        panel.altitude.setValue(5.)
        combo.setCurrentIndex(combo.findData("ZDR"))
        self.assertEqual(panel.altitude.maximum(), 2.)
        self.assertEqual(panel.altitude.value(), 2.)
        output = self.directory / "chosen.tif"
        panel.cappi_out.setText(str(output))
        self.window.left_panel_run_cappi()
        self.wait_for_worker()
        np.testing.assert_allclose(read_geotiff(output)[0], 4.)
        self.assertEqual(self.window.map_legend_title.text(), "CAPPI ZDR (dB)")
        panel.cappi_in.setText(str(self.directory / "missing.nc"))
        self.assertIsNone(combo.currentData())
        self.assertFalse(combo.isEnabled())
        self.assertFalse(panel.altitude.isEnabled())

    def test_invalid_input_clears_metadata(self):
        panel = self.window.left_panel
        self.window.populate_cappi_metadata(str(self.source))
        with patch("core.cappi.inspect_grid_height_range", side_effect=ValueError("invalid grid")):
            self.window.populate_cappi_metadata(str(self.source))
        self.assertIsNone(panel.cappi_variable_combo.currentData())
        with patch("core.ppi.load_radar", return_value=make_radar()):
            self.window.populate_ppi_metadata("radar.nc")
        with patch("core.ppi.load_radar", side_effect=ValueError("invalid radar")):
            self.window.populate_ppi_metadata("radar.nc")
        self.assertIsNone(panel.ppi_variable_combo.currentData())
        self.assertEqual(panel.ppi_sweep_combo.currentData(), -1)

    def test_ppi_combo_and_worker(self):
        panel = self.window.left_panel
        panel.ppi_in.setText("radar.nc")
        panel.ppi_out.setText(str(self.directory))
        with patch("core.ppi.load_radar", return_value=make_radar()):
            self.window.populate_ppi_metadata("radar.nc")
            combo = panel.ppi_variable_combo
            self.assertEqual(combo.currentData(), "DBZ")
            combo.setCurrentIndex(combo.findData("ZDR"))
            self.window.left_panel_run_ppi()
            self.wait_for_worker()
        outputs = list(self.directory.glob("*ppi_ZDR*.tif"))
        self.assertEqual(len(outputs), 1)
        self.assertEqual(self.window.map_legend_title.text(), "PPI ZDR (dB)")
        panel.ppi_in.clear()
        self.assertIsNone(combo.currentData())
        self.assertEqual(panel.ppi_sweep_combo.currentData(), -1)


if __name__ == "__main__":
    unittest.main()
