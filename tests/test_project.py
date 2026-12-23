"""Verify project files restore editing across separate conversion sessions."""
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

from PIL import Image, ImageDraw, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conversion import ConversionSession
from messages import UserError
from project import FORMAT, IMAGE, MANIFEST, MAX_MANIFEST, open_project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        image = Image.new("RGB", (42, 28), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((4, 5, 14, 17), fill="black")
        draw.rectangle((27, 8, 37, 21), fill="black")
        data = io.BytesIO()
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Description", "Metadata preserved in the original PNG.")
        image.save(data, format="PNG", pnginfo=metadata)
        self.original = data.getvalue()
        self.session = ConversionSession()
        self.source = self.session.upload(self.original, "Vzor č. 2.png")
        self.rows = [
            {"source": "#FFFFFF", "target": "#F0F0F0", "name": "Bílý PLA", "label": "white", "number": 1},
            {"source": "#000000", "target": "#191919", "name": "Černý PLA"},
            {"source": "#FF0000", "target": "#C22136", "name": "Červený PLA"},
        ]
        self.names = {row["target"]: row["name"] for row in self.rows}
        self.settings = {
            "width": 135.5, "height": 58.2, "thickness": 2.4, "depth": .8,
            "pitch": .25, "nozzle": .6, "minArea": .1, "smooth": True,
            "orientation": "up", "backColor": "#F0F0F0",
        }
        self.view = {
            "demo": False, "lockAspect": False, "autoIsland": False, "paintOpen": True,
            "mode": "original", "paintMode": "region", "paintTarget": "#C22136",
            "count": "3", "preset": "", "detailPreset": "fine", "zoom": 2.1,
        }

    def preview(self, session, source_id, **options):
        return session.request("preview", {
            "sourceId": source_id, "sourcePalette": [row["source"] for row in self.rows],
            "targetPalette": [row["target"] for row in self.rows], "names": self.names,
            "settings": self.settings, **options,
        })

    def test_round_trip_restores_source_edits_view_and_export(self):
        baseline = self.preview(self.session, self.source["id"])
        edited = self.preview(self.session, self.source["id"], paint={
            "x": .2, "y": .4, "from": "#191919", "to": "#C22136", "mode": "region",
        })
        history = edited["stats"]["recolor"]["edits"]
        self.assertEqual(len(history), 1)
        self.assertNotEqual(baseline["image"], edited["image"])
        project = {
            "settings": self.settings, "palette": self.rows, "edits": history, "view": self.view,
        }
        saved = self.session.request("save-project", {"sourceId": self.source["id"], "project": project})
        with zipfile.ZipFile(io.BytesIO(saved.data)) as archive:
            self.assertEqual(archive.read(IMAGE), self.original)

        fresh = ConversionSession()
        restored = fresh.open_project(saved.data)
        self.assertEqual(restored["project"], project)
        source = restored["source"]
        self.assertNotEqual(source["id"], self.source["id"])
        self.assertEqual(source["name"], self.source["name"])
        self.assertEqual(source["original"], self.source["original"])
        preview = restored["preview"]
        self.assertNotEqual(preview["id"], edited["id"])
        self.assertEqual(preview["image"], edited["image"])
        self.assertEqual(preview["settings"], self.settings)
        self.assertEqual(preview["stats"]["materials"], edited["stats"]["materials"])
        for operation, before_id, after_id in (
            ("png", edited["id"], preview["id"]), ("3mf", edited["id"], preview["id"]),
        ):
            before = self.session.request("export", {"previewId": before_id, "format": operation}).data
            after = fresh.request("export", {"previewId": after_id, "format": operation}).data
            if operation == "png":
                self.assertEqual(before, after)
            else:
                # 3MF ZIP entry timestamps can differ across sessions.
                with zipfile.ZipFile(io.BytesIO(before)) as a, zipfile.ZipFile(io.BytesIO(after)) as b:
                    self.assertEqual(a.namelist(), b.namelist())
                    self.assertEqual([a.read(name) for name in a.namelist()],
                                     [b.read(name) for name in b.namelist()])
        undone = self.preview(fresh, source["id"], region_edits=history[:-1])
        self.assertEqual(undone["image"], baseline["image"])

    def test_demo_can_be_saved_without_an_uploaded_file(self):
        demo = self.session.request("demo", {})
        data = self.session.request("save-project", {
            "sourceId": demo["id"],
            "project": {"settings": {}, "palette": self.rows, "edits": [], "view": {"demo": True}},
        }).data
        project, original, name = open_project(data)
        self.assertTrue(project["view"]["demo"])
        self.assertEqual(name, demo["name"])
        with Image.open(io.BytesIO(original)) as image:
            self.assertEqual(image.size, (demo["width"], demo["height"]))

    def test_rejects_bad_archive_unsupported_version_and_oversized_manifest(self):
        with self.assertRaisesRegex(UserError, "poškozený"):
            self.session.open_project(b"not a zip file")
        for manifest, key in (
            (json.dumps({"format": FORMAT, "version": 999}), "projectVersion"),
            (" " * (MAX_MANIFEST + 1), "projectTooLarge"),
        ):
            with self.subTest(key=key):
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr(MANIFEST, manifest)
                    archive.writestr(IMAGE, self.original)
                with self.assertRaises(UserError) as error:
                    self.session.open_project(data.getvalue())
                self.assertEqual(error.exception.key, key)
        self.assertEqual(len(self.session.sources), 1)
        self.assertFalse(self.session.previews)


if __name__ == "__main__":
    unittest.main()
