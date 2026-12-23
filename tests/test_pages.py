"""Check the branch-root GitHub Pages entry point."""
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from conversion import VERSION
from messages import ERRORS


class PagesBuildTests(unittest.TestCase):
    def test_site_serves_assets_under_the_project_subpath(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        base = "https://example.github.io/Color2Mesh/"
        assets = [url for url in re.findall(r'(?:href|src)="([^"]+)"', index) if not urlsplit(url).scheme]
        self.assertIn("web/client.js", assets)
        self.assertIn("web/i18n.js", assets)
        self.assertIn("web/style.css", assets)
        for asset in assets:
            path = urlsplit(urljoin(base, asset)).path
            self.assertTrue(path.startswith("/Color2Mesh/"), asset)
            self.assertTrue((ROOT / path.removeprefix("/Color2Mesh/")).is_file(), asset)
        self.assertEqual((ROOT / ".nojekyll").read_bytes(), b"")

    def test_static_entry_matches_conversion_version(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<span class="version">v{VERSION}</span>', index)
        self.assertNotIn('name="app-token"', index)
        self.assertIn("<!-- Local app token -->", index)

    def test_localization_keys_cover_markup_and_backend_errors(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        catalogue = (ROOT / "web/i18n.js").read_text(encoding="utf-8")
        labels = set(re.findall(r'data-i18n(?:-[a-z-]+)?="(\w+)"', index))
        translated = set(re.findall(r"^\s+(\w+): \['[^']+', '[^']+'\]", catalogue, re.M))
        self.assertTrue(labels)
        self.assertEqual((labels | ERRORS.keys()) - translated, set())


if __name__ == "__main__":
    unittest.main(verbosity=2)
