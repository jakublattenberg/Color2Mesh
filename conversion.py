"""Conversion operations shared by the Windows server and the browser worker."""
from __future__ import annotations

import base64
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from PIL import Image, ImageDraw

from geometry import export_3mf
from messages import UserError
from palette import detect, load_image, original_preview, process

VERSION = "1.4.0"
MAX_UPLOAD = 35 * 1024 * 1024


@dataclass(frozen=True)
class Download:
    data: bytes
    content_type: str
    headers: dict[str, str] = field(default_factory=dict)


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


class ConversionSession:
    """Keep transient sources and previews together for one application session."""

    def __init__(self):
        self.sources = OrderedDict()
        self.previews = OrderedDict()

    def register(self, im, name):
        key = cache_entry(self.sources, (im, name))
        return {
            "id": key, "name": name, "width": im.width, "height": im.height,
            "original": encode_png(original_preview(im)),
            "palette": detect(im), "version": VERSION,
        }

    def upload(self, raw, filename):
        if len(raw) > MAX_UPLOAD:
            raise UserError("uploadTooLarge")
        name = PurePosixPath(filename.replace("\\", "/")).name[:180]
        try:
            image = load_image(raw)
        except Image.DecompressionBombError as exc:
            raise UserError("imageTooLarge") from exc
        except OSError as exc:
            raise UserError("unreadableImage") from exc
        return self.register(image, name)

    def request(self, operation, obj):
        if operation == "demo":
            return self.register(demo(), "Ukazka_Color2Mesh.png")
        if operation == "palette":
            im, _ = cached(self.sources, obj.get("sourceId"))
            count = obj.get("count")
            if count is not None and (not isinstance(count, int) or not 2 <= count <= 9):
                raise UserError("detectRange")
            return {"palette": detect(im, count)}
        if operation == "preview":
            im, name = cached(self.sources, obj.get("sourceId"))
            labels, colors, settings, png, stats = process(
                im, obj["sourcePalette"], obj["targetPalette"], obj["settings"],
                region_edits=obj.get("regionEdits"), paint=obj.get("paint"),
            )
            names = material_names(obj.get("names", {}))
            key = cache_entry(self.previews, (labels, colors, settings, png, names, PurePosixPath(name).stem))
            return {"id": key, "image": encode_png(png), "stats": stats, "settings": settings}
        if operation == "export":
            labels, colors, settings, png, names, title = cached(self.previews, obj.get("previewId"))
            if obj.get("format") == "png":
                return Download(png, "image/png")
            if "names" in obj:
                names = material_names(obj["names"])
            data, materials = export_3mf(labels, colors, settings, png, names, title)
            return Download(data, "application/vnd.ms-package.3dmanufacturing-3dmodel+xml", {
                "X-Mesh-Triangles": str(sum(part["triangles"] for part in materials)),
                "X-Mesh-Materials": str(len(materials)),
            })
        return None


def material_names(names):
    return {str(k).upper(): str(v)[:70] for k, v in names.items()}
