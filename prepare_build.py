import importlib.metadata as metadata
import re
import shutil
import sys
from pathlib import Path

from stream_to_sonos import VERSION

output = Path(sys.argv[1])
notices = output / "Notices"
notices.mkdir(parents=True, exist_ok=True)
project = Path(__file__).resolve().parent
shutil.copytree(project / "third-party", notices, dirs_exist_ok=True)
shutil.copyfile(project / "THIRD_PARTY_NOTICES.md", notices / "THIRD_PARTY_NOTICES.md")
version = tuple(map(int, VERSION.split("."))) + (0,)
(output / "version-info.txt").write_text(f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers={version}, prodvers={version}, mask=0x3f,
                    flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('FileDescription', 'Stream to Sonos'),
    StringStruct('FileVersion', '{VERSION}'),
    StringStruct('InternalName', 'Stream to Sonos'),
    StringStruct('OriginalFilename', 'Stream to Sonos.exe'),
    StringStruct('ProductName', 'Stream to Sonos'),
    StringStruct('ProductVersion', '{VERSION}')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
""", encoding="utf-8")

packages = (
    "appdirs", "certifi", "charset-normalizer", "idna", "ifaddr", "lameenc",
    "lxml", "pillow", "pyaudiowpatch", "pyinstaller", "pyinstaller-hooks-contrib",
    "pystray", "requests", "six", "soco", "urllib3", "xmltodict",
)
manifest = ["Notices for components distributed with Stream to Sonos", ""]
for name in packages:
    dist = metadata.distribution(name)
    manifest.append(f"{dist.metadata['Name']} {dist.version}")
    for link in dist.metadata.get_all("Project-URL") or []:
        manifest.append(f"  {link}")
    copies = 0
    for entry in dist.files or ():
        if not re.match(r"(?i)^(licen[sc]es?|copying|notice|authors)([._-]|$)", entry.name):
            continue
        path = dist.locate_file(entry)
        if path.is_file():
            shutil.copyfile(path, notices / f"{name}-{entry.name}")
            copies += 1
    if not copies:
        raise RuntimeError(f"No license files found for {name} {dist.version}.")
    manifest.append("")
manifest += [
    f"Python runtime {sys.version.split()[0]}: https://www.python.org/downloads/",
    "pystray source and license: https://github.com/moses-palmer/pystray/tree/v0.19.5",
    "LAME source: https://lame.sourceforge.io/",
    "Inno Setup installer engine: https://jrsoftware.org/inno-license.txt",
    "Run this application from the repository source to use compatible replacement Python libraries.",
]
python_license = Path(sys.base_prefix) / "LICENSE.txt"
if not python_license.is_file():
    raise FileNotFoundError(f"Python runtime license not found: {python_license}")
shutil.copyfile(python_license, notices / "python-LICENSE.txt")
(notices / "Third-party.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
