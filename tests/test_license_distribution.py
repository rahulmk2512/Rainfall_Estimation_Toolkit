"""Check that standalone platform copies and installers retain license notices."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "licenses/ARM-PyART-LICENSE.txt",
    "licenses/PYIWR-LICENSE.txt",
)


class LicenseDistributionTests(unittest.TestCase):
    def test_platform_license_copies_match(self):
        for platform in ("Linux version", "Windows version"):
            for filename in REQUIRED:
                with self.subTest(platform=platform, filename=filename):
                    self.assertEqual((ROOT / filename).read_bytes(), (ROOT / platform / filename).read_bytes())
            self.assertEqual(
                (ROOT / platform / "pyiwr/LICENSE").read_bytes(),
                (ROOT / "licenses/PYIWR-LICENSE.txt").read_bytes(),
            )

    def test_license_texts_contain_full_disclaimers_and_scope(self):
        pyart = (ROOT / "licenses/ARM-PyART-LICENSE.txt").read_text()
        self.assertTrue(pyart.startswith("Copyright (c) 2013, UChicago Argonne, LLC"))
        self.assertIn("DE-AC02-06CH11357", pyart)
        self.assertIn("Redistributions in binary form", pyart)
        self.assertIn("specific prior written permission", pyart)
        self.assertTrue(pyart.rstrip().endswith("OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE."))
        mit = (ROOT / "licenses/PYIWR-LICENSE.txt").read_text()
        self.assertIn("Copyright (c) 2023, Nitig Singh", mit)
        self.assertIn("Permission is hereby granted", mit)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', mit)
        gpl = (ROOT / "LICENSE").read_text()
        self.assertIn("Version 3, 29 June 2007", gpl)
        self.assertIn("END OF TERMS AND CONDITIONS", gpl)
        self.assertIn("SPDX-License-Identifier: GPL-3.0-only", (ROOT / "THIRD_PARTY_NOTICES.md").read_text())

    def test_linux_install_copy_block_includes_licenses(self):
        installer = (ROOT / "Linux version/install.sh").read_text()
        # Exercise the actual copy block without installing packages or launchers.
        copy_block = installer.split("<<'PY'\n", 1)[1].split("launcher = bin_dir / app_id", 1)[0]
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "application"
            destination.mkdir()
            argv = ["installer", str(ROOT / "Linux version"), str(destination), directory, directory]
            with patch.object(sys, "argv", argv):
                exec(compile(copy_block, "install.sh:copy-block", "exec"), {})
            for filename in (*REQUIRED, "pyiwr/LICENSE"):
                self.assertEqual((destination / filename).read_bytes(), (ROOT / "Linux version" / filename).read_bytes())

    def test_debian_builder_and_uninstaller_include_notices(self):
        builder = (ROOT / "Linux version/packaging/build_deb.sh").read_text()
        for filename in ("LICENSE", "THIRD_PARTY_NOTICES.md", "licenses"):
            self.assertIn(f'"${{PROJECT_ROOT}}/{filename}"', builder)
        self.assertIn("Required license file missing", builder)
        uninstaller = (ROOT / "Linux version/uninstall.sh").read_text()
        self.assertIn("LICENSE THIRD_PARTY_NOTICES.md licenses; do", uninstaller)


if __name__ == "__main__":
    unittest.main()
