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
                        dict(outlineType="alpha", outlineOffset=-1, frameWidth=1, largestOnly=True),
                        dict(outlineType="rounded", cornerRadii=[7, 12, 0, 4], cornersLinked=False,
                             frameWidth=1)]:
            settings = palette.settings_checked(dict(width=96, height=96, **options))
            image = source.raster(None, settings)
            outline = footprint(settings, image)
            inset = settings.get("frameWidth", 0)
            sample = outline.artwork(image) if hasattr(outline, "artwork") else image
            visible = outline.coverage(sample.size, (inset, inset), border=inset) > 0
            allowed = {palette.hex_color(c) for c in np.unique(np.asarray(sample)[visible], axis=0)}
            for mode in palette.DETECTION_MODES:
                for n in (2, 5, None):
                    with self.subTest(options=options, mode=mode, count=n):
                        with patch.object(palette, "_k10", wraps=palette._k10) as k10:
                            colours = palette.detect(image, n, mode, outline=outline, inset=inset)
                        self.assertTrue(1 <= len(colours) <= (n or 9))
                        self.assertTrue(set(colours) <= allowed)
                        self.assertNotIn("#0DFAF0", colours)
                        # Exact colours are still returned without K10 when they fit.
                        adaptive = len(allowed) > 9 or (n is not None and n < len(allowed))
                        self.assertEqual(k10.call_count, int(adaptive))

    def test_mask_spatial_weights_ignore_gaps_and_hidden_rgb(self):
        pixels = np.full((24, 40, 3), (0, 255, 0), dtype=np.uint8)
        visible = np.zeros(pixels.shape[:2], dtype=bool)
        visible[2:22, 2:20] = True
        visible[3:5, 23:25] = True
        pixels[2:22, 2:20] = (200, 200, 200)
        pixels[3:5, 23:25] = (230, 15, 30)
        # Disconnected, uniform components never create a peak contrast at the
        # mask boundary, even with deliberately different RGB outside.
        first = palette._Histogram(Image.fromarray(pixels), spatial=True, visible=visible)
        pixels[~visible] = (255, 0, 255)
        second = palette._Histogram(Image.fromarray(pixels), spatial=True, visible=visible)
        self.assertEqual(first.frequency.sum(), visible.sum())
        np.testing.assert_array_equal(first.rgb, second.rgb)
        for left, right in zip(first.spatial_weights(), second.spatial_weights()):
            np.testing.assert_array_equal(left, right)
        guard, rare = first.spatial_weights()
        np.testing.assert_array_equal(guard, np.ones_like(guard))
        np.testing.assert_array_equal(rare, np.zeros_like(rare))

    def test_full_mask_matches_ordinary_grid_and_palette(self):
        rgb = Image.fromarray(np.random.default_rng(42).integers(0, 256, (25, 30, 3), dtype=np.uint8))
        class FullOutline:
            def coverage(self, size, inset=(0, 0), border=0):
                return np.ones((size[1], size[0]), dtype=bool)
        full = FullOutline()
        plain = palette._Histogram(rgb, spatial=True)
        masked = palette._Histogram(rgb, spatial=True, visible=full.coverage(rgb.size))
        for left, right in zip(plain.spatial_weights(), masked.spatial_weights()):
            np.testing.assert_array_equal(left, right)
        for mode in palette.DETECTION_MODES:
            for n in (None, 2, 5, 9):
                self.assertEqual(palette.detect(rgb, n, mode),
                                 palette.detect(rgb, n, mode, outline=full))

    def test_tiny_motif_missed_by_thumbnail_keeps_exact_color(self):
        image = Image.new("RGBA", (900, 900), (0, 255, 255, 0))
        # Locate a source column that nearest-neighbour thumbnail skips.
        indices = Image.fromarray(np.tile(np.arange(900, dtype=np.int32), (2, 1)))
        seen = set(np.asarray(indices.resize((640, 2), Image.Resampling.NEAREST))[0])
        x = next(i for i in range(900) if i not in seen)
        image.putpixel((x, 50), (255, 20, 33, 255))
        settings = palette.settings_checked(dict(width=90, height=90, outlineType="alpha"))
        outline = footprint(settings, image)
        self.assertFalse(outline.coverage((640, 640)).any())
        for mode in palette.DETECTION_MODES:
            self.assertEqual(palette.detect(image, 5, mode, outline=outline), ["#FF1421"])

    def test_mask_auto_uses_original_count_decision(self):
        im = Image.fromarray(np.random.default_rng(11).integers(0, 256, (30, 40, 3), dtype=np.uint8))
        outline = footprint(palette.settings_checked(dict(width=40, height=30, outlineType="rounded",
                                                          cornerRadii=[12]*4)), im)
        visible = outline.coverage(im.size) > 0
        packed = Image.fromarray(np.asarray(im)[visible].reshape(-1, 1, 3))
        legacy = palette._Histogram(packed, spatial=False)
        for mode in palette.DETECTION_MODES:
            expected_count = len(palette._legacy_palette(legacy, None, mode))
            with patch.object(palette, "_k10", wraps=palette._k10) as k10:
                selected = palette.detect(im, None, mode, outline=outline)
            self.assertEqual(k10.call_args.args[1], expected_count)
            self.assertEqual(selected, palette.detect(im, expected_count, mode, outline=outline))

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

    def test_vivid_uses_spatial_options_in_outlines(self):
        image = Image.fromarray(np.random.default_rng(515).integers(0, 256, (40, 40, 3), dtype=np.uint8))
        settings = palette.settings_checked(dict(width=40, height=40, outlineType="rounded",
                                                 cornerRadii=[7]*4, frameWidth=1))
        boundary = footprint(settings, image)
        self.assertIsNotNone(boundary)
        kwargs = dict(outline=boundary, inset=1)
        original = palette.detect(image, 5, "vivid", **kwargs)
        for values in (dict(rareStrength=0, noiseGuard=False), dict(rareStrength=12)):
            with patch.object(palette, "_k10", wraps=palette._k10) as k10:
                altered = palette.detect(image, 5, "vivid", detection_options=values, **kwargs)
            self.assertEqual(k10.call_args.args[3], palette.checked_detection_options(values))
            if not values.get("noiseGuard", True):
                self.assertNotEqual(altered, original)
        for mode in ("balanced", "photo", "graphic"):
            self.assertEqual(palette.detect(image, 5, mode, **kwargs),
                             palette.detect(image, 5, mode, **kwargs,
                                            detection_options=dict(rareStrength=0, noiseGuard=False)))

    def test_alpha_api_uses_k10_with_applied_options(self):
        pixels = np.random.default_rng(2027).integers(0, 256, (48, 64, 4), dtype=np.uint8)
        pixels[..., 3] = 0
        pixels[3:42, 4:55, 3] = 255
        pixels[15:22, 18:25, 3] = 0
        image = Image.fromarray(pixels)
        session = ConversionSession()
        source = session.upload(palette.png_bytes(image), "transparent.png")
        shape = dict(width=64, height=48, outlineType="alpha", frameWidth=1,
                     outlineOffset=2, preserveHoles=False)
        settings = palette.settings_checked(shape)
        outline = footprint(settings, image)
        for opts in (dict(rareStrength=0, noiseGuard=False), dict(rareStrength=12, noiseGuard=True)):
            with patch.object(palette, "_k10", wraps=palette._k10) as k10:
                reply = session.request("palette", dict(sourceId=source["id"], count=5,
                                        mode="vivid", shape=shape, detectionOptions=opts))
            self.assertEqual(k10.call_args.args[3], opts)
            self.assertEqual(reply["palette"], palette.detect(image, 5, "vivid", outline=outline,
                             inset=1, detection_options=opts))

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
