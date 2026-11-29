# Third-party software notices

Stream to Sonos's original code is licensed under the MIT License in
`LICENSE`. The Windows distribution includes these components under their
respective licenses. The installed `Notices` directory and portable ZIP
contain the license texts and the Python package version inventory.

| Component | License and distribution details |
| --- | --- |
| PyAudioWPatch and PortAudio | PyAudioWPatch uses Apache 2.0. PortAudio uses its own permissive license. |
| SoCo and ifaddr | MIT. |
| lxml | BSD terms. lxml additionally identifies its native libraries and component-specific notices. |
| libiconv 1.19 | LGPL 2.1 or later for the library. The Windows lxml wheel bundles libiconv. |
| libxml2, libxslt, libexslt, and zlib | MIT, component-specific notices, and zlib terms, as detailed in lxml's wheel notices. |
| pystray | LGPL 3.0. Its GPL and LGPL texts are included. |
| lameenc 1.9.0 and LAME 4.0 | lameenc is LGPL 3.0 or later. Its Windows wheel statically links the upstream LAME library. See the LAME source archive for its LGPL terms and component notices. |
| Pillow and its bundled libraries | Pillow and its bundled libraries use the terms in the Pillow wheel's consolidated license file. Portions of this software are copyright 2026 The FreeType Project (https://freetype.org). All rights reserved. |
| Requests, urllib3, charset-normalizer, idna, xmltodict, six, and appdirs | Respective Apache, MIT, BSD, and other notices are included as supplied by the packages. |
| certifi | MPL 2.0. The corresponding certifi source distribution is included with the release. |
| Python, Tcl/Tk, and OpenSSL | PSF and historical licenses for the Python runtime, Tcl/Tk terms for its GUI runtime, and Apache 2.0 for OpenSSL 3. |
| PyInstaller and runtime hooks | PyInstaller's GPL bootloader exception permits distribution of the bundled executable. Its runtime hooks have their own terms. |
| Inno Setup | Inno Setup generated the Windows installer. Its copyright and redistribution terms are included. |

## Corresponding source and rebuild instructions

The [Windows release](https://github.com/pmatra/Stream-to-Sonos/releases)
provides the application source archive and a separate third-party source
archive beside the Windows binaries. Use the matching release tag for the
application. The third-party archive includes pystray, lameenc, LAME, lxml,
libiconv, and certifi sources, along with the lxml Windows build recipes and
native build inputs. Its manifest identifies upstream origins and hashes.

To modify or replace a covered library, follow the build instructions for that
library and install the replacement wheel or Python package in the release
build environment after installing the locked requirements. Run the app from
source or rebuild the Windows packages using `build.ps1`. No signing key or
approval from the Stream to Sonos project is required. The project permits
modification and reverse engineering for debugging modifications to covered
libraries under the applicable licenses.
