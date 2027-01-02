"""Verify project files restore editing across separate conversion sessions."""
import io
import base64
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

    def test_crop_round_trip_keeps_original_and_export(self):
        source_id = self.source["id"]
        crop = {"x": 1, "y": 2, "width": 18, "height": 24, "aspect": "3:4"}
        settings = dict(self.settings, width=9, height=12, smooth=False)
        preview = self.preview(self.session, source_id, crop=crop, includeOriginal=True, settings=settings)
        with Image.open(io.BytesIO(self.original)) as full:
            expected = full.crop((1, 2, 19, 26)).convert("RGB")
        with Image.open(io.BytesIO(base64.b64decode(preview["original"]))) as actual:
            self.assertEqual(actual.size, (18, 24))
            self.assertEqual(actual.tobytes(), expected.tobytes())
        self.assertEqual(preview["stats"]["grid"], [18, 24])
        project = {
            "crop": crop, "settings": settings, "edits": [], "palette": self.rows,
            "view": dict(self.view, autoPalette=False, backPinned=True),
        }
        saved = self.session.request("save-project", {"sourceId": source_id, "project": project})
        self.assertEqual(open_project(saved.data)[1], self.original)
        fresh = ConversionSession()
        restored = fresh.open_project(saved.data)
        self.assertEqual(restored["project"]["crop"], crop)
        self.assertFalse(restored["project"]["view"]["autoPalette"])
        self.assertTrue(restored["project"]["view"]["backPinned"])
        self.assertEqual(restored["preview"]["original"], preview["original"])
        for fmt in ("png", "3mf"):
            def export(session, result):
                return session.request("export", {"previewId": result["id"], "format": fmt}).data
            with self.subTest(format=fmt):
                before, after = export(self.session, preview), export(fresh, restored["preview"])
                if fmt == "png":
                    self.assertEqual(before, after)
                else:
                    with zipfile.ZipFile(io.BytesIO(before)) as a, zipfile.ZipFile(io.BytesIO(after)) as b:
                        self.assertEqual(a.read("3D/3dmodel.model"), b.read("3D/3dmodel.model"))
        full = self.preview(fresh, restored["source"]["id"], crop=None)
        self.assertEqual(full["image"], self.preview(self.session, source_id)["image"])

    def test_rounded_crop_restores_independent_radii_and_preview(self):
        crop = {"x": 1, "y": 2, "width": 18, "height": 24, "aspect": "3:4"}
        settings = dict(self.settings, width=9, height=12, cornersLinked=False,
                        cornerRadii=[7.75, 1.25, 4, 3])
        source_id = self.source["id"]
        preview = self.preview(self.session, source_id, crop=crop, settings=settings)
        project = {"crop": crop, "settings": settings, "edits": [], "palette": self.rows,
                   "view": dict(self.view, autoPalette=False, backPinned=True)}
        saved = self.session.request("save-project", {"sourceId": source_id, "project": project})
        restored = ConversionSession().open_project(saved.data)
        self.assertEqual(open_project(saved.data)[1], self.original)
        self.assertEqual(restored["project"]["crop"], crop)
        self.assertEqual(restored["preview"]["settings"], settings)
        self.assertEqual(restored["preview"]["image"], preview["image"])

    def test_crop_detection_and_rejection_of_bad_rectangles(self):
        def detect(crop):
            return self.session.request("palette", {"sourceId": self.source["id"], "crop": crop})["palette"]

        self.assertEqual(detect(dict(x=5, y=6, width=8, height=10)), ["#000000"])
        self.assertEqual(detect(dict(x=41, y=27, width=1, height=1)), ["#FFFFFF"])
        self.assertEqual(detect(None), self.source["palette"])
        for bad in [False, {}, {"x": -1}, {"y": -2}, {"x": True},
                    {"width": 0}, {"width": 1.5}, {"height": 29}, {"x": 42}]:
            with self.subTest(value=bad), self.assertRaises(UserError):
                detect(dict({"x": 0, "y": 0, "width": 1, "height": 1}, **bad) if bad else bad)

    def test_filament_adaptation_ignores_pixels_outside_the_crop(self):
        image = Image.new("RGB", (240, 40), "#00FF00")
        image.paste("#FF0000", (0, 0, 20, 40))
        image.paste("#0000FF", (20, 0, 40, 40))
        raw = io.BytesIO()
        image.save(raw, format="PNG")
        source = self.session.upload(raw.getvalue(), "stripes.png")
        args = {
            "action": "adapt", "sourceId": source["id"], "count": 2, "fixed": [],
            "candidates": ["#0000FF", "#FF0000", "#00FF00"],
        }
        self.assertIn("#00FF00", self.session.request("filaments", args)["colors"])
        args["crop"] = dict(x=0, y=0, width=40, height=40)
        self.assertEqual(set(self.session.request("filaments", args)["colors"]), {"#0000FF", "#FF0000"})

    def test_slicer_export_omits_source_name_without_renaming_local_export(self):
        preview = self.preview(self.session, self.source["id"])
        for shared, title in [(True, "Color2Mesh"), (False, Path(self.source["name"]).stem)]:
            result = self.session.request("export", {
                "previewId": preview["id"], "format": "3mf", "forSlicer": shared,
            })
            with zipfile.ZipFile(io.BytesIO(result.data)) as archive:
                model = archive.read("3D/3dmodel.model").decode()
                self.assertIn(f'<metadata name="Title">{title}</metadata>', model)
                self.assertEqual(archive.read("Metadata/thumbnail.png"), base64.b64decode(preview["image"]))
                if shared:
                    self.assertNotIn(Path(self.source["name"]).stem, model)

    def test_round_trip_restores_source_edits_view_and_export(self):
        baseline = self.preview(self.session, self.source["id"])
        edited = self.preview(self.session, self.source["id"], paint={
            "x": .2, "y": .4, "from": "#191919", "to": "#C22136", "mode": "region",
        })
        history = edited["stats"]["recolor"]["edits"]
        self.assertEqual(len(history), 1)
        self.assertNotEqual(baseline["image"], edited["image"])
        project = {
            "settings": self.settings, "palette": self.rows, "edits": history,
            "view": dict(self.view, detectionMode="vivid", preserveRegions=False,
                         detectionOptions={"rareStrength": 0, "noiseGuard": False},
                         appliedDetectionMode="vivid",
                         appliedDetectionOptions={"rareStrength": 12, "noiseGuard": True}),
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
        self.assertTrue(demo["hasAlpha"])
        self.assertTrue(name.endswith(".png"))
        with Image.open(io.BytesIO(original)) as image:
            self.assertEqual(image.size, (demo["width"], demo["height"]))
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.getchannel("A").getextrema(), (0, 255))

    def test_merge_selection_toggles_and_batch_restores_from_project(self):
        baseline = self.preview(self.session, self.source["id"])
        key = baseline["id"]
        left, right = {"x": .2, "y": .4}, {"x": .75, "y": .4}

        def toggle(selection, point):
            return self.session.request("select-regions", {
                "previewId": key, "selection": selection, "point": point,
            })

        first = toggle([], left)
        self.assertEqual(len(first["selection"]), 1)
        self.assertEqual(toggle(first["selection"], left), {"selection": [], "overlay": None})
        both = toggle(first["selection"], right)
        self.assertEqual(len(both["selection"]), 2)
        overlay = Image.open(io.BytesIO(base64.b64decode(both["overlay"])))
        preview = Image.open(io.BytesIO(base64.b64decode(baseline["image"])))
        self.assertEqual(overlay.size, preview.size)
        for point in (left, right):
            self.assertGreater(overlay.getpixel((int(point["x"]*overlay.width),
                                                 int(point["y"]*overlay.height)))[3], 0)
        self.assertEqual(overlay.getpixel((0, 0))[3], 0)

        merged = self.preview(self.session, self.source["id"], paint={
            "mode": "merge", "to": "#C22136", "regions": both["selection"],
        })
        history = merged["stats"]["recolor"]["edits"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["regions"], both["selection"])
        self.assertEqual([m["color"] for m in merged["stats"]["materials"]], ["#F0F0F0", "#C22136"])
        saved = self.session.request("save-project", {"sourceId": self.source["id"], "project": {
            "settings": self.settings, "palette": self.rows, "edits": history,
            "view": dict(self.view, paintMode="merge"),
        }})
        fresh = ConversionSession()
        restored = fresh.open_project(saved.data)
        self.assertEqual(restored["project"]["edits"], history)
        self.assertEqual(restored["project"]["view"]["paintMode"], "merge")
        self.assertEqual(restored["preview"]["image"], merged["image"])
        self.assertEqual(restored["preview"]["stats"], merged["stats"] | {
            "recolor": merged["stats"]["recolor"] | {"changed": False},
        })
        undone = self.preview(fresh, restored["source"]["id"], region_edits=history[:-1])
        self.assertEqual(undone["image"], baseline["image"])
        before = self.session.request("export", {"previewId": merged["id"], "format": "3mf"}).data
        after = fresh.request("export", {"previewId": restored["preview"]["id"], "format": "3mf"}).data
        with zipfile.ZipFile(io.BytesIO(before)) as a, zipfile.ZipFile(io.BytesIO(after)) as b:
            self.assertEqual(a.read("3D/3dmodel.model"), b.read("3D/3dmodel.model"))

    def test_detection_preferences_are_validated_without_replacing_saved_colours(self):
        from project import checked_view
        for key in ("detectionOptions", "appliedDetectionOptions"):
            for bad in (None, [], {"rareStrength": False}, {"rareStrength": 6}, {"noiseGuard": 1}, {"unknown": 4}):
                with self.subTest(key=key, bad=bad), self.assertRaises(UserError):
                    checked_view({key: bad})
        with self.assertRaises(UserError):
            checked_view({"appliedDetectionMode": "invalid"})
        self.assertEqual(checked_view(dict(detectionOptions={"rareStrength": 4}))["detectionOptions"],
                         dict(rareStrength=4, noiseGuard=True))

    def test_old_project_version_still_opens(self):
        project = {
            "format": FORMAT, "version": 1, "imageName": "Vzor.png",
            "settings": self.settings, "palette": self.rows, "edits": [], "view": self.view,
        }
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr(MANIFEST, json.dumps(project))
            archive.writestr(IMAGE, self.original)
        restored = self.session.open_project(data.getvalue())
        self.assertEqual(restored["preview"]["settings"], self.settings)
        self.assertEqual(restored["project"]["palette"], self.rows)

    def test_pixel_edit_and_style_restore_with_automatic_pitch(self):
        settings = dict(self.settings, style="geometric", autoPitch=True)
        self.settings = settings
        edited = self.preview(self.session, self.source["id"], paint={
            "x": .5, "y": .4, "to": "#C22136", "mode": "pixel",
        })
        self.assertEqual(edited["settings"]["pitch"], settings["nozzle"])
        edits = edited["stats"]["recolor"]["edits"]
        self.assertEqual(len(edits), 1)
        saved = self.session.request("save-project", {"sourceId": self.source["id"], "project": {
            "settings": edited["settings"], "palette": self.rows, "edits": edits,
            "view": dict(self.view, paintMode="pixel", zoom=12),
        }})
        restored = ConversionSession().open_project(saved.data)
        self.assertEqual(restored["project"]["view"]["zoom"], 12)
        self.assertEqual(restored["project"]["view"]["paintMode"], "pixel")
        self.assertEqual(restored["project"]["edits"], edits)
        self.assertEqual(restored["preview"]["settings"], edited["settings"])
        self.assertEqual(restored["preview"]["image"], edited["image"])

    def test_rejects_bad_archive_unsupported_version_and_oversized_manifest(self):
        with self.assertRaisesRegex(UserError, "poškozený"):
            self.session.open_project(b"not a zip file")
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_BZIP2) as archive:
            archive.writestr(MANIFEST, json.dumps({"format": FORMAT, "version": 4}))
            archive.writestr(IMAGE, self.original)
        with self.assertRaisesRegex(UserError, "poškozený"):
            self.session.open_project(data.getvalue())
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
