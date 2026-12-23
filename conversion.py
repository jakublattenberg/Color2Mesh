"""Conversion operations shared by the Windows server and the browser worker."""
from __future__ import annotations

import base64
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import PurePosixPath

import numpy as np
from PIL import Image, ImageDraw

from geometry import export_3mf
from filaments import filament_operation
from messages import UserError
from palette import RegionSelection, detect, load_image, original_preview, png_bytes, preview_data
from project import MAX_PROJECT_UPLOAD, MAX_UPLOAD, open_project, save_project

VERSION = "1.11.0"
PUBLIC_VERSION = "1"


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


@dataclass(frozen=True)
class Preview:
    labels: np.ndarray
    colors: list[str]
    settings: dict
    png: bytes
    names: dict[str, str]
    title: str
    regions: RegionSelection


def demo():
    # An original flat sample designed to exercise holes, thin lines and several colors.
    im = Image.new("RGB", (800, 600), "#F3EEE2")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((36,36,764,564),radius=55,fill='#133B3B')
    d.ellipse((288,84,512,308),fill='#E3AE45')
    d.ellipse((328,124,472,268),fill='#133B3B')
    d.polygon([(76,506),(280,220),(442,506)],fill='#D8DED3')
    d.polygon([(292,506),(520,170),(724,506)],fill='#E66F59')
    d.polygon([(520,170),(465,252),(550,252)],fill='#F3EEE2')
    d.polygon([(76,506),(280,220),(236,344),(309,329),(442,506)],fill='#D8DED3')
    d.line([(86,527),(714,527)],fill='#E3AE45',width=10)
    return im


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
        image = load_image(raw)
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

    def register(self, source):
        im = source.image
        response = {
            "name": source.name, "width": im.width, "height": im.height,
            "original": encode_png(original_preview(im)),
            "palette": detect(im), "version": VERSION,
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
            "sourcePalette": [row["source"] for row in project["palette"]],
            "targetPalette": [row["target"] for row in project["palette"]],
            "names": {row["target"]: row["name"] for row in project["palette"] if row.get("name")},
            "settings": project["settings"],
            "regionEdits": project["edits"],
        })
        return {"source": self.register(source), "project": project, "preview": preview}

    def preview(self, source, obj):
        result, regions = preview_data(
            source.image, obj["sourcePalette"], obj["targetPalette"], obj["settings"],
            region_edits=obj.get("regionEdits"), paint=obj.get("paint"),
        )
        labels, colors, settings, png, stats = result
        names = material_names(obj.get("names", {}))
        title = PurePosixPath(source.name).stem
        key = cache_entry(self.previews, Preview(labels, colors, settings, png, names, title, regions))
        return {"id": key, "image": encode_png(png), "stats": stats, "settings": settings}

    def request(self, operation, obj):
        if not isinstance(obj, dict):
            raise UserError("requestError")
        if operation == "demo":
            return self.register(Source(demo(), "Ukazka_Color2Mesh.png"))
        if operation == "palette":
            source = cached(self.sources, obj.get("sourceId"))
            count = obj.get("count")
            if count is not None and (not isinstance(count, int) or not 2 <= count <= 9):
                raise UserError("detectRange")
            return {"palette": detect(source.image, count)}
        if operation == "preview":
            return self.preview(cached(self.sources, obj.get("sourceId")), obj)
        if operation == "filaments":
            image = cached(self.sources, obj.get("sourceId")).image if obj["action"] == "adapt" else None
            return filament_operation(image, obj)
        if operation == "save-project":
            source = cached(self.sources, obj.get("sourceId"))
            original = source.original if source.original is not None else png_bytes(source.image)
            return Download(save_project(obj["project"], original, source.name), "application/zip")
        if operation == "select-regions":
            preview = cached(self.previews, obj.get("previewId"))
            selection, overlay = preview.regions.toggle(obj.get("selection", []), obj["point"])
            return {"selection": selection, "overlay": encode_png(png_bytes(overlay)) if overlay else None}
        if operation == "pixel-preview":
            preview = cached(self.previews, obj.get("previewId"))
            return {"image": encode_png(preview.regions.pixel_preview)}
        if operation == "export":
            preview = cached(self.previews, obj.get("previewId"))
            if obj.get("format") == "png":
                return Download(preview.png, "image/png")
            names = material_names(obj["names"]) if "names" in obj else preview.names
            data, materials = export_3mf(preview.labels, preview.colors, preview.settings,
                                         preview.png, names, preview.title)
            return Download(data, "application/vnd.ms-package.3dmanufacturing-3dmodel+xml", {
                "X-Mesh-Triangles": str(sum(part["triangles"] for part in materials)),
                "X-Mesh-Materials": str(len(materials)),
            })
        return None


def material_names(names):
    return {str(k).upper(): str(v)[:70] for k, v in names.items()}
