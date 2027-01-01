"""Regression coverage for the production colour selector and its API boundary."""
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import palette
from conversion import ConversionSession, source_from_bytes
from footprint import footprint
from messages import UserError
from project import FORMAT, MANIFEST, IMAGE


def artwork():
    image = Image.new("RGBA", (96, 96), (13, 250, 240, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, 80, 89), fill="#AD3B49")
    draw.rectangle((12, 20, 43, 48), fill="#527985")
    draw.ellipse((25, 35, 46, 57), fill=(0, 0, 0, 0))
    draw.rectangle((88, 10, 92, 14), fill="#E2AB4D")
    return palette.png_bytes(image)


class DetectionTests(unittest.TestCase):
    def test_masked_pixels_never_enter_spatial_selection(self):
        source = source_from_bytes(artwork(), "alpha.png")
        for options in [dict(outlineType="alpha"),
                        dict(outlineType="alpha", outlineOffset=2, preserveHoles=False),
                        dict(outlineType="rounded", cornerRadii=[7, 12, 0, 4], cornersLinked=False,
                             frameWidth=1)]:
            settings = palette.settings_checked(dict(width=96, height=96, **options))
            image = source.raster(None, settings)
            outline = footprint(settings, image)
            with patch.object(palette, "_k10", side_effect=AssertionError("masked K10")):
                for mode in palette.DETECTION_MODES:
                    for n in (2, 5, None):
                        with self.subTest(options=options, mode=mode, count=n):
                            colours = palette.detect(image, n, mode, outline=outline,
                                                     inset=settings.get("frameWidth", 0))
                            self.assertTrue(1 <= len(colours) <= (n or 9))
                            self.assertNotIn("#0DFAF0", colours)

    def test_exact_order_preserves_isolated_shade(self):
        for size in [(1, 1), (2, 1), (24, 24)]:
            image = Image.new("RGB", size, "#001122")
            image.putpixel((0, 0), (255, 0, 204))
            expected = [palette.hex_color(c) for _, c in sorted(image.getcolors(), reverse=True)]
            for mode in palette.DETECTION_MODES:
                for count in (None, 9):
                    self.assertEqual(palette.detect(image, count, mode), expected)

    def test_isolated_noise_and_connected_accent(self):
        image = Image.new("RGB", (96, 96), "#DDDEDF")
        draw = ImageDraw.Draw(image)
        for i in range(12):
            draw.rectangle((8 * i, 0, 8 * i + 7, 95), fill=(90+i*7, 110+i*7, 100+i*7))
        draw.rectangle((20, 35, 29, 42), fill="#E22222")
        draw.point((70, 50), fill="#0044EE")
        data = palette._Histogram(image, spatial=True)
        guard, rare = data.spatial_weights()
        self.assertEqual(guard[data.bins[data.inverse[50, 70]]], .1)
        self.assertGreater(rare[data.bins[data.inverse[35, 20]]], 0)
        for mode in ("balanced", "graphic", "photo"):
            self.assertNotIn("#0044EE", palette.detect(image, 5, mode))
        self.assertIn("#E22222", palette.detect(image, 5, "vivid"))

    def test_vivid_options_and_bad_payloads(self):
        image = Image.fromarray(np.random.default_rng(16).integers(0, 256, (40, 50, 3), dtype=np.uint8))
        session = ConversionSession()
        source = session.upload(palette.png_bytes(image), "accents.png")
        query = dict(sourceId=source["id"], mode="vivid", count=4)
        default = session.request("palette", query)
        for obj in ({}, {"noiseGuard": True}, {"rareStrength": 8},
                    {"rareStrength": 8, "noiseGuard": True}):
            self.assertEqual(default, session.request("palette", dict(query, detectionOptions=obj)))
        for strength in (0, 4, 8, 12):
            for guard in (True, False):
                options = dict(rareStrength=strength, noiseGuard=guard)
                result = session.request("palette", dict(query, detectionOptions=options))
                self.assertEqual(result["palette"], palette.detect(image, 4, "vivid", detection_options=options))
        for bad in [None, [], 0, "4", {"rareStrength": True}, {"rareStrength": 8.0},
                    {"rareStrength": -4}, {"rareStrength": 2}, {"rareStrength": "8"},
                    {"noiseGuard": 0}, {"noiseGuard": None}, {"noiseGuard": "true"}, {"extra": 1}]:
            with self.subTest(bad=bad), self.assertRaises(UserError) as error:
                session.request("palette", dict(query, detectionOptions=bad))
            self.assertEqual(error.exception.key, "invalidDetectionOptions")

    def test_vivid_controls_leave_other_modes_and_shortcuts_unchanged(self):
        image = Image.fromarray(np.random.default_rng(7).integers(0, 256, (26, 33, 3), dtype=np.uint8))
        options = dict(rareStrength=0, noiseGuard=False)
        for mode in ("balanced", "photo", "graphic"):
            self.assertEqual(palette.detect(image, 5, mode),
                             palette.detect(image, 5, mode, detection_options=options))
        flat = Image.new("RGB", (20, 20), "white")
        flat.putpixel((0, 0), (0, 0, 255))
        self.assertEqual(palette.detect(flat, 5, "vivid", detection_options=options), ["#FFFFFF", "#0000FF"])

    def test_vivid_skips_spatial_options_in_outlines(self):
        image = Image.fromarray(np.random.default_rng(515).integers(0, 256, (40, 40, 3), dtype=np.uint8))
        settings = palette.settings_checked(dict(width=40, height=40, outlineType="rounded",
                                                 cornerRadii=[7]*4, frameWidth=1))
        boundary = footprint(settings, image)
        self.assertIsNotNone(boundary)
        kwargs = dict(outline=boundary, inset=1)
        original = palette.detect(image, 5, "vivid", **kwargs)
        for values in (dict(rareStrength=0, noiseGuard=False), dict(rareStrength=12)):
            self.assertEqual(original, palette.detect(image, 5, "vivid", detection_options=values, **kwargs))

    def test_invalid_queries(self):
        image = Image.new("RGB", (1, 1))
        for value in (0, 1, 10, "5", 2.5, True):
            with self.assertRaises(UserError):
                palette.detect(image, value)
        with self.assertRaises(UserError):
            palette.detect(image, 5, "invalid")

    def test_auto_shares_histogram_and_returns_source_shades(self):
        image = Image.fromarray(np.random.default_rng(42).integers(0, 256, (27, 38, 3), dtype=np.uint8))
        available = {palette.hex_color(c) for _, c in image.getcolors(2000)}
        for mode in palette.DETECTION_MODES:
            with patch.object(palette, "cKDTree", wraps=palette.cKDTree) as tree, \
                    patch.object(palette, "_Histogram", wraps=palette._Histogram) as histogram:
                result = palette.detect(image, None, mode)
                histogram.assert_called_once()
                tree.assert_called_once()
            self.assertTrue(set(result) <= available)
            self.assertEqual(len(result), len(set(result)))
            self.assertEqual(result, palette.detect(image, len(result), mode))

    def test_upload_and_palette_use_the_actual_crop(self):
        image = Image.fromarray(np.random.default_rng(4).integers(0, 256, (26, 35, 3), dtype=np.uint8))
        session = ConversionSession()
        source = session.upload(palette.png_bytes(image), "crop.png")
        self.assertEqual(source["palette"], palette.detect(image))
        crop = dict(x=3, y=4, width=19, height=20)
        for mode in palette.DETECTION_MODES:
            for count in (None, 2, 5):
                query = dict(sourceId=source["id"], count=count, mode=mode, crop=crop)
                self.assertEqual(session.request("palette", query)["palette"],
                                 palette.detect(image.crop((3, 4, 22, 24)), count, mode))
        for bad in (0, 1, 10, "5", 2.5):
            with self.assertRaises(UserError):
                session.request("palette", dict(sourceId=source["id"], count=bad))

    def test_legacy_project_uses_stored_swatches_without_detection(self):
        image = Image.new("RGB", (24, 24), "white")
        ImageDraw.Draw(image).rectangle((4, 2, 16, 20), fill="black")
        rows = [dict(source="#FFFFFF", target="#E6EAED", name="PLA"),
                dict(source="#000000", target="#293142", name="Blue")]
        project = dict(format=FORMAT, version=1, imageName="old.png",
                       settings=dict(width=24, height=24, backColor=rows[0]["target"]),
                       palette=rows, edits=[], view={})
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr(MANIFEST, json.dumps(project))
            archive.writestr(IMAGE, palette.png_bytes(image))
        with patch("conversion.detect", side_effect=AssertionError("unexpected palette replacement")):
            restored = ConversionSession().open_project(data.getvalue())
        self.assertEqual(restored["project"]["palette"], rows)
        self.assertEqual(restored["source"]["palette"], [r["source"] for r in rows])
        self.assertEqual(restored["preview"]["settings"]["width"], 24)
