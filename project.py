"""Versioned, self-contained Color2Mesh project files."""
import io
import json
import zipfile
import zlib

from messages import UserError
from palette import DETECTION_MODES, checked_detection_options, checked_region_edit, settings_checked, valid_color

MAX_UPLOAD = 35 * 1024 * 1024
MAX_MANIFEST = 1024 * 1024
MAX_PROJECT_UPLOAD = MAX_UPLOAD + MAX_MANIFEST + 4096
FORMAT = "Color2Mesh"
VERSION = 8
MANIFEST = "project.json"
IMAGE = "source-image"
PALETTE_LABELS = {"white", "black", "bloodRed", "skin", "grey", "colorName"}
VIEW_DEFAULTS = {
    "demo": False, "lockAspect": True, "autoIsland": True, "paintOpen": False,
    "mode": "processed", "paintMode": "region", "paintTarget": "",
    "count": "auto", "preset": "", "detailPreset": "", "zoom": 1,
}
VIEW_CHOICES = {
    "mode": ("processed", "original"),
    "paintMode": ("region", "color", "merge", "pixel"),
    "count": ("auto", *(str(n) for n in range(2, 10))),
    "preset": ("", "portrait", "mono"),
    "detailPreset": ("", "fine", "balanced", "simple"),
}


def checked_palette(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 9:
        raise UserError("paletteRange")
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise UserError("invalidProject")
        entry = {"source": valid_color(row["source"]), "target": valid_color(row["target"])}
        if "name" in row:
            if not isinstance(row["name"], str):
                raise UserError("invalidProject")
            entry["name"] = row["name"][:70]
        if "label" in row:
            if row["label"] not in PALETTE_LABELS:
                raise UserError("invalidProject")
            entry["label"] = row["label"]
        if "number" in row or entry.get("label") == "colorName":
            number = row.get("number")
            if type(number) is not int or not 1 <= number <= 9:
                raise UserError("invalidProject")
            entry["number"] = number
        for field in ("locked","manual"):
            if field in row:
                if type(row[field]) is not bool:
                    raise UserError("invalidProject")
                entry[field] = row[field]
        if "filament" in row:
            filament = row["filament"]
            if not isinstance(filament, dict) or valid_color(filament["hex"]) != entry["target"]:
                raise UserError("invalidProject")
            fields = ("id", "brand", "name", "material", "line", "finish", "source")
            if any(not isinstance(filament.get(key), str) for key in fields) or not all(
                filament[key].strip() for key in ("id", "name")
            ):
                raise UserError("invalidProject")
            entry["filament"] = {key: filament[key][:350 if key == "source" else 150] for key in fields}
            entry["filament"]["hex"] = entry["target"]
        result.append(entry)
    if all(row.get("manual") for row in result):
        raise UserError("paletteRange")
    return result


def checked_crop(crop):
    """Source pixel coordinates after EXIF orientation, before any resizing."""
    if crop is None:
        return None
    fields = ("x", "y", "width", "height")
    if not isinstance(crop, dict) or any(type(crop.get(k)) is not int for k in fields):
        raise UserError("invalidCrop")
    if min(crop["x"], crop["y"]) < 0 or min(crop["width"], crop["height"]) < 1:
        raise UserError("invalidCrop")
    result = {key: crop[key] for key in fields}
    if "aspect" in crop:
        aspect = crop["aspect"]
        if aspect not in ("1:1", "2:3", "3:4", "4:5", "9:16", "3:2", "4:3", "5:4", "16:9"):
            raise UserError("invalidCrop")
        result["aspect"] = aspect
    return result


def checked_view(view):
    if not isinstance(view, dict):
        raise UserError("invalidProject")
    result = {key: view.get(key, default) for key, default in VIEW_DEFAULTS.items()}
    for key in ("demo", "lockAspect", "autoIsland", "paintOpen"):
        if not isinstance(result[key], bool):
            raise UserError("invalidProject")
    for key, choices in VIEW_CHOICES.items():
        if result[key] not in choices:
            raise UserError("invalidProject")
    for field in ("autoPalette", "backPinned"):
        if field in view:
            if type(view[field]) is not bool:
                raise UserError("invalidProject")
            result[field] = view[field]
    if "appliedCount" in view:
        if view["appliedCount"] not in VIEW_CHOICES["count"]:
            raise UserError("invalidProject")
        result["appliedCount"] = view["appliedCount"]
    if "detectionMode" in view:
        mode = view["detectionMode"]
        if mode not in DETECTION_MODES:
            raise UserError("invalidProject")
        result["detectionMode"] = mode
    # Optional view preferences do not change the stored palette or the raster format.
    if "appliedDetectionMode" in view:
        if view["appliedDetectionMode"] not in DETECTION_MODES:
            raise UserError("invalidProject")
        result["appliedDetectionMode"] = view["appliedDetectionMode"]
    for field in ("detectionOptions", "appliedDetectionOptions"):
        if field in view:
            try:
                result[field] = checked_detection_options(view[field])
            except UserError as exc:
                raise UserError("invalidProject") from exc
    if "preserveRegions" in view:
        if not isinstance(view["preserveRegions"], bool):
            raise UserError("invalidProject")
        result["preserveRegions"] = view["preserveRegions"]
    if type(result["zoom"]) not in (int, float) or not .5 <= result["zoom"] <= 32:
        raise UserError("invalidProject")
    if result["paintTarget"] != "":
        result["paintTarget"] = valid_color(result["paintTarget"])
    return result


def checked_project(project):
    try:
        if not isinstance(project, dict) or not isinstance(project["settings"], dict):
            raise UserError("invalidProject")
        raw_edits = project["edits"]
        if not isinstance(raw_edits, list):
            raise UserError("editList")
        result = {
            "settings": settings_checked(project["settings"]),
            "palette": checked_palette(project["palette"]),
            "edits": [checked_region_edit(edit) for edit in raw_edits],
            "view": checked_view(project["view"]),
        }
        if project.get("crop") is not None:
            result["crop"] = checked_crop(project["crop"])
        filament_view = project.get("filamentView")
        if filament_view is not None:
            mode, limit = (filament_view[key] for key in ("mode", "limit"))
            if mode not in ("auto", "catalog", "library") or type(limit) is not int or not 2 <= limit <= 10:
                raise UserError("invalidProject")
            result["filamentView"] = {"mode": mode, "limit": limit}
            if "count" in filament_view:
                count = filament_view["count"]
                if type(count) is not int or not 2 <= count <= 9:
                    raise UserError("invalidProject")
                result["filamentView"]["count"] = count
            if "setId" in filament_view:
                set_id = filament_view["setId"]
                if not isinstance(set_id, str) or len(set_id) > 150:
                    raise UserError("invalidProject")
                result["filamentView"]["setId"] = set_id
        baseline = project.get("filamentBaseline")
        if baseline is not None:
            if not isinstance(baseline, dict):
                raise UserError("invalidProject")
            distance = baseline.get("distance")
            adapted = baseline["adapted"]
            if (distance not in (None, "ciede2000") or type(adapted) is not bool or
                not isinstance(baseline["edits"], list)):
                raise UserError("invalidProject")
            result["filamentBaseline"] = {
                "palette": checked_palette(baseline["palette"]),
                "edits": [checked_region_edit(edit) for edit in baseline["edits"]],
                "distance": distance, "adapted": adapted,
            }
        return result
    except (KeyError, TypeError, OverflowError) as exc:
        raise UserError("invalidProject") from exc


def save_project(project, image, name):
    state = checked_project(project)
    manifest = json.dumps(
        {"format": FORMAT, "version": VERSION, "imageName": name, **state},
        ensure_ascii=False, allow_nan=False, separators=(",", ":"),
    ).encode("utf-8")
    if len(manifest) > MAX_MANIFEST or len(image) > MAX_UPLOAD:
        raise UserError("projectTooLarge")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(MANIFEST, manifest, compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(IMAGE, image)
    return output.getvalue()


def open_project(raw):
    if len(raw) > MAX_PROJECT_UPLOAD:
        raise UserError("projectTooLarge")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if sorted(archive.namelist()) != sorted((MANIFEST, IMAGE)):
                raise UserError("invalidProject")
            for name, limit in ((MANIFEST, MAX_MANIFEST), (IMAGE, MAX_UPLOAD)):
                member = archive.getinfo(name)
                if member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) or member.flag_bits & 1:
                    raise UserError("invalidProject")
                if member.file_size > limit:
                    raise UserError("projectTooLarge")
            manifest = json.loads(archive.read(MANIFEST).decode("utf-8"))
            if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
                raise UserError("invalidProject")
            if type(manifest.get("version")) is not int or not 1 <= manifest["version"] <= VERSION:
                raise UserError("projectVersion")
            name = manifest["imageName"]
            if not isinstance(name, str) or not name.strip():
                raise UserError("invalidProject")
            return checked_project(manifest), archive.read(IMAGE), name
    except UserError:
        raise
    except (zipfile.BadZipFile, KeyError, ValueError, RuntimeError, EOFError, zlib.error) as exc:
        raise UserError("invalidProject") from exc
