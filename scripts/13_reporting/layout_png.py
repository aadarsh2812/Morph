#!/usr/bin/env python3
"""layout_png.py — render a GDS layout to PNG with KLayout's LayoutView.

Run through KLayout's embedded Python (the `pya` module only exists there):

    MORPH_GDS=... MORPH_PNG=... klayout -b -zz -r scripts/13_reporting/layout_png.py

Environment:
    MORPH_GDS        input GDS (required)
    MORPH_PNG        output PNG (required)
    MORPH_PNG_W      image width  (default 1600)
    MORPH_PNG_H      image height (default 1600)
    MORPH_ZOOM       "x0,y0,x1,y1" in micrometres (optional; default fit)
    MORPH_ONLY_LAYERS
                     comma list of layers to show, e.g. "1,2,3" (layer 0 is
                     implied) or "1/0,2/0" for an explicit datatype.  All
                     other layers are hidden.  Handy for isolating a mark
                     that is repeated on many process layers.
    MORPH_HIDE_LAYERS
                     comma list of layers to hide (same syntax).  Applied
                     after MORPH_ONLY_LAYERS.
    MORPH_MONO       draw every visible layer in one colour: "white",
                     "black", or "r,g,b".  Useful to merge duplicate copies
                     of a mark into a single readable silhouette.
"""

from __future__ import annotations

import os
import sys

import pya


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def parse_layers(spec: str) -> set[tuple[int, int]]:
    """Parse "1,2,3/0" into {(1, 0), (2, 0), (3, 0)}."""
    layers: set[tuple[int, int]] = set()
    for item in spec.replace(";", ",").split(","):
        item = item.strip()
        if not item:
            continue
        if "/" in item:
            layer, datatype = item.split("/", 1)
            layers.add((int(layer), int(datatype)))
        else:
            layers.add((int(item), 0))
    return layers


def parse_color(spec: str) -> int:
    """Return an opaque ARGB int for a named or "r,g,b" colour."""
    named = {
        "white": (255, 255, 255),
        "black": (0, 0, 0),
        "red": (255, 0, 0),
        "green": (0, 255, 0),
        "blue": (0, 0, 255),
        "yellow": (255, 255, 0),
        "cyan": (0, 255, 255),
        "magenta": (255, 0, 255),
    }
    key = spec.strip().lower()
    if key in named:
        r, g, b = named[key]
    else:
        parts = [int(p) for p in spec.replace(";", ",").split(",")]
        if len(parts) != 3 or not all(0 <= p <= 255 for p in parts):
            fail(f"MORPH_MONO must be a colour name or r,g,b (got {spec!r})")
        r, g, b = parts
    return 0xFF000000 | (r << 16) | (g << 8) | b


def main() -> int:
    gds = os.environ.get("MORPH_GDS", "")
    png = os.environ.get("MORPH_PNG", "")
    if not gds or not os.path.isfile(gds):
        fail(f"input GDS not found: {gds!r}")
    if not png:
        fail("MORPH_PNG is not set")

    width = int(os.environ.get("MORPH_PNG_W", "1600"))
    height = int(os.environ.get("MORPH_PNG_H", "1600"))

    out_dir = os.path.dirname(os.path.abspath(png))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    view = pya.LayoutView()
    view.load_layout(gds, 0)
    view.max_hier()

    only_spec = os.environ.get("MORPH_ONLY_LAYERS", "").strip()
    hide_spec = os.environ.get("MORPH_HIDE_LAYERS", "").strip()
    mono_spec = os.environ.get("MORPH_MONO", "").strip()
    only = parse_layers(only_spec) if only_spec else None
    hide = parse_layers(hide_spec) if hide_spec else set()
    mono = parse_color(mono_spec) if mono_spec else None

    if only is not None or hide or mono is not None:
        it = view.begin_layers()
        while not it.at_end():
            props = it.current().dup()
            key = (props.source_layer, props.source_datatype)
            visible = True if only is None else key in only
            if key in hide:
                visible = False
            props.visible = visible
            if visible and mono is not None:
                props.fill_color = mono
                props.frame_color = mono
                props.fill_brightness = 0
                props.frame_brightness = 0
            view.set_layer_properties(it, props)
            it.next()

    zoom = os.environ.get("MORPH_ZOOM", "").strip()
    if zoom:
        parts = [float(p) for p in zoom.replace(";", ",").split(",")]
        if len(parts) != 4:
            fail(f"MORPH_ZOOM must be x0,y0,x1,y1 (got {zoom!r})")
        view.zoom_box(pya.DBox(*parts))
    else:
        view.zoom_fit()

    view.save_image(png, width, height)
    print(f"wrote {png} ({width}x{height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
