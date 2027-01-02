"""Conversion operations shared by the Windows server and the browser worker."""
from __future__ import annotations

import base64
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import numpy as np
from PIL import Image

from geometry import export_3mf
from filaments import filament_operation
from messages import UserError
from palette import (RegionSelection, detect, load_image, orient, original_preview,
                     png_bytes, preview_data, settings_checked, source_point)
from footprint import footprint
from masks import usable_alpha
from project import MAX_PROJECT_UPLOAD, MAX_UPLOAD, checked_crop, open_project, save_project

VERSION = "1.29.0"
PUBLIC_VERSION = "v1.3-dev"
SAMPLE_IMAGE = Path(__file__).with_name("web") / "sample-mountains.jpeg"


@dataclass(frozen=True)
class Download:
    data: bytes
    content_type: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Source:
    image: Image.Image
    name: str
    original: bytes | None = None

    def crop_bounds(self, crop):
        rect = checked_crop(crop)
        if rect is None:
            return None
        x, y = rect["x"], rect["y"]
        right, bottom = x + rect["width"], y + rect["height"]
        if right > self.image.width or bottom > self.image.height:
            raise UserError("invalidCrop")
        return x, y, right, bottom

    def raster(self, crop, settings=None):
        """Resolve the active image from the immutable source for all conversion paths."""
        bounds = self.crop_bounds(crop)
        image = self.image if bounds is None else self.image.crop(bounds)
        if image.mode=="RGBA" and (settings or {}).get("outlineType")!="alpha":
            from palette import flatten_image
            return flatten_image(image)
        return image


@dataclass(frozen=True)
class Preview:
    labels: np.ndarray
    colors: list[str]
    settings: dict
    png: bytes
    names: dict[str, str]
    title: str
    regions: RegionSelection
    outline: object = None


def encode_png(data):
    return base64.b64encode(data).decode("ascii")


def cache_entry(cache, value):
    key = uuid.uuid4().hex
    cache[key] = value
    while len(cache) > 3:
        cache.popitem(last=False)
    return key


def cached(cache, key):
    if key not in cache:
        raise UserError("expired")
    return cache[key]


def source_from_bytes(raw, filename):
    name = PurePosixPath(filename.replace("\\", "/")).name[:180] or "obrazek"
    try:
        image = load_image(raw, keep_alpha=True)
    except Image.DecompressionBombError as exc:
        raise UserError("imageTooLarge") from exc
    except OSError as exc:
        raise UserError("unreadableImage") from exc
    return Source(image, name, raw)


class ConversionSession:
    """Keep transient sources and previews together for one application session."""

    def __init__(self):
        self.sources = OrderedDict()
        self.previews = OrderedDict()

    def register(self, source, palette=None):
        im = source.raster(None)
        response = {
            "hasAlpha": usable_alpha(source.image),
            "name": source.name, "width": im.width, "height": im.height,
            "original": encode_png(original_preview(im)),
            "palette": detect(im) if palette is None else palette, "version": VERSION,
        }
        response["id"] = cache_entry(self.sources, source)
        return response

    def upload(self, raw, filename):
        if len(raw) > MAX_UPLOAD:
            raise UserError("uploadTooLarge")
        return self.register(source_from_bytes(raw, filename))

    def open_project(self, raw):
        project, original, name = open_project(raw)
        source = source_from_bytes(original, name)
        preview = self.preview(source, {
            "crop": project.get("crop"), "includeOriginal": bool(project.get("crop")),
            "sourcePalette": [None if row.get("manual") else row["source"] for row in project["palette"]],
            "targetPalette": [row["target"] for row in project["palette"]],
            "names": {row["target"]: row["name"] for row in project["palette"] if row.get("name")},
            "settings": project["settings"],
            "regionEdits": project["edits"],
        })
        palette = [row["source"] for row in project["palette"]]
        return {"source": self.register(source, palette), "project": project, "preview": preview}

    def preview(self, source, obj):
        image = source.raster(obj.get("crop"), obj["settings"])
        result, regions = preview_data(
            image, obj["sourcePalette"], obj["targetPalette"], obj["settings"],
            region_edits=obj.get("regionEdits"), paint=obj.get("paint"),
        )
        labels, colors, settings, png, stats = result
        names = material_names(obj.get("names", {}))
        title = PurePosixPath(source.name).stem
        response = {"image": encode_png(png), "stats": stats, "settings": settings}
        response["hasAlpha"]=usable_alpha(source.raster(obj.get("crop"), {"outlineType":"alpha"}))
        if hasattr(regions, "unmasked"):
            response["unmasked"] = encode_png(regions.unmasked)
            del regions.unmasked
        if obj.get("includeOriginal"):
            response["original"] = encode_png(original_preview(source.raster(obj.get("crop"))))
        if stats.get("outline"):
            response["alphaOriginal"]=encode_png(original_preview(image))
            response["editMask"]=encode_png(png_bytes(regions.outline.mask_image(image.size)))
        response["id"] = cache_entry(self.previews, Preview(labels, colors, settings, png, names, title, regions, getattr(regions, "outline", None)))
        return response

    def request(self, operation, obj):
        if not isinstance(obj, dict):
            raise UserError("requestError")
        if operation == "demo":
            return self.register(source_from_bytes(SAMPLE_IMAGE.read_bytes(), "Color2Mesh_mountains.jpeg"))
        if operation == "outline":
            source=cached(self.sources,obj.get("sourceId"))
            return {"hasAlpha":usable_alpha(source.raster(obj.get("crop"), {"outlineType":"alpha"}))}
        if operation == "palette":
            source = cached(self.sources, obj.get("sourceId"))
            count = obj.get("count")
            if count is not None and (not isinstance(count, int) or not 2 <= count <= 9):
                raise UserError("detectRange")
            options = obj.get("detectionOptions", {})
            if not isinstance(options, dict):
                raise UserError("invalidDetectionOptions")
            fixed_rows = obj.get("fixedRows", [])
            if not isinstance(fixed_rows, list):
                raise UserError("invalidPriorityRows")
            settings = settings_checked(obj.get("shape", {}))
            image = source.raster(obj.get("crop"), settings)
            outline = footprint(settings,image)
            return {"palette": detect(image,count,obj.get("mode", "balanced"), detection_options=options,
                                      outline=outline, inset=settings.get("frameWidth", 0), fixed_rows=fixed_rows)}
        if operation == "preview":
            return self.preview(cached(self.sources, obj.get("sourceId")), obj)
        if operation == "filaments":
            image = cached(self.sources, obj.get("sourceId")).raster(obj.get("crop"),obj.get("shape")) if obj["action"] == "adapt" else None
            settings = settings_checked(obj.get("shape", {})) if image is not None else {}
            return filament_operation(image, obj, outline=footprint(settings,image), inset=settings.get("frameWidth", 0))
        if operation == "save-project":
            source = cached(self.sources, obj.get("sourceId"))
            if isinstance(obj.get("project"), dict) and obj["project"].get("crop") is not None:
                source.crop_bounds(obj["project"]["crop"])
            original = source.original if source.original is not None else png_bytes(source.image)
            return Download(save_project(obj["project"], original, source.name), "application/zip")
        if operation == "select-regions":
            preview = cached(self.previews, obj.get("previewId"))
            point=source_point(obj["point"],preview.settings)
            selection, overlay = preview.regions.toggle(obj.get("selection", []), point)
            if overlay and (preview.settings.get("flipX") or preview.settings.get("flipY")):
                overlay=Image.fromarray(orient(np.asarray(overlay),preview.settings))
            if overlay and preview.outline is not None:
                overlay = preview.outline.render(overlay,overlay=True)[0]
            return {"selection": selection, "overlay": encode_png(png_bytes(overlay)) if overlay else None}
        if operation == "pixel-preview":
            preview = cached(self.previews, obj.get("previewId"))
            pixels=preview.regions.pixel_preview
            if preview.outline is not None or preview.settings.get("flipX") or preview.settings.get("flipY"):
                import io
                with Image.open(io.BytesIO(pixels)) as image:
                    image=Image.fromarray(orient(np.asarray(image),preview.settings))
                    if preview.outline is not None:
                        image=preview.outline.render(image)[0]
                    return {"image": encode_png(png_bytes(image))}
            return {"image": encode_png(pixels)}
        if operation == "export":
            preview = cached(self.previews, obj.get("previewId"))
            if obj.get("format") == "png":
                return Download(preview.png, "image/png")
            names = material_names(obj["names"]) if "names" in obj else preview.names
            # Keep source filenames out of both the title and assembly name on hand-off.
            title = "Color2Mesh" if obj.get("forSlicer") else preview.title
            data, materials = export_3mf(preview.labels, preview.colors, preview.settings,
                                         preview.png, names, title, outline=preview.outline,
                                         easyprint=obj.get("forSlicer") is True)
            return Download(data, "application/vnd.ms-package.3dmanufacturing-3dmodel+xml", {
                "X-Mesh-Triangles": str(sum(part["triangles"] for part in materials)),
                "X-Mesh-Materials": str(len(materials)),
            })
        return None


def material_names(names):
    return {str(k).upper(): str(v)[:70] for k, v in names.items()}
