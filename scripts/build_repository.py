#!/usr/bin/env python3
"""Build Shortfuse2 add-on packages and the Kodi repository installer ZIP."""

from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SKIN_DIR = ROOT / "skin.shortfuse2"
REPOSITORY_DIR = ROOT / "repository.m4ddh4dder.skin"
ADDON_ID_PATTERN = re.compile(r"^[a-z0-9._-]+$")
VERSION_PATTERN = re.compile(r"^\d+(?:\.\d+)+$")


def parse_addon(addon_dir: Path) -> ET.Element:
    addon_file = addon_dir / "addon.xml"
    if not addon_file.is_file():
        raise ValueError(f"Missing add-on metadata: {addon_file}")
    try:
        addon = ET.parse(addon_file).getroot()
    except ET.ParseError as error:
        raise ValueError(f"Invalid XML in {addon_file}: {error}") from error

    addon_id = addon.get("id", "")
    version = addon.get("version", "")
    if not ADDON_ID_PATTERN.fullmatch(addon_id):
        raise ValueError(f"Invalid add-on ID in {addon_file}: {addon_id!r}")
    if not VERSION_PATTERN.fullmatch(version):
        raise ValueError(f"Invalid add-on version in {addon_file}: {version!r}")
    return addon


def validate_skin(addon: ET.Element) -> None:
    if addon.get("id") != "skin.shortfuse2":
        raise ValueError("Skin add-on ID must be skin.shortfuse2")

    gui_import = addon.find("./requires/import[@addon='xbmc.gui']")
    if gui_import is None or gui_import.get("version") != "5.17.0":
        raise ValueError("Skin must require Kodi 21's xbmc.gui 5.17.0 interface")

    resolution = addon.find("./extension[@point='xbmc.gui.skin']/res")
    if (
        resolution is None
        or resolution.get("width") != "1920"
        or resolution.get("height") != "1080"
        or resolution.get("aspect") != "16:9"
    ):
        raise ValueError("Skin must declare a 1920x1080 16:9 resolution")

    xml_dir = SKIN_DIR / "xml"
    screen_files = sorted(xml_dir.glob("*.xml"))
    if not screen_files:
        raise ValueError(f"No skin screens found in {xml_dir}")
    for screen_file in screen_files:
        try:
            ET.parse(screen_file)
        except ET.ParseError as error:
            raise ValueError(f"Invalid skin XML in {screen_file}: {error}") from error


def write_addon_zip(addon_dir: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for path in sorted(addon_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(addon_dir.parent).as_posix())


def repository_index(skin_addon: ET.Element) -> bytes:
    index = ET.Element("addons")
    index.append(copy.deepcopy(skin_addon))
    ET.indent(index, space="  ")
    return ET.tostring(index, encoding="utf-8", xml_declaration=True) + b"\n"


def build(output_dir: Path) -> tuple[Path, Path]:
    output_dir = output_dir.resolve()
    for source_dir in (SKIN_DIR.resolve(), REPOSITORY_DIR.resolve()):
        if output_dir == source_dir or source_dir in output_dir.parents:
            raise ValueError(
                f"Output directory must not be inside add-on source: {source_dir}"
            )

    skin_addon = parse_addon(SKIN_DIR)
    validate_skin(skin_addon)
    repository_addon = parse_addon(REPOSITORY_DIR)
    if repository_addon.get("id") != "repository.m4ddh4dder.skin":
        raise ValueError("Repository add-on ID must be repository.m4ddh4dder.skin")

    skin_id = skin_addon.attrib["id"]
    skin_version = skin_addon.attrib["version"]
    repo_id = repository_addon.attrib["id"]
    repo_version = repository_addon.attrib["version"]

    site_dir = output_dir / "site"
    package_dir = site_dir / skin_id
    package_dir.mkdir(parents=True, exist_ok=True)
    skin_zip = package_dir / f"{skin_id}-{skin_version}.zip"
    for stale_package in package_dir.glob(f"{skin_id}-*.zip"):
        if stale_package != skin_zip:
            stale_package.unlink()
    write_addon_zip(SKIN_DIR, skin_zip)

    index_bytes = repository_index(skin_addon)
    (site_dir / "addons.xml").parent.mkdir(parents=True, exist_ok=True)
    (site_dir / "addons.xml").write_bytes(index_bytes)
    compressed_index = gzip.compress(index_bytes, compresslevel=9, mtime=0)
    compressed_path = site_dir / "addons.xml.gz"
    compressed_path.write_bytes(compressed_index)
    checksum = hashlib.sha256(compressed_index).hexdigest()
    (site_dir / "addons.xml.gz.sha256").write_text(checksum + "\n", encoding="ascii")

    installer_zip = output_dir / f"{repo_id}-{repo_version}.zip"
    write_addon_zip(REPOSITORY_DIR, installer_zip)
    return installer_zip, skin_zip


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "dist",
        help="output directory (default: dist/)",
    )
    args = parser.parse_args()

    try:
        installer_zip, skin_zip = build(args.output.resolve())
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1

    print(f"Repository installer: {installer_zip}")
    print(f"Skin package: {skin_zip}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
