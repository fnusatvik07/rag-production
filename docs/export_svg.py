#!/usr/bin/env python3
"""Convert .excalidraw files to SVG for GitHub README embedding."""

import json
import math
import os
import html

DIAGRAMS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")

FONT_MAP = {1: "Virgil, Segoe UI Emoji", 2: "Helvetica, Arial, sans-serif", 3: "Cascadia, monospace"}


def _escape(s):
    return html.escape(s)


def _render_element(el):
    if el.get("isDeleted"):
        return ""

    t = el["type"]
    x, y, w, h = el["x"], el["y"], el["width"], el["height"]
    sc = el.get("strokeColor", "#1e1e1e")
    bg = el.get("backgroundColor", "transparent")
    sw = el.get("strokeWidth", 2)
    op = el.get("opacity", 100) / 100
    ss = el.get("strokeStyle", "solid")

    fill = bg if bg != "transparent" else "none"
    dash = 'stroke-dasharray="8 4"' if ss == "dashed" else ""
    base_style = f'stroke="{sc}" stroke-width="{sw}" fill="{fill}" opacity="{op}" {dash}'

    if t == "rectangle":
        rnd = el.get("roundness")
        rx = 8 if rnd and rnd.get("type") == 3 else 0
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" {base_style}/>'

    elif t == "ellipse":
        cx_e = x + w / 2
        cy_e = y + h / 2
        return f'<ellipse cx="{cx_e}" cy="{cy_e}" rx="{w / 2}" ry="{h / 2}" {base_style}/>'

    elif t == "diamond":
        cx_d = x + w / 2
        cy_d = y + h / 2
        pts = f"{cx_d},{y} {x + w},{cy_d} {cx_d},{y + h} {x},{cy_d}"
        return f'<polygon points="{pts}" {base_style}/>'

    elif t == "text":
        fs = el.get("fontSize", 20)
        ff = FONT_MAP.get(el.get("fontFamily", 1), "Virgil, Segoe UI Emoji")
        ta = el.get("textAlign", "left")
        text = el.get("text", "")
        lines = text.split("\n")
        lh = fs * 1.25

        anchor = {"left": "start", "center": "middle", "right": "end"}.get(ta, "start")
        if ta == "center":
            tx = x + w / 2
        elif ta == "right":
            tx = x + w
        else:
            tx = x

        parts = []
        for i, line in enumerate(lines):
            ty = y + fs * 0.85 + i * lh
            parts.append(
                f'<text x="{tx}" y="{ty}" font-size="{fs}" font-family="{ff}" '
                f'fill="{sc}" text-anchor="{anchor}" opacity="{op}">'
                f'{_escape(line)}</text>'
            )
        return "\n".join(parts)

    elif t == "arrow":
        pts = el.get("points", [])
        if len(pts) < 2:
            return ""
        path_parts = [f"M {x + pts[0][0]} {y + pts[0][1]}"]
        for p in pts[1:]:
            path_parts.append(f"L {x + p[0]} {y + p[1]}")
        path_d = " ".join(path_parts)

        # Arrowhead
        head = el.get("endArrowhead", "arrow")
        marker_id = ""
        marker_def = ""
        if head == "arrow" and len(pts) >= 2:
            last = pts[-1]
            prev = pts[-2]
            marker_id = f"ah_{id(el)}_{abs(hash(str(pts)))}"
            marker_def = (
                f'<defs><marker id="{marker_id}" markerWidth="10" markerHeight="7" '
                f'refX="10" refY="3.5" orient="auto"><polygon points="0 0, 10 3.5, 0 7" '
                f'fill="{sc}" opacity="{op}"/></marker></defs>'
            )

        marker_attr = f'marker-end="url(#{marker_id})"' if marker_id else ""
        return (
            f'{marker_def}'
            f'<path d="{path_d}" stroke="{sc}" stroke-width="{sw}" fill="none" '
            f'opacity="{op}" {dash} {marker_attr}/>'
        )

    elif t == "line":
        pts = el.get("points", [])
        if len(pts) < 2:
            return ""
        path_parts = [f"M {x + pts[0][0]} {y + pts[0][1]}"]
        for p in pts[1:]:
            path_parts.append(f"L {x + p[0]} {y + p[1]}")
        path_d = " ".join(path_parts)
        return (
            f'<path d="{path_d}" stroke="{sc}" stroke-width="{sw}" fill="none" '
            f'opacity="{op}" {dash}/>'
        )

    return ""


def convert(excalidraw_path, svg_path):
    with open(excalidraw_path) as f:
        data = json.load(f)

    elements = [e for e in data.get("elements", []) if not e.get("isDeleted")]
    if not elements:
        return

    # Compute bounding box
    padding = 30
    min_x = min(e["x"] for e in elements) - padding
    min_y = min(e["y"] for e in elements) - padding
    max_x = max(e["x"] + e["width"] for e in elements) + padding
    max_y = max(e["y"] + e["height"] for e in elements) + padding

    vw = max_x - min_x
    vh = max_y - min_y

    bg = data.get("appState", {}).get("viewBackgroundColor", "#ffffff")

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min_x} {min_y} {vw} {vh}" '
        f'width="{vw}" height="{vh}">',
        f'<rect x="{min_x}" y="{min_y}" width="{vw}" height="{vh}" fill="{bg}"/>',
    ]

    # Render elements in order (back to front)
    for el in elements:
        rendered = _render_element(el)
        if rendered:
            svg_parts.append(rendered)

    svg_parts.append("</svg>")

    with open(svg_path, "w") as f:
        f.write("\n".join(svg_parts))
    print(f"  {svg_path}")


if __name__ == "__main__":
    print("Exporting diagrams to SVG...")
    for name in os.listdir(DIAGRAMS_DIR):
        if name.endswith(".excalidraw"):
            src = os.path.join(DIAGRAMS_DIR, name)
            dst = os.path.join(DIAGRAMS_DIR, name.replace(".excalidraw", ".svg"))
            convert(src, dst)
    print("\nDone!")
