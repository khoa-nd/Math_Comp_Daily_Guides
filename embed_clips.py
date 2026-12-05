#!/usr/bin/env python3
"""Embed clipped images from a clips directory into an HTML infographic as base64 data URIs
and optionally copy the finalized self-contained HTML to an archive destination."""
import base64
import mimetypes
import re
import shutil
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: embed_clips.py <html_path> <clips_dir> [archive_html_path]", file=sys.stderr)
        sys.exit(1)

    html_path = Path(sys.argv[1])
    clips_dir = Path(sys.argv[2])
    archive_path = Path(sys.argv[3]) if len(sys.argv) >= 4 else None

    html = html_path.read_text(encoding="utf-8")
    pattern = re.compile(r"\{\{CLIP:([^}]+)\}\}")

    def replace_match(match: re.Match) -> str:
        filename = match.group(1).strip()
        img_path = clips_dir / filename
        if not img_path.exists():
            raise FileNotFoundError(f"Clip not found: {img_path}")
        mime, _ = mimetypes.guess_type(str(img_path))
        if not mime:
            mime = "image/png"
        encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    rendered, count = pattern.subn(replace_match, html)
    html_path.write_text(rendered, encoding="utf-8")

    if archive_path is not None:
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(html_path, archive_path)

    print(f"Embedded {count} clip(s) into {html_path}" + (f" and archived to {archive_path}" if archive_path else ""))


if __name__ == "__main__":
    main()
