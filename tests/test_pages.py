"""Check the branch-root GitHub Pages entry point."""
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from conversion import VERSION


class PagesBuildTests(unittest.TestCase):
    def test_site_serves_assets_under_the_project_subpath(self):
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        base = "https://example.github.io/Color2Mesh/"
        assets = [url for url in re.findall(r'(?:href|src)="([^"]+)"', index) if not urlsplit(url).scheme]
        self.assertIn("web/client.js", assets)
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
