# Licensing and Third-Party Notices

## Rainfall Estimation Toolkit

SPDX-License-Identifier: GPL-3.0-only

The original application code in this repository is licensed under the GNU
General Public License, version 3 only. Copyright remains with the respective
authors and rights holders. Third-party code retains its own copyright notices
and license terms; this declaration does not replace those terms.

This application is free software: you can redistribute it and/or modify it
under the terms of version 3 of the GNU General Public License as published
by the Free Software Foundation.

This application is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE. See LICENSE for the complete GNU GPL.

## ARM Py-ART

This application uses the Python ARM Radar Toolkit (Py-ART).

Copyright (c) 2013, UChicago Argonne, LLC. All rights reserved.

Py-ART is distributed under its BSD-3-Clause terms and accompanying notices.
The complete upstream text, including the government notice, redistribution
conditions, non-endorsement clause, and disclaimer, is reproduced without
changes in licenses/ARM-PyART-LICENSE.txt.

Upstream: https://github.com/ARM-DOE/pyart
License source: https://github.com/ARM-DOE/pyart/blob/main/LICENSE.txt
License text retrieved: 2026-10-27.

Use of Py-ART does not imply endorsement of this application by UChicago
Argonne, LLC, Argonne National Laboratory, the U.S. Government, or Py-ART
contributors. Do not use their names to imply endorsement without permission.
Clearly identify any modifications to Py-ART itself. Calling Py-ART from this
application does not transfer ownership of Py-ART to this project's authors.

## Python Indian Weather Radar Toolkit (pyiwr)

This application includes pyiwr source code developed at SIGMA Research Lab,
IIT Indore. The bundled package identifies itself as version 1.0.1 and includes
local modifications; it should not be represented as an unmodified upstream
release. Consult the repository history for application-specific changes.

Copyright (c) 2023, Nitig Singh.

The complete MIT license is reproduced without changes in
licenses/PYIWR-LICENSE.txt. Each platform's bundled pyiwr directory also
contains LICENSE so the notice accompanies that code when copied separately.

Upstream: https://github.com/nitigsingh/pyiwr
License source: https://github.com/nitigsingh/pyiwr/blob/main/License
License text retrieved: 2026-10-27.

## Other Dependencies and Release Obligations

The project also uses PyQt5, PyQtWebEngine, Qt, NumPy, SciPy, Matplotlib,
xarray, netCDF4, h5netcdf, h5py, Pillow, requests, wradlib, pyproj, Cartopy,
and their dependencies. They retain their respective licenses. This document
is not a complete license inventory of every transitive dependency or bundled
native library. Preserve and distribute their applicable notices as well.

The default PyQt/PyQtWebEngine packages are GPL-licensed; Qt and Qt WebEngine
also carry their own and third-party licensing obligations.
See https://www.riverbankcomputing.com/commercial/license-faq.

Before publishing a release:
- Check the exact dependency versions and the origin of bundled code. The two
  upstream license snapshots above do not substitute for that version audit.
- Include LICENSE, this document, licenses/, and upstream notices in source
  archives and installed distributions. Do not replace complete license text
  with a website link alone.
- Provide the corresponding source for GPL-covered binaries, including
  relevant modifications and build/install scripts, by a GPL-compliant method.
  A frozen executable and this notice alone do not fulfill source obligations.
- Retain and review the license texts shipped with the actual dependency
  versions included in the release, including Qt WebEngine third-party code.
- Credit scientific software in publications as requested by its authors;
  citation is separate from retaining legally required license notices.

Windows PyInstaller builds place these files in the bundle's _internal
directory, which the Windows installer includes. Linux installers place them
in the application directory. Installed Python distributions may also carry
their own license files within their package metadata.

Software licensing and Windows code-signing trust are separate matters.
Adding these notices does not resolve Smart App Control signature blocks.
