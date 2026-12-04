#!/usr/bin/env python3
"""Rasterises the site's PNG and ICO images with headless Chrome (any Chrome or Chromium; set CHROME to point at one).

    favicon.svg       -> favicon-32x32.png and favicon.ico (16, 32 and 48 px, PNG-compressed)
    profile-dark.svg  -> apple-touch-icon-180x180.png, favicon-192x192.png, favicon-512x512.png
    og-card.html      -> og-card.png: the 1200x630 link preview (LinkedIn, Facebook, X ...)

    build_rasters.py [OUT_DIR]      default OUT_DIR: the repo's images/ (the SVG sources are always read from there)
"""
import concurrent.futures as cf
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
IMAGES = HERE.parents[1] / "images"
sys.dont_write_bytecode = True  # no __pycache__ next to the sources
sys.path.insert(0, str(HERE))
import gen_band  # noqa: E402

ICONS = [  # (source, size in px, file name; None = only used for the .ico)
    ("favicon.svg", 16, None),
    ("favicon.svg", 32, "favicon-32x32.png"),
    ("favicon.svg", 48, None),
    ("profile-dark.svg", 180, "apple-touch-icon-180x180.png"),
    ("profile-dark.svg", 192, "favicon-192x192.png"),
    ("profile-dark.svg", 512, "favicon-512x512.png"),
]
ICO_SOURCE, ICO_SIZES = "favicon.svg", (16, 32, 48)
CARD_SIZE = (1200, 630)


def find_chrome():
    for c in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")):
        if c and pathlib.Path(c).exists():
            return c
    sys.exit("no Chrome or Chromium found: set CHROME=/path/to/chrome")


def icon_page(svg, size, tmp):
    """A page that shows the SVG at size x size px (explicit pixels: vw/vh units misbehave in small headless windows)."""
    page = tmp / f"{svg.stem}-{size}.html"
    page.write_text('<!doctype html><body style="margin:0;background:transparent">'
                    f'<img src="{svg.as_uri()}" style="display:block;width:{size}px;height:{size}px">', encoding="utf-8")
    return page


def card_page(tmp):
    """og-card.html with the band (seed 7, Signature palette, dark) and the avatar filled in."""
    band = tmp / "card-band.svg"
    band.write_text(gen_band.build(7, "signature", "dark", *CARD_SIZE), encoding="utf-8")
    html = (HERE / "og-card.html").read_text(encoding="utf-8")
    page = tmp / "og-card.html"
    page.write_text(html.replace("@BG@", band.as_uri()).replace("@AVATAR@", (IMAGES / "profile-dark.svg").as_uri()),
                    encoding="utf-8")
    return page


def shoot(chrome, page, w, h, out):
    """Screenshot of a w x h window on the page, transparent where the page is."""
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        "--no-default-browser-check", f"--user-data-dir={profile}",
                        "--default-background-color=00000000", f"--window-size={w},{h}",
                        f"--screenshot={out}", page.as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data = out.read_bytes() if out.exists() else b""
    if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", data[16:24]) != (w, h):
        sys.exit(f"{page.name}: Chrome did not produce a {w}x{h} PNG")


def write_ico(pngs, dest):
    """An .ico whose images are PNG-compressed: pngs = [(size, bytes)]."""
    offset = 6 + 16 * len(pngs)
    entries, blobs = b"", b""
    for size, data in pngs:
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset + len(blobs))
        blobs += data
    dest.write_bytes(struct.pack("<HHH", 0, 1, len(pngs)) + entries + blobs)


def main():
    out_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else IMAGES
    out_dir.mkdir(parents=True, exist_ok=True)
    chrome = find_chrome()
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        jobs = [(icon_page(IMAGES / src, size, tmp), size, size, tmp / f"{src}.{size}.png", name, src)
                for src, size, name in ICONS]
        jobs.append((card_page(tmp), *CARD_SIZE, tmp / "og-card.png", "og-card.png", None))
        with cf.ThreadPoolExecutor() as pool:
            list(pool.map(lambda j: shoot(chrome, *j[:4]), jobs))
        for page, w, h, png, name, src in jobs:
            if name:
                shutil.copyfile(png, out_dir / name)
                print(f"{name}  {w}x{h}  {png.stat().st_size / 1024:.1f} KB")
        write_ico([(w, png.read_bytes()) for page, w, h, png, name, src in jobs
                   if src == ICO_SOURCE and w in ICO_SIZES], out_dir / "favicon.ico")
        print(f"favicon.ico  {(out_dir / 'favicon.ico').stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
