"""Check the GitHub Pages build without making network requests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_pages import build


class PagesBuildTests(unittest.TestCase):
    def test_artifact_contains_only_browser_runtime(self):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            build(output)
            expected = {
                ".nojekyll", "index.html", "client.js", "style.css", "browser-worker.js",
                "python/conversion.py", "python/geometry.py", "python/palette.py",
                "python/browser-api.py",
            }
            files = {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()}
            self.assertEqual(files, expected)
            index = (output / "index.html").read_text(encoding="utf-8")
            for value in ("app-token", "printables:app", "__VERSION__", 'href="/', 'src="/'):
                self.assertNotIn(value, index)
            self.assertIn('src="client.js"', index)

    def test_verification_value_is_rendered_and_can_be_removed(self):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            build(output, 'preview"<&')
            self.assertIn(
                '<meta name="printables:app" content="preview&quot;&lt;&amp;">',
                (output / "index.html").read_text(encoding="utf-8"),
            )
            build(output)
            self.assertNotIn("printables:app", (output / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
