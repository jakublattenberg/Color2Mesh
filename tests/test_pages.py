"""Check the branch-root GitHub Pages entry point."""
import hashlib
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from conversion import PUBLIC_VERSION, VERSION
from messages import ERRORS


class PagesBuildTests(unittest.TestCase):
    def test_printables_verification_is_in_the_static_head(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        proof = '<meta name="printables:app" content="https://www.printables.com/app/XRVOKZd">'
        self.assertEqual(index.count('name="printables:app"'), 1)
        self.assertIn(proof, index.split("<head>", 1)[1].split("</head>", 1)[0])

    def test_site_serves_assets_under_the_project_subpath(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        base = "https://example.github.io/Color2Mesh/"
        assets = [url for url in re.findall(r'(?:href|src)="([^"]+)"', index) if not urlsplit(url).scheme]
        self.assertIn("web/client.js", assets)
        offline = (ROOT / "offline.js").read_text(encoding="utf-8")
        for script in ("web/updates.js", "web/workspace.js", "web/masks.js", "web/corners.js", "web/crop.js", "web/releases.js"):
            self.assertIn(script, assets)
            self.assertIn(f"'{script}'", offline)
        worker = (ROOT / "web/browser-worker.js").read_text(encoding="utf-8")
        self.assertIn("'footprint.py'", offline)
        self.assertIn("'masks.py'", offline)
        self.assertIn("'../masks.py'", worker)
        self.assertIn("'../footprint.py'", worker)
        self.assertIn("web/i18n.js", assets)
        self.assertIn("web/style.css", assets)
        self.assertIn("web/color2mesh-logo.png", assets)
        for asset in assets:
            path = urlsplit(urljoin(base, asset)).path
            self.assertTrue(path.startswith("/Color2Mesh/"), asset)
            self.assertTrue((ROOT / path.removeprefix("/Color2Mesh/")).is_file(), asset)
        self.assertEqual((ROOT / ".nojekyll").read_bytes(), b"")

    def test_local_icons_survive_label_translation(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        sprite = re.search(r'<svg class="icon-sprite".*?</svg>', index, re.S)
        self.assertIsNotNone(sprite)
        groups = ElementTree.fromstring(sprite.group()).findall(".//{*}g")
        icons = {group.attrib["id"] for group in groups}
        self.assertEqual(len(icons), len(groups))
        self.assertTrue(all(len(group) for group in groups))
        controls = re.findall(r'<[^>]+\bdata-icon="[^"]+"[^>]*>', index)
        self.assertTrue(controls)
        for tag in controls:
            # setLanguage replaces textContent on the element carrying data-i18n.
            self.assertNotIn('data-i18n="', tag)
            name = re.search(r'data-icon="([^"]+)"', tag).group(1)
            self.assertIn("icon-" + name, icons)
        offline = (ROOT / "offline.js").read_text(encoding="utf-8")
        self.assertIn("'web/data/LUCIDE-LICENSE.txt'", offline)
        self.assertTrue((ROOT / "web/data/LUCIDE-LICENSE.txt").is_file())

    def test_static_entry_matches_conversion_version(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<span class="version" data-build="{VERSION}">{PUBLIC_VERSION}</span>', index)
        dialog = index.split('<dialog id="slicerDialog"', 1)[1].split('</dialog>', 1)[0]
        self.assertNotIn("slicerBuild", dialog)
        self.assertNotIn(VERSION, dialog)
        offline = (ROOT / "offline.js").read_text(encoding="utf-8")
        self.assertIn(f"'color2mesh-{VERSION}'", offline)
        self.assertIn("'web/color2mesh-logo.png'", offline)
        self.assertNotIn('name="app-token"', index)
        self.assertIn("<!-- Local app token -->", index)
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', index).group(1)
        self.assertIn("style-src 'self'", csp)
        self.assertIn("connect-src 'self' https://slicer.printables.com/import;", csp)
        forms = re.search(r"form-action ([^;]+)", csp).group(1).split()
        self.assertCountEqual(forms, ["'self'", "https://slicer.printables.com/import",
                                      "https://slicer.printables.com/import/error", "https://www.printables.com/slice"])
        self.assertIn('action="https://slicer.printables.com/import" method="post" enctype="multipart/form-data"', index)
        self.assertIn("frame-src 'none'", csp)
        self.assertNotIn("'unsafe-inline'", csp)

    def test_browser_pillow_comes_from_the_verified_local_wheel(self):
        worker = (ROOT / "web/browser-worker.js").read_text(encoding="utf-8")
        offline = (ROOT / "offline.js").read_text(encoding="utf-8")
        wheel = "web/vendor/pillow-13.0.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl"
        self.assertIn(wheel.removeprefix("web/"), worker)
        self.assertIn(wheel, offline)
        self.assertEqual(hashlib.sha256((ROOT / wheel).read_bytes()).hexdigest(),
                         "525cd264da2a0612b969d131b01eb9ca4c679fc47e8004aa34247a4df078775d")

    def test_localization_keys_cover_markup_and_backend_errors(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        catalogue = (ROOT / "web/i18n.js").read_text(encoding="utf-8")
        labels = set(re.findall(r'data-i18n(?:-[a-z-]+)?="(\w+)"', index))
        translated = set(re.findall(r"^\s+(\w+): \['[^']+', '[^']+'\]", catalogue, re.M))
        self.assertTrue(labels)
        self.assertEqual((labels | ERRORS.keys()) - translated, set())


if __name__ == "__main__":
    unittest.main(verbosity=2)
