import gzip
import hashlib
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "build_repository.py"


class BuildRepositoryTests(unittest.TestCase):
    def test_builds_kodi_repository_and_skin_packages(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "dist"
            stale_package = (
                output
                / "site"
                / "skin.shortfuse2"
                / "skin.shortfuse2-0.1.0.zip"
            )
            stale_package.parent.mkdir(parents=True)
            stale_package.write_bytes(b"stale package")
            subprocess.run(
                [sys.executable, str(BUILDER), "--output", str(output)],
                check=True,
                cwd=ROOT,
            )

            repository_zip = output / "repository.m4ddh4dder.skin-1.0.0.zip"
            skin_zip = (
                output
                / "site"
                / "skin.shortfuse2"
                / "skin.shortfuse2-0.2.0.zip"
            )
            self.assertTrue(repository_zip.is_file())
            self.assertTrue(skin_zip.is_file())
            self.assertFalse(stale_package.exists())

            with zipfile.ZipFile(repository_zip) as archive:
                self.assertIn(
                    "repository.m4ddh4dder.skin/addon.xml", archive.namelist()
                )
                repository_xml = ET.fromstring(
                    archive.read("repository.m4ddh4dder.skin/addon.xml")
                )
            self.assertEqual(
                repository_xml.get("id"), "repository.m4ddh4dder.skin"
            )
            repository_dir = repository_xml.find(
                "./extension[@point='xbmc.addon.repository']/dir"
            )
            self.assertIsNotNone(repository_dir)
            self.assertEqual(
                repository_dir.findtext("info"),
                "https://m4ddh4dder.github.io/skin/addons.xml.gz",
            )
            self.assertEqual(
                repository_dir.findtext("checksum"),
                "https://m4ddh4dder.github.io/skin/addons.xml.gz.sha256",
            )
            self.assertEqual(
                repository_dir.findtext("datadir"),
                "https://m4ddh4dder.github.io/skin",
            )

            with zipfile.ZipFile(skin_zip) as archive:
                self.assertIn("skin.shortfuse2/addon.xml", archive.namelist())
                skin_xml = ET.fromstring(archive.read("skin.shortfuse2/addon.xml"))
                home_xml = ET.fromstring(
                    archive.read("skin.shortfuse2/xml/Home.xml")
                )
            self.assertEqual(skin_xml.get("id"), "skin.shortfuse2")
            menu = next(
                control
                for control in home_xml.findall("./controls/control")
                if control.get("id") == "9000"
            )
            self.assertEqual(menu.findtext("orientation"), "horizontal")
            shelves = [
                control
                for control in home_xml.findall("./controls/control")
                if control.get("id") in {"9200", "9210", "9220"}
            ]
            self.assertEqual(
                [control.findtext("content") for control in shelves],
                [
                    "videodb://movies/titles/",
                    "videodb://tvshows/titles/",
                    "musicdb://albums/",
                ],
            )
            self.assertTrue(
                all(control.find("content").get("limit") == "8" for control in shelves)
            )

            site = output / "site"
            index = ET.parse(site / "addons.xml").getroot()
            self.assertEqual(
                [addon.get("id") for addon in index.findall("addon")],
                ["skin.shortfuse2"],
            )
            compressed_index = (site / "addons.xml.gz").read_bytes()
            self.assertEqual(gzip.decompress(compressed_index), (site / "addons.xml").read_bytes())
            expected_checksum = hashlib.sha256(compressed_index).hexdigest()
            self.assertEqual(
                (site / "addons.xml.gz.sha256").read_text(encoding="ascii").strip(),
                expected_checksum,
            )


if __name__ == "__main__":
    unittest.main()
