"""Verify perceptual matching, catalog data, and the conversion round trip."""

import io
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image, ImageDraw

from color_distance import ciede2000
from conversion import ConversionSession, Source
from filaments import adapt_colors, match_colors
from messages import UserError


class FilamentTests(unittest.TestCase):
    def test_reference_delta_e(self):
        source = [[50, 2.6772, -79.7751], [50, 0, 0], [50, -0.001, 2.49]]
        target = [[50, 0, -82.7485], [50, -1, 2], [50, 0.0009, -2.49]]
        np.testing.assert_allclose(ciede2000(source, target), [2.0425, 2.3669, 4.8045], atol=0.00005)
        np.testing.assert_allclose(ciede2000(source, target), ciede2000(target, source))
        np.testing.assert_allclose(ciede2000(source, source), 0)

    def test_unique_assignment_respects_locks_and_existing_merges(self):
        source = ["#111111", "#222222", "#333333", "#AAAABB"]
        target = ["#111111", "#222222", "#222222", "#AAAAAA"]
        locked = [False, False, False, True]
        candidates = ["#111111", "#222222", "#AAAAAA", "#222223"]
        colors = match_colors(source, target, locked, candidates)
        self.assertEqual(len(set(colors)), 3)
        self.assertEqual(colors[1], colors[2])
        self.assertEqual(colors[-1], "#AAAAAA")
        with self.assertRaisesRegex(UserError, "2 různých odstínů"):
            match_colors(source, target, locked, ["#111111", "#111111", "#AAAAAA"])
        with self.assertRaises(UserError):
            match_colors(source, target, locked, ["#XYZ123", "#222222"])

    def test_adapt_chooses_image_colors_and_keeps_fixed_slot(self):
        image = Image.new("RGB", (36, 24), "#222222")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 11, 23), fill="#EE4411")
        draw.rectangle((12, 0, 23, 23), fill="#22AAFF")
        candidates = ["#EE4411", "#22AAFF", "#222222", "#00AA00", "#FFFFFF"]
        fixed = [{"source": "#222222", "target": "#222222"}]
        self.assertEqual(set(adapt_colors(image, 3, fixed, candidates)), {"#EE4411", "#22AAFF"})
        self.assertEqual(set(adapt_colors(image, 3, fixed * 2, candidates)), {"#EE4411", "#22AAFF"})
        with self.assertRaises(UserError) as error:
            adapt_colors(image, 2, [{"source": color, "target": color} for color in candidates[:3]], candidates)
        self.assertEqual(error.exception.key, "filamentLocks")
        with self.assertRaises(UserError) as error:
            adapt_colors(image, 9, fixed * 2, candidates)
        self.assertEqual(error.exception.key, "filamentLockSlots")

    def test_catalog_includes_supported_brands_and_no_assets(self):
        catalog = Path(__file__).resolve().parents[1] / "web/data/filaments.json"
        data = json.loads(catalog.read_text(encoding="utf-8"))
        records = data["records"]
        self.assertEqual(data["license"], "MIT")
        self.assertEqual({row["brand"].lower() for row in records}, {
            "anycubic", "aurapol", "bambu lab", "creality", "elegoo", "esun 3d",
            "fiberlogy", "panchroma", "polymaker", "prusament", "snapmaker", "sunlu",
        })
        self.assertEqual({row["brand"].lower() for row in records if row["material"]=="PETG"},
                         {row["brand"].lower() for row in records} - {"panchroma"})
        self.assertEqual(len({row["id"] for row in records}), len(records))
        for row in records:
            self.assertEqual(set(row), {"id", "name", "brand", "material", "line", "hex", "finish", "source"})
            self.assertIn(row["material"], {"PLA","PETG"})
            self.assertRegex(row["hex"], r"^#[0-9A-F]{6}$")
            self.assertTrue(row["source"].startswith("https://api.openfilamentdatabase.org/"))

    def test_match_preserves_labels_project_and_export(self):
        session = ConversionSession()
        image = Image.new("RGB", (48, 36), "#FFFFFF")
        ImageDraw.Draw(image).rectangle((4, 8, 24, 28), fill="#000000")
        source = session.register(Source(image, "test.png"))["id"]
        colors = ["#FFFFFF", "#000000"]
        settings = {"width": 48, "height": 36, "thickness": 2, "depth": 1, "smooth": True}
        request = {"sourceId": source, "sourcePalette": colors, "targetPalette": colors, "settings": settings}
        before = session.request("preview", request)
        matched = session.request("filaments", {"action": "match", "source": colors, "target": colors,
                                  "locked": [False, False], "candidates": ["#EEEEEE", "#222222"]})["colors"]
        after = session.request("preview", dict(request, targetPalette=matched))
        np.testing.assert_array_equal(session.previews[before["id"]].labels, session.previews[after["id"]].labels)
        filament = {"id":"own:gray", "brand":"Custom", "name":"Gray", "material":"PLA",
                    "line":"", "finish":"", "source":"", "hex":matched[0]}
        project = {"palette":[{"source": colors[0], "target": matched[0], "filament": filament, "locked": True},
                               {"source": colors[1], "target": matched[1]}], "edits":[], "view":{},
                   "filamentView":{"mode":"library", "limit":2, "setId":"own:set"}, "settings":settings}
        saved = session.request("save-project", {"sourceId":source, "project":project})
        fresh = ConversionSession()
        opened = fresh.open_project(saved.data)
        self.assertEqual(opened["project"]["palette"][0]["filament"], filament)
        self.assertEqual(opened["project"]["filamentView"]["limit"], 2)
        self.assertEqual(opened["project"]["filamentView"]["setId"], "own:set")
        self.assertNotIn("count", opened["project"]["filamentView"])
        self.assertEqual(opened["preview"]["image"], after["image"])
        self.assertTrue(opened["preview"]["stats"]["materials"][-1]["backingOnly"])
        result = fresh.request("export", {"previewId":opened["preview"]["id"], "format":"3mf"})
        with zipfile.ZipFile(io.BytesIO(result.data)) as archive:
            model = ET.fromstring(archive.read("3D/3dmodel.model"))
        shades = {base.get("displaycolor")[:7] for base in model.findall(".//{*}base")}
        self.assertEqual(shades, {"#EEEEEE", "#222222", "#0B0B0A"})
