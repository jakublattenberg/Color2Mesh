"""Build the static Color2Mesh site from a fixed list of public runtime files."""
import argparse
import ast
from html import escape
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
TOKEN_META = '<meta name="app-token" content="__APP_TOKEN__">'
WEB_FILES = ("client.js", "style.css", "browser-worker.js")
PYTHON_FILES = ("conversion.py", "geometry.py", "palette.py")


def build(output, verification=""):
    source = ast.parse((ROOT / "conversion.py").read_text(encoding="utf-8"))
    version = next(
        ast.literal_eval(node.value)
        for node in source.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets)
    )
    index = (ROOT / "web/index.html").read_text(encoding="utf-8")
    meta = f'<meta name="printables:app" content="{escape(verification, quote=True)}">' if verification else ""
    index = index.replace(TOKEN_META, meta).replace("__VERSION__", version)

    python = output / "python"
    python.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(index, encoding="utf-8")
    (output / ".nojekyll").touch()
    for name in WEB_FILES:
        shutil.copyfile(ROOT / "web" / name, output / name)
    for name in PYTHON_FILES:
        shutil.copyfile(ROOT / name, python / name)
    shutil.copyfile(ROOT / "web/browser-api.py", python / "browser-api.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/pages")
    args = parser.parse_args()
    build(args.output, os.environ.get("PRINTABLES_APP_VERIFICATION", "").strip())
    print(f"Built Color2Mesh Pages site in {args.output}")
