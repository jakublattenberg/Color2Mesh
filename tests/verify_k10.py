"""Read-only acceptance check. Pass the external K10 bundle root as the argument."""
import argparse
import csv
import hashlib
import io
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import median

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import palette


def identical_png(actual, expected):
    # Different Pillow builds may use different compressors. Compare decoded
    # pixels separately, without treating them as a byte-for-byte match.
    def unpack(data):
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            return im.size, im.mode, im.tobytes()
    return unpack(actual) == unpack(expected)


def verify(root, prior=False, strict_png=False):
    validation = root / "validation"
    environment = json.loads((validation / "environment.json").read_text("utf8"))
    folders = {"original": root / "benchmark/images", "validation": root / "prior_e07/validation_images",
               "e08": root / "prior_e07/e08_calibration", "new": root / "prior_e07/new_inputs"}
    folder = root / "prior_e07" if prior else validation / "holdout"
    manifest = json.loads((folder / "manifest.json").read_text("utf8"))
    filename = "prior_checks.csv" if prior else "experiments.csv"
    cases = defaultdict(dict)
    with (validation / filename).open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if not prior and row["variant"] != "K10":
                continue
            key = row["mode"], row["requested"]
            if key in cases[row["image"]]:
                raise ValueError(f"Duplicate row: {key}")
            cases[row["image"]][key] = row

    counts = ["2", "4", "5", "8"] if prior else [*map(str, range(2, 10)), "auto"]
    expected = {(mode, count) for mode in palette.DETECTION_MODES for count in counts}
    if len(cases) != (30 if prior else 14) or any(set(group) != expected for group in cases.values()):
        raise ValueError("Incomplete matrix")

    checked = matched = hashes = auto = pixels = 0
    latency = []
    for item in manifest:
        name = item["id"]
        path = (folders[item["dataset"]] if prior else folder) / (name + ".png")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"Unexpected image: {name}")
        image = palette.load_image(data)
        for (mode, count), row in cases.pop(name).items():
            n = None if count == "auto" else int(count)
            start = time.perf_counter()
            colours = palette.detect(image, n, mode)
            if n == 5:
                latency.append((time.perf_counter() - start) * 1000)
            checked += 1
            if colours == row["expected" if prior else "palette"].split():
                matched += 1
            else:
                print(name, mode, count, "HEX", colours, row.get("expected", row.get("palette")), flush=True)
            if prior:
                continue
            if n is None and len(colours) == int(row["auto_n"]):
                auto += 1
            settings = dict(environment["settings"], backColor=colours[0])
            png = palette.process(image, colours, colours, settings)[3]
            if hashlib.sha256(png).hexdigest() == row["sha256"]:
                hashes += 1
                pixels += 1
            else:
                reference = (validation / row["result"]).read_bytes()
                if hashlib.sha256(reference).hexdigest() != row["sha256"]:
                    raise ValueError(f"Unexpected reference PNG: {name}")
                if identical_png(png, reference):
                    pixels += 1
                else:
                    print(name, mode, count, "pixel mismatch", flush=True)
        print(name, checked, "palettes", matched, flush=True)
    if not prior:
        print("PNG SHA256", hashes, "identical rasters", pixels, "Auto", auto)
    print(filename, "palettes", matched, "/", checked,
          "median 5 colours (ms)", round(median(latency), 2), flush=True)
    if cases or matched != checked:
        return False
    return prior or (auto == 56 and pixels == checked and (not strict_png or hashes == checked))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--prior", action="store_true", help="Check the earlier 480 palettes instead")
    parser.add_argument("--strict-png", action="store_true", help="Require byte-identical PNGs on the reference platform")
    args = parser.parse_args()
    sys.exit(0 if verify(args.root, args.prior, args.strict_png) else 1)
