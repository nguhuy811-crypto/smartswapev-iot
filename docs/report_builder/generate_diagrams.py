"""Generate 22 high-DPI UML, Activity, Sequence, Class, ERD, and Architecture PNG diagrams
for SmartSwapEV-CSharp using self-contained HTML+SVG rendered via headless Chrome.
"""

from __future__ import annotations

import html
import math
import subprocess
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT_DIR / "docs" / "report_assets" / "diagrams"
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

FONT_FAMILY = "'Segoe UI', Arial, sans-serif"


def _esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def _wrap_svg(width: int, height: int, body: str, extra_defs: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; background: #ffffff; overflow: hidden; font-family: {FONT_FAMILY}; }}
  svg {{ display: block; width: {width}px; height: {height}px; }}
</style>
</head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <marker id="arrowSolid" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#111827"/>
    </marker>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#111827"/>
    </marker>
    <marker id="arrowOpen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5" fill="none" stroke="#111827" stroke-width="1.6"/>
    </marker>
    <marker id="inheritArrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto-start-reverse">
      <path d="M 1 1 L 11 6 L 1 11 z" fill="#ffffff" stroke="#111827" stroke-width="1.5"/>
    </marker>
    <marker id="diamondEmpty" viewBox="0 0 14 10" refX="13" refY="5" markerWidth="11" markerHeight="8" orient="auto-start-reverse">
      <path d="M 1 5 L 7 1 L 13 5 L 7 9 z" fill="#ffffff" stroke="#111827" stroke-width="1.4"/>
    </marker>
    <marker id="crowOne" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="10" markerHeight="10" orient="auto-start-reverse">
      <path d="M 6 1 L 6 11 M 10 1 L 10 11" stroke="#111827" stroke-width="1.5"/>
    </marker>
    <marker id="crowMany" viewBox="0 0 14 12" refX="12" refY="6" markerWidth="11" markerHeight="10" orient="auto-start-reverse">
      <path d="M 2 6 L 12 1 M 2 6 L 12 6 M 2 6 L 12 11 M 2 1 L 2 11" fill="none" stroke="#111827" stroke-width="1.4"/>
    </marker>
    <marker id="crowZeroMany" viewBox="0 0 16 12" refX="14" refY="6" markerWidth="13" markerHeight="10" orient="auto-start-reverse">
      <circle cx="3.5" cy="6" r="2.5" fill="#ffffff" stroke="#111827" stroke-width="1.3"/>
      <path d="M 6.5 6 L 14 1 M 6.5 6 L 14 6 M 6.5 6 L 14 11" fill="none" stroke="#111827" stroke-width="1.3"/>
    </marker>
    {extra_defs}
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" fill="#FFFFFF"/>
  <rect x="12" y="12" width="{width-24}" height="{height-24}" rx="8" fill="#FFFFFF" stroke="#D1D5DB" stroke-width="1.2"/>
  {body}
</svg>
</body>
</html>"""


def _render_png(html_str: str, out_path: Path, width: int, height: int) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".html", delete=False) as tf:
        tf.write(html_str)
        tmp_html = Path(tf.name)
    try:
        cmd = [
            str(CHROME_EXE),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={out_path}",
            tmp_html.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"Chrome screenshot failed for {out_path.name}: {res.stderr}")
    finally:
        tmp_html.unlink(missing_ok=True)


# =====================================================================
# 1. USE CASE DIAGRAMS (Hình 1 - Hình 5)
# =====================================================================
def _stick_actor(x: int, y: int, lines: list[str], color: str = "#111827") -> str:
    parts = [
        f'<circle cx="{x}" cy="{y-30}" r="14" fill="#FFFFFF" stroke="{color}" stroke-width="2.0"/>',
        f'<line x1="{x}" y1="{y-16}" x2="{x}" y2="{y+16}" stroke="{color}" stroke-width="2.0"/>',
        f'<line x1="{x-18}" y1="{y-4}" x2="{x+18}" y2="{y-4}" stroke="{color}" stroke-width="2.0"/>',
        f'<line x1="{x}" y1="{y+16}" x2="{x-14}" y2="{y+38}" stroke="{color}" stroke-width="2.0"/>',
        f'<line x1="{x}" y1="{y+16}" x2="{x+14}" y2="{y+38}" stroke="{color}" stroke-width="2.0"/>',
    ]
    for idx, line in enumerate(lines):
        parts.append(
            f'<text x="{x}" y="{y+56+idx*16}" text-anchor="middle" font-size="13" font-weight="700" fill="#000000">{_esc(line)}</text>'
        )
    return "\n".join(parts)


def build_usecase_svg(
    title: str,
    sys_label: str,
    left_actors: list[tuple[str, int, int, list[str]]],
    right_actors: list[tuple[str, int, int, list[str]]],
    usecases: list[tuple[str, int, int, int, int, list[str]]],
    links: list[tuple[str, str, str]],
    rel_links: list[tuple[str, str, str]] | None = None,
) -> tuple[str, int, int]:
    w, h = 1100, 650
    parts: list[str] = [
        f'<text x="{w//2}" y="42" text-anchor="middle" font-size="17" font-weight="700" fill="#000000">{_esc(title)}</text>',
        # System boundary
        f'<rect x="240" y="64" width="620" height="552" rx="10" fill="#F9FAFB" stroke="#111827" stroke-width="1.8"/>',
        f'<text x="550" y="90" text-anchor="middle" font-size="14" font-weight="700" fill="#000000">{_esc(sys_label)}</text>',
    ]

    actor_anchors: dict[str, tuple[int, int]] = {}
    for aid, ax, ay, alines in left_actors:
        parts.append(_stick_actor(ax, ay, alines, "#111827"))
        actor_anchors[aid] = (ax + 24, ay)
    for aid, ax, ay, alines in right_actors:
        parts.append(_stick_actor(ax, ay, alines, "#111827"))
        actor_anchors[aid] = (ax - 24, ay)

    uc_map: dict[str, tuple[int, int, int, int]] = {}
    for uid, cx, cy, rx, ry, _ in usecases:
        uc_map[uid] = (cx, cy, rx, ry)

    # Association lines first (behind ovals)
    for aid, uid, side in links:
        ax, ay = actor_anchors[aid]
        cx, cy, rx, _ = uc_map[uid]
        tx = cx - rx if side == "L" else cx + rx
        parts.append(f'<line x1="{ax}" y1="{ay}" x2="{tx}" y2="{cy}" stroke="#374151" stroke-width="1.5"/>')

    if rel_links:
        for u1, u2, label in rel_links:
            x1, y1, rx1, ry1 = uc_map[u1]
            x2, y2, rx2, ry2 = uc_map[u2]
            dx, dy = x2 - x1, y2 - y1
            dist = max(1.0, math.hypot(dx, dy))
            sx = x1 + (dx / dist) * (rx1 * 0.85)
            sy = y1 + (dy / dist) * (ry1 * 0.9)
            ex = x2 - (dx / dist) * (rx2 * 0.85)
            ey = y2 - (dy / dist) * (ry2 * 0.9)
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            parts.append(
                f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" '
                f'stroke="#4B5563" stroke-width="1.4" stroke-dasharray="5,4" marker-end="url(#arrowOpen)"/>'
            )
            parts.append(
                f'<rect x="{mx-40:.1f}" y="{my-10:.1f}" width="80" height="18" rx="4" fill="#F9FAFB"/>'
                f'<text x="{mx:.1f}" y="{my+3:.1f}" text-anchor="middle" font-size="10.5" font-style="italic" fill="#111827">{_esc(label)}</text>'
            )

    # Use case ovals
    for uid, cx, cy, rx, ry, ulines in usecases:
        parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#FFFFFF" stroke="#111827" stroke-width="1.6"/>'
        )
        start_y = cy - (len(ulines) - 1) * 8 + 4
        for idx, line in enumerate(ulines):
            parts.append(
                f'<text x="{cx}" y="{start_y + idx*16}" text-anchor="middle" font-size="12.5" font-weight="600" fill="#000000">{_esc(line)}</text>'
            )

    return _wrap_svg(w, h, "\n".join(parts)), w, h


# =====================================================================
# 2. ACTIVITY DIAGRAMS (Hình 6 - Hình 11)
# =====================================================================
def build_activity_svg(
    title: str,
    width: int,
    height: int,
    nodes: list[dict],
    edges: list[dict],
    lanes: list[tuple[int, int, int, int, str]] | None = None,
) -> tuple[str, int, int]:
    parts: list[str] = [
        f'<text x="{width//2}" y="40" text-anchor="middle" font-size="16.5" font-weight="700" fill="#000000">{_esc(title)}</text>'
    ]
    if lanes:
        for lx, ly, lw, lh, lname in lanes:
            parts.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.2"/>')
            parts.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="30" rx="6" fill="#E5E7EB" stroke="#374151" stroke-width="1"/>')
            parts.append(f'<text x="{lx + lw//2}" y="{ly+20}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">{_esc(lname)}</text>')

    # Edges first
    for e in edges:
        pts = e["pts"]
        d = "M " + " L ".join(f"{x},{y}" for x, y in pts)
        dash = ' stroke-dasharray="5,4"' if e.get("dashed") else ""
        parts.append(f'<path d="{d}" fill="none" stroke="#111827" stroke-width="1.5"{dash} marker-end="url(#arrowSolid)"/>')
        if e.get("label"):
            lx, ly = e["label_pos"]
            lbl = e["label"]
            bw = max(38, len(lbl) * 7 + 12)
            parts.append(f'<rect x="{lx - bw/2:.1f}" y="{ly-10}" width="{bw:.1f}" height="18" rx="3" fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.8"/>')
            parts.append(f'<text x="{lx}" y="{ly+3}" text-anchor="middle" font-size="11" font-weight="600" fill="#000000">{_esc(lbl)}</text>')

    # Nodes
    for n in nodes:
        kind = n["kind"]
        x, y = n["x"], n["y"]
        if kind == "start":
            parts.append(f'<circle cx="{x}" cy="{y}" r="12" fill="#000000"/>')
        elif kind == "end":
            parts.append(f'<circle cx="{x}" cy="{y}" r="13" fill="#FFFFFF" stroke="#000000" stroke-width="2.2"/>')
            parts.append(f'<circle cx="{x}" cy="{y}" r="7.5" fill="#000000"/>')
        elif kind == "fork":
            fw = n.get("w", 160)
            parts.append(f'<rect x="{x - fw//2}" y="{y-4}" width="{fw}" height="8" rx="3" fill="#111827"/>')
        elif kind == "decision":
            rw, rh = n.get("w", 160), n.get("h", 64)
            hw, hh = rw // 2, rh // 2
            pts = f"{x},{y-hh} {x+hw},{y} {x},{y+hh} {x-hw},{y}"
            parts.append(f'<polygon points="{pts}" fill="#F3F4F6" stroke="#111827" stroke-width="1.6"/>')
            lines = n["lines"]
            sy = y - (len(lines) - 1) * 7 + 4
            for i, line in enumerate(lines):
                parts.append(f'<text x="{x}" y="{sy + i*14}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#000000">{_esc(line)}</text>')
        else:
            rw, rh = n.get("w", 210), n.get("h", 48)
            parts.append(
                f'<rect x="{x - rw//2}" y="{y - rh//2}" width="{rw}" height="{rh}" rx="8" '
                f'fill="#FFFFFF" stroke="#111827" stroke-width="1.5"/>'
            )
            lines = n["lines"]
            sy = y - (len(lines) - 1) * 8 + 4
            for i, line in enumerate(lines):
                parts.append(f'<text x="{x}" y="{sy + i*15}" text-anchor="middle" font-size="12" font-weight="600" fill="#000000">{_esc(line)}</text>')

    return _wrap_svg(width, height, "\n".join(parts)), width, height


# =====================================================================
# 3. SEQUENCE DIAGRAMS (Hình 12 - Hình 17)
# =====================================================================
def build_sequence_svg(
    title: str,
    participants: list[tuple[str, str]],
    messages: list[dict],
    blocks: list[dict] | None = None,
    width: int = 1180,
) -> tuple[str, int, int]:
    n = len(participants)
    margin_x = 85
    usable_w = width - 2 * margin_x
    xs = [int(margin_x + (usable_w * i) / max(1, n - 1)) for i in range(n)]
    p_idx = {pid: i for i, (pid, _) in enumerate(participants)}

    top_y = 104
    row_h = 38
    bottom_y = top_y + 34 + len(messages) * row_h + 26
    height = bottom_y + 62

    parts: list[str] = [
        f'<text x="{width//2}" y="38" text-anchor="middle" font-size="16.5" font-weight="700" fill="#000000">{_esc(title)}</text>'
    ]

    # Lifelines
    for i, (_, label) in enumerate(participants):
        x = xs[i]
        parts.append(f'<line x1="{x}" y1="{top_y}" x2="{x}" y2="{bottom_y}" stroke="#6B7280" stroke-width="1.3" stroke-dasharray="6,5"/>')

    # Alt / Loop / Opt blocks
    if blocks:
        for blk in blocks:
            x1 = xs[p_idx[blk["left"]]] - 64
            x2 = xs[p_idx[blk["right"]]] + 64
            y1 = top_y + 20 + blk["start_row"] * row_h
            y2 = top_y + 20 + (blk["end_row"] + 1) * row_h - 6
            parts.append(
                f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" rx="4" '
                f'fill="#F9FAFB" fill-opacity="0.6" stroke="#374151" stroke-width="1.2"/>'
            )
            tag = blk["kind"]
            parts.append(f'<polygon points="{x1},{y1} {x1+56},{y1} {x1+48},{y1+20} {x1},{y1+20}" fill="#111827"/>')
            parts.append(f'<text x="{x1+24}" y="{y1+14}" text-anchor="middle" font-size="11" font-weight="700" fill="#FFFFFF">{_esc(tag)}</text>')
            if blk.get("cond"):
                parts.append(f'<text x="{x1+66}" y="{y1+14}" font-size="11.5" font-weight="700" fill="#000000">{_esc(blk["cond"])}</text>')
            if blk.get("else_row") is not None:
                ey = top_y + 20 + blk["else_row"] * row_h
                parts.append(f'<line x1="{x1}" y1="{ey}" x2="{x2}" y2="{ey}" stroke="#4B5563" stroke-width="1.1" stroke-dasharray="5,4"/>')
                if blk.get("else_cond"):
                    parts.append(f'<text x="{x1+14}" y="{ey+14}" font-size="11.5" font-weight="700" fill="#000000">{_esc(blk["else_cond"])}</text>')

    # Messages
    for r, m in enumerate(messages):
        y = top_y + 42 + r * row_h
        i1 = p_idx[m["from"]]
        i2 = p_idx[m["to"]]
        x1, x2 = xs[i1], xs[i2]
        dashed = m.get("dashed", False)
        color = "#111827"
        if i1 == i2:
            # Self-call
            parts.append(
                f'<path d="M {x1},{y-8} L {x1+58},{y-8} L {x1+58},{y+10} L {x1+2},{y+10}" '
                f'fill="none" stroke="{color}" stroke-width="1.5" marker-end="url(#arrowSolid)"/>'
            )
            parts.append(
                f'<rect x="{x1+62}" y="{y-10}" width="{min(260, len(m["text"])*6.5+14):.0f}" height="18" rx="3" fill="#FFFFFF" fill-opacity="0.95"/>'
                f'<text x="{x1+66}" y="{y+3}" font-size="11.2" font-weight="600" fill="#000000">{_esc(m["text"])}</text>'
            )
        else:
            dash_attr = ' stroke-dasharray="5,4"' if dashed else ""
            parts.append(
                f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="1.5"{dash_attr} marker-end="url(#arrowSolid)"/>'
            )
            mx = (x1 + x2) // 2
            lbl = m["text"]
            bw = min(abs(x2 - x1) + 90, len(lbl) * 6.3 + 16)
            parts.append(f'<rect x="{mx - bw/2:.1f}" y="{y-19}" width="{bw:.1f}" height="16" rx="3" fill="#FFFFFF" fill-opacity="0.95"/>')
            parts.append(f'<text x="{mx}" y="{y-7}" text-anchor="middle" font-size="11.2" font-weight="600" fill="#000000">{_esc(lbl)}</text>')

    # Top and bottom participant boxes
    for i, (_, label) in enumerate(participants):
        x = xs[i]
        lines = label.split("\n")
        box_w = max(124, max(len(l) for l in lines) * 7.6 + 20)
        box_h = 26 + len(lines) * 14
        for by in (top_y - box_h, bottom_y):
            parts.append(
                f'<rect x="{x - box_w//2}" y="{by}" width="{box_w}" height="{box_h}" rx="5" '
                f'fill="#F3F4F6" stroke="#111827" stroke-width="1.5"/>'
            )
            for li, line in enumerate(lines):
                parts.append(
                    f'<text x="{x}" y="{by + 19 + li*15}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#000000">{_esc(line)}</text>'
                )

    return _wrap_svg(width, height, "\n".join(parts)), width, height


# =====================================================================
# 4. CLASS DIAGRAMS (Hình 18 - Hình 20)
# =====================================================================
def build_class_svg(
    title: str,
    width: int,
    height: int,
    classes: list[dict],
    relations: list[dict],
) -> tuple[str, int, int]:
    parts: list[str] = [
        f'<text x="{width//2}" y="38" text-anchor="middle" font-size="16.5" font-weight="700" fill="#000000">{_esc(title)}</text>'
    ]

    # Relations behind boxes
    for rel in relations:
        pts = rel["pts"]
        d = "M " + " L ".join(f"{x},{y}" for x, y in pts)
        kind = rel.get("kind", "assoc")
        dash = ' stroke-dasharray="5,4"' if kind in ("uses", "impl") else ""
        marker = {
            "inherit": "url(#inheritArrow)",
            "impl": "url(#inheritArrow)",
            "uses": "url(#arrowOpen)",
            "comp": "url(#diamondEmpty)",
            "assoc": "url(#arrowSolid)",
            "plain": "",
        }.get(kind, "url(#arrowSolid)")
        m_attr = f' marker-end="{marker}"' if marker else ""
        parts.append(f'<path d="{d}" fill="none" stroke="#111827" stroke-width="1.5"{dash}{m_attr}/>')
        if rel.get("label"):
            lx, ly = rel["label_pos"]
            lbl = rel["label"]
            bw = len(lbl) * 6.5 + 12
            parts.append(f'<rect x="{lx - bw/2:.1f}" y="{ly-10}" width="{bw:.1f}" height="17" rx="3" fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.8"/>')
            parts.append(f'<text x="{lx}" y="{ly+2}" text-anchor="middle" font-size="10.8" font-style="italic" fill="#000000">{_esc(lbl)}</text>')
        if rel.get("m1"):
            mx, my = rel["m1_pos"]
            parts.append(f'<text x="{mx}" y="{my}" font-size="11" font-weight="700" fill="#000000">{_esc(rel["m1"])}</text>')
        if rel.get("m2"):
            mx, my = rel["m2_pos"]
            parts.append(f'<text x="{mx}" y="{my}" font-size="11" font-weight="700" fill="#000000">{_esc(rel["m2"])}</text>')

    # Class boxes
    for cls in classes:
        x, y, w = cls["x"], cls["y"], cls["w"]
        attrs = cls.get("attrs", [])
        methods = cls.get("methods", [])
        stereo = cls.get("stereo", "")
        hdr_h = 42 if stereo else 30
        attr_h = max(12, len(attrs) * 16 + 10) if attrs else 0
        meth_h = max(12, len(methods) * 16 + 10) if methods else 0
        total_h = hdr_h + attr_h + meth_h

        hdr_fill = "#E5E7EB"
        stroke = "#111827"
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{total_h}" rx="5" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"/>')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{hdr_h}" rx="5" fill="{hdr_fill}" stroke="{stroke}" stroke-width="1.2"/>')
        parts.append(f'<rect x="{x}" y="{y+hdr_h-6}" width="{w}" height="6" fill="{hdr_fill}"/>')
        if stereo:
            parts.append(f'<text x="{x+w//2}" y="{y+15}" text-anchor="middle" font-size="10.5" font-style="italic" fill="#111827">{_esc(stereo)}</text>')
            parts.append(f'<text x="{x+w//2}" y="{y+33}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">{_esc(cls["name"])}</text>')
        else:
            parts.append(f'<text x="{x+w//2}" y="{y+20}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">{_esc(cls["name"])}</text>')

        cur_y = y + hdr_h
        if attrs:
            parts.append(f'<line x1="{x}" y1="{cur_y}" x2="{x+w}" y2="{cur_y}" stroke="{stroke}" stroke-width="1.1"/>')
            for i, a in enumerate(attrs):
                parts.append(f'<text x="{x+10}" y="{cur_y + 16 + i*16}" font-size="11" fill="#000000">{_esc(a)}</text>')
            cur_y += attr_h
        if methods:
            parts.append(f'<line x1="{x}" y1="{cur_y}" x2="{x+w}" y2="{cur_y}" stroke="{stroke}" stroke-width="1.1"/>')
            for i, m in enumerate(methods):
                parts.append(f'<text x="{x+10}" y="{cur_y + 16 + i*16}" font-size="11" fill="#000000">{_esc(m)}</text>')

    return _wrap_svg(width, height, "\n".join(parts)), width, height


# =====================================================================
# 5. SPECIFIC DIAGRAMS DATA
# =====================================================================
def generate_all() -> list[tuple[str, str]]:
    generated: list[tuple[str, str]] = []

    # ---- HÌNH 1: UC AUTH ----
    svg, w, h = build_usecase_svg(
        "Biểu đồ Use Case: Phân hệ Xác thực, Tài khoản và Bảo mật đa kênh",
        "Hệ thống SmartSwapEV — Xác thực & Hồ sơ",
        [
            ("RIDER", 110, 260, ["Khách hàng", "(RIDER)"]),
            ("ADMIN", 110, 480, ["Quản trị viên", "(ADMIN)"]),
        ],
        [],
        [
            ("uc1", 550, 145, 195, 27, ["Đăng nhập mật khẩu (SĐT/Gmail)"]),
            ("uc2", 550, 212, 185, 27, ["Đăng nhập bằng mã OTP SMS"]),
            ("uc3", 550, 279, 200, 27, ["Đăng nhập Sinh trắc học (WebAuthn)"]),
            ("uc4", 550, 346, 185, 27, ["Dùng thử nhanh (Guest Trial)"]),
            ("uc5", 550, 413, 185, 27, ["Đăng ký tài khoản (+50.000đ & Pin)"]),
            ("uc6", 550, 480, 195, 27, ["Cập nhật hồ sơ & Đổi mật khẩu"]),
            ("uc7", 550, 547, 200, 27, ["Quản lý thiết bị vân tay & Cấp mã QR"]),
        ],
        [
            ("RIDER", "uc1", "L"), ("RIDER", "uc2", "L"), ("RIDER", "uc3", "L"),
            ("RIDER", "uc4", "L"), ("RIDER", "uc5", "L"), ("RIDER", "uc6", "L"), ("RIDER", "uc7", "L"),
            ("ADMIN", "uc1", "L"), ("ADMIN", "uc6", "L"),
        ],
    )
    p = OUT_DIR / "fig01_uc_auth.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Use Case phân hệ Xác thực, Tài khoản và Bảo mật đa kênh"))

    # ---- HÌNH 2: UC SWAP ----
    svg, w, h = build_usecase_svg(
        "Biểu đồ Use Case: Phân hệ Tìm trạm và Đổi pin tự động (QR / RFID)",
        "Hệ thống SmartSwapEV — Đổi pin tự động",
        [("RIDER", 110, 320, ["Khách hàng", "(RIDER)"])],
        [("HW", 990, 320, ["Tủ đổi pin", "ESP32 (Tầng 1)"])],
        [
            ("uc1", 550, 140, 205, 27, ["Tìm trạm gần nhất & Xem lưới 6 ngăn"]),
            ("uc2", 550, 208, 195, 27, ["Khởi tạo phiên đổi pin qua mã QR"]),
            ("uc3", 550, 276, 195, 27, ["Quẹt thẻ RFID khởi tạo đổi pin"]),
            ("uc4", 550, 344, 210, 27, ["Đặt pin cũ vào ngăn & Kiểm định BMS"]),
            ("uc5", 550, 412, 205, 27, ["Nhận pin đầy & Khóa ngăn tự động"]),
            ("uc6", 550, 480, 195, 27, ["Hủy phiên đổi pin (khi chưa trả pin)"]),
            ("uc7", 550, 548, 205, 27, ["Theo dõi Pin cá nhân & Lịch sử đổi"]),
        ],
        [
            ("RIDER", "uc1", "L"), ("RIDER", "uc2", "L"), ("RIDER", "uc4", "L"),
            ("RIDER", "uc5", "L"), ("RIDER", "uc6", "L"), ("RIDER", "uc7", "L"),
            ("HW", "uc3", "R"), ("HW", "uc4", "R"), ("HW", "uc5", "R"),
        ],
    )
    p = OUT_DIR / "fig02_uc_swap.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Use Case phân hệ Tìm trạm và Đổi pin tự động (QR/RFID)"))

    # ---- HÌNH 3: UC WALLET & REWARDS ----
    svg, w, h = build_usecase_svg(
        "Biểu đồ Use Case: Phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá",
        "Hệ thống SmartSwapEV — Ví, Thanh toán & Tri ân",
        [("RIDER", 110, 310, ["Khách hàng", "(RIDER)"])],
        [("ADMIN", 990, 330, ["Quản trị viên", "(ADMIN)"])],
        [
            ("uc1", 550, 140, 205, 26, ["Nạp tiền ví (MoMo, ZaloPay, Bank, Thẻ)"]),
            ("uc2", 550, 204, 205, 26, ["Thanh toán tự động theo ΔkWh & Hạng"]),
            ("uc3", 550, 268, 205, 26, ["Xem thống kê chi tiêu 7 ngày & CO₂"]),
            ("uc4", 550, 332, 205, 26, ["Điểm danh 7 ngày, Hộp quà, Đổi điểm"]),
            ("uc5", 550, 396, 195, 26, ["Gửi đánh giá 1 lần & Nhận thưởng"]),
            ("uc6", 550, 460, 200, 26, ["Quản lý mã ưu đãi (Thêm / Xóa)"]),
            ("uc7", 550, 524, 200, 26, ["Cộng tiền / Hoàn tiền ví khách hàng"]),
            ("uc8", 550, 582, 200, 25, ["Xem danh sách đánh giá & Xuất CSV"]),
        ],
        [
            ("RIDER", "uc1", "L"), ("RIDER", "uc2", "L"), ("RIDER", "uc3", "L"),
            ("RIDER", "uc4", "L"), ("RIDER", "uc5", "L"),
            ("ADMIN", "uc6", "R"), ("ADMIN", "uc7", "R"), ("ADMIN", "uc8", "R"),
        ],
    )
    p = OUT_DIR / "fig03_uc_wallet_rewards.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Use Case phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá"))

    # ---- HÌNH 4: UC STATION & BMS ----
    svg, w, h = build_usecase_svg(
        "Biểu đồ Use Case: Phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS",
        "Hệ thống SmartSwapEV — Quản trị Hạ tầng & BMS",
        [("ADMIN", 110, 320, ["Quản trị viên", "(ADMIN)"])],
        [
            ("HW", 990, 230, ["Tủ đổi pin", "ESP32 (Tầng 1)"]),
            ("WD", 990, 450, ["Watchdog nền", "(4 giây / chu kỳ)"]),
        ],
        [
            ("uc1", 550, 142, 200, 26, ["Gửi Telemetry cảm biến & BMS định kỳ"]),
            ("uc2", 550, 206, 200, 26, ["Giám sát mạng lưới trạm & 12 viên pin"]),
            ("uc3", 550, 270, 200, 26, ["Mở / Khóa ngăn tủ & Điều chỉnh sạc 2–25A"]),
            ("uc4", 550, 334, 200, 26, ["Bật / Tắt Sạc, Quạt thông gió, Còi báo"]),
            ("uc5", 550, 398, 200, 26, ["Cách ly & Sửa chữa ngăn tủ lỗi BMS"]),
            ("uc6", 550, 462, 200, 26, ["Chuyển chế độ Bảo trì trạm (Maintenance)"]),
            ("uc7", 550, 526, 205, 26, ["Kiểm tra Heartbeat & Hủy phiên quá hạn"]),
        ],
        [
            ("ADMIN", "uc2", "L"), ("ADMIN", "uc3", "L"), ("ADMIN", "uc4", "L"),
            ("ADMIN", "uc5", "L"), ("ADMIN", "uc6", "L"),
            ("HW", "uc1", "R"), ("HW", "uc3", "R"), ("HW", "uc4", "R"),
            ("WD", "uc7", "R"),
        ],
    )
    p = OUT_DIR / "fig04_uc_station_bms.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Use Case phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS"))

    # ---- HÌNH 5: UC SAFETY & NOC ----
    svg, w, h = build_usecase_svg(
        "Biểu đồ Use Case: Phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC",
        "Hệ thống SmartSwapEV — An toàn & Trung tâm NOC",
        [("ADMIN", 110, 330, ["Quản trị viên", "(ADMIN)"])],
        [
            ("HW", 990, 210, ["Tủ đổi pin", "ESP32 (Edge)"]),
            ("AR", 990, 450, ["Auto-Resolver", "(3 giây / chu kỳ)"]),
        ],
        [
            ("uc1", 550, 140, 205, 26, ["Tự bảo vệ Edge Fail-Safe tại biên"]),
            ("uc2", 550, 202, 205, 26, ["Đánh giá luật an toàn BMS & Chống trùng lặp"]),
            ("uc3", 550, 264, 205, 26, ["Xác nhận / Đóng cảnh báo & Đặt lại báo động"]),
            ("uc4", 550, 326, 205, 26, ["Quản lý sự cố và chuyển chế độ bảo trì"]),
            ("uc5", 550, 388, 210, 26, ["Theo dõi tiến trình xử lý / Tự động hoàn tất"]),
            ("uc6", 550, 450, 205, 26, ["Cấu hình ngưỡng an toàn & Đơn giá cước"]),
            ("uc7", 550, 512, 205, 26, ["Phát thông báo toàn trạm & Xem Audit Log"]),
            ("uc8", 550, 574, 205, 26, ["Xem tổng quan Doanh thu & Xuất báo cáo CSV"]),
        ],
        [
            ("HW", "uc1", "R"), ("HW", "uc2", "R"),
            ("AR", "uc5", "R"),
            ("ADMIN", "uc3", "L"), ("ADMIN", "uc4", "L"), ("ADMIN", "uc5", "L"),
            ("ADMIN", "uc6", "L"), ("ADMIN", "uc7", "L"), ("ADMIN", "uc8", "L"),
        ],
    )
    p = OUT_DIR / "fig05_uc_safety_noc.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Use Case phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC"))

    # ---- HÌNH 6: ACTIVITY AUTH ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Guest)",
        1100, 740,
        nodes=[
            {"kind": "start", "x": 550, "y": 78},
            {"kind": "act", "x": 550, "y": 134, "w": 260, "h": 44, "lines": ["Người dùng chọn phương thức", "truy cập trên màn hình Auth"]},
            {"kind": "decision", "x": 550, "y": 224, "w": 220, "h": 62, "lines": ["Chọn kênh xác thực nào?"]},
            {"kind": "act", "x": 160, "y": 330, "w": 210, "h": 54, "lines": ["Mật khẩu (SĐT/Gmail)", "Verify PBKDF2-SHA256"]},
            {"kind": "act", "x": 420, "y": 330, "w": 210, "h": 54, "lines": ["OTP SMS: Gửi mã 6 số", "TTL 300s, tối đa 5 lần sai"]},
            {"kind": "act", "x": 680, "y": 330, "w": 210, "h": 54, "lines": ["Sinh trắc học: Đối chiếu", "SHA-256(device_secret)"]},
            {"kind": "act", "x": 940, "y": 330, "w": 210, "h": 54, "lines": ["Đăng ký / Dùng thử Guest", "+50.000đ & cấp pin BAT-LFP"]},
            {"kind": "decision", "x": 550, "y": 442, "w": 200, "h": 60, "lines": ["Xác thực hợp lệ?"]},
            {"kind": "act", "x": 220, "y": 442, "w": 230, "h": 48, "lines": ["Trả mã lỗi 400/401/409/429", "Hiển thị thông báo tiếng Việt"]},
            {"kind": "act", "x": 550, "y": 548, "w": 310, "h": 48, "lines": ["Ký HMAC-SHA256 Access Token (TTL 24h)", "Truy xuất active_battery & active_swap"]},
            {"kind": "act", "x": 550, "y": 626, "w": 310, "h": 44, "lines": ["Mở luồng SSE /api/stream & Vào Dashboard"]},
            {"kind": "end", "x": 550, "y": 692},
        ],
        edges=[
            {"pts": [(550, 90), (550, 112)]},
            {"pts": [(550, 156), (550, 193)]},
            {"pts": [(440, 224), (160, 224), (160, 303)], "label": "Mật khẩu", "label_pos": (280, 214)},
            {"pts": [(485, 240), (420, 260), (420, 303)], "label": "OTP SMS", "label_pos": (428, 275)},
            {"pts": [(615, 240), (680, 260), (680, 303)], "label": "Vân tay", "label_pos": (675, 275)},
            {"pts": [(660, 224), (940, 224), (940, 303)], "label": "Đăng ký / Guest", "label_pos": (820, 214)},
            {"pts": [(160, 357), (160, 392), (550, 392), (550, 412)]},
            {"pts": [(420, 357), (420, 392), (550, 392)]},
            {"pts": [(680, 357), (680, 392), (550, 392)]},
            {"pts": [(940, 357), (940, 392), (550, 392)]},
            {"pts": [(450, 442), (335, 442)], "label": "Không", "label_pos": (395, 430), "color": "#B91C1C"},
            {"pts": [(105, 442), (70, 442), (70, 134), (420, 134)], "dashed": True},
            {"pts": [(550, 472), (550, 524)], "label": "Có", "label_pos": (572, 498), "color": "#1E40AF"},
            {"pts": [(550, 572), (550, 604)]},
            {"pts": [(550, 648), (550, 679)]},
        ],
    )
    p = OUT_DIR / "fig06_act_auth.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Dùng thử)"))

    # ---- HÌNH 7: ACTIVITY SWAP ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Đổi pin tự động QR / RFID và Kiểm định BMS pin trả lại",
        1180, 830,
        nodes=[
            {"kind": "start", "x": 590, "y": 74},
            {"kind": "act", "x": 590, "y": 124, "w": 320, "h": 42, "lines": ["Khách tạo QR động hoặc quẹt thẻ RFID"]},
            {"kind": "decision", "x": 590, "y": 210, "w": 360, "h": 76, "lines": ["Trạm ONLINE, ví ≥ phí mở tủ,", "có ngăn EMPTY & READY (SoC≥80%)?"]},
            {"kind": "act", "x": 195, "y": 210, "w": 280, "h": 52, "lines": ["Từ chối 400/409 (ví dụ:", "STATION_EMERGENCY / NO_EMPTY_SLOT)"]},
            {"kind": "act", "x": 590, "y": 304, "w": 360, "h": 46, "lines": ["Giữ chỗ 2 ngăn (RESERVED), mở khóa ngăn trả", "(UNLOCK_SLOT), trạng thái AWAITING_RETURN"]},
            {"kind": "act", "x": 590, "y": 378, "w": 360, "h": 44, "lines": ["Khách đặt pin cũ vào tủ & đóng cửa (Tầng 1)"]},
            {"kind": "decision", "x": 590, "y": 462, "w": 330, "h": 74, "lines": ["Kiểm định BMS pin cũ đạt chuẩn?", "(T<60°C, ΔV≤120mV, SoH≥75%)"]},
            {"kind": "act", "x": 195, "y": 462, "w": 250, "h": 58, "lines": ["Gắn QUARANTINE hoặc FAULT,", "ngắt sạc, sinh cảnh báo BMS"]},
            {"kind": "act", "x": 965, "y": 462, "w": 250, "h": 54, "lines": ["Gắn CHARGING (hoặc READY),", "bật relay sạc cho pin trả lại"]},
            {"kind": "act", "x": 590, "y": 562, "w": 360, "h": 46, "lines": ["Khóa ngăn trả (LOCK_SLOT), mở ngăn cấp", "(UNLOCK_SLOT), chuyển sang DISPENSING"]},
            {"kind": "act", "x": 590, "y": 636, "w": 360, "h": 44, "lines": ["Khách rút pin mới, tính tiền ΔWh & trừ ví"]},
            {"kind": "act", "x": 590, "y": 710, "w": 360, "h": 46, "lines": ["Cập nhật COMPLETED, phát SSE swap_update/payment"]},
            {"kind": "end", "x": 590, "y": 780},
        ],
        edges=[
            {"pts": [(590, 86), (590, 103)]},
            {"pts": [(590, 145), (590, 172)]},
            {"pts": [(410, 210), (335, 210)], "label": "Không", "label_pos": (374, 198), "color": "#B91C1C"},
            {"pts": [(55, 210), (32, 210), (32, 780), (577, 780)], "dashed": True},
            {"pts": [(590, 248), (590, 281)], "label": "Đủ điều kiện", "label_pos": (638, 265), "color": "#1E40AF"},
            {"pts": [(590, 327), (590, 356)]},
            {"pts": [(590, 400), (590, 425)]},
            {"pts": [(425, 462), (320, 462)], "label": "Lỗi BMS", "label_pos": (374, 449), "color": "#B91C1C"},
            {"pts": [(755, 462), (840, 462)], "label": "Đạt chuẩn", "label_pos": (796, 449), "color": "#1E40AF"},
            {"pts": [(195, 491), (195, 562), (410, 562)]},
            {"pts": [(965, 489), (965, 562), (770, 562)]},
            {"pts": [(590, 585), (590, 614)]},
            {"pts": [(590, 658), (590, 687)]},
            {"pts": [(590, 733), (590, 767)]},
        ],
    )
    p = OUT_DIR / "fig07_act_swap.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Đổi pin tự động QR/RFID và Kiểm định BMS pin trả lại"))

    # ---- HÌNH 8: ACTIVITY BILLING ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh",
        1060, 740,
        nodes=[
            {"kind": "start", "x": 530, "y": 74},
            {"kind": "decision", "x": 530, "y": 144, "w": 220, "h": 58, "lines": ["Nghiệp vụ Ví / Thanh toán?"]},
            {"kind": "act", "x": 220, "y": 244, "w": 240, "h": 54, "lines": ["Nạp ví (MoMo/ZaloPay/Bank/Thẻ)", "Kiểm tra số tiền ∈ [1..50.000.000đ]"]},
            {"kind": "act", "x": 220, "y": 344, "w": 240, "h": 48, "lines": ["Cộng wallet_balance_vnd", "Ghi transactions (tx_type=TOPUP)"]},
            {"kind": "act", "x": 820, "y": 244, "w": 280, "h": 58, "lines": ["Tính năng lượng cấp ΔWh =", "max(0, (SoC_nhận - SoC_trả)/100 × 1800)"]},
            {"kind": "act", "x": 820, "y": 334, "w": 280, "h": 54, "lines": ["Tính phí gốc (làm tròn 100đ):", "10.000đ + (ΔWh/1000) × 5.000đ"]},
            {"kind": "act", "x": 820, "y": 420, "w": 280, "h": 54, "lines": ["Trừ giảm giá Voucher (fixed/pct)", "+ Giảm hạng thành viên (0/5/10/15%)"]},
            {"kind": "decision", "x": 820, "y": 510, "w": 210, "h": 60, "lines": ["Số dư ví ≥ phí cuối?"]},
            {"kind": "act", "x": 490, "y": 510, "w": 220, "h": 48, "lines": ["Báo lỗi 400 INSUFFICIENT_BALANCE", "Yêu cầu nạp thêm tiền"]},
            {"kind": "act", "x": 820, "y": 604, "w": 280, "h": 48, "lines": ["Trừ ví nguyên tử, tạo SWAP_PAYMENT", "Cộng điểm thưởng & Tác động xanh"]},
            {"kind": "end", "x": 530, "y": 688},
        ],
        edges=[
            {"pts": [(530, 86), (530, 115)]},
            {"pts": [(420, 144), (220, 144), (220, 217)], "label": "Nạp tiền ví", "label_pos": (300, 133)},
            {"pts": [(640, 144), (820, 144), (820, 215)], "label": "Thanh toán đổi pin", "label_pos": (740, 133)},
            {"pts": [(220, 271), (220, 320)]},
            {"pts": [(220, 368), (220, 688), (517, 688)]},
            {"pts": [(820, 273), (820, 307)]},
            {"pts": [(820, 361), (820, 393)]},
            {"pts": [(820, 447), (820, 480)]},
            {"pts": [(715, 510), (600, 510)], "label": "Không", "label_pos": (660, 498), "color": "#B91C1C"},
            {"pts": [(380, 510), (350, 510), (350, 244), (340, 244)], "dashed": True},
            {"pts": [(820, 540), (820, 580)], "label": "Đủ số dư", "label_pos": (856, 560), "color": "#1E40AF"},
            {"pts": [(820, 628), (820, 688), (543, 688)]},
        ],
    )
    p = OUT_DIR / "fig08_act_billing.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh"))

    # ---- HÌNH 9: ACTIVITY 2-LAYER SAFETY ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)",
        1140, 760,
        lanes=[
            (30, 60, 520, 675, "LỚP 1 — TỦ ĐỔI PIN BIÊN ESP32 (EDGE FAIL-SAFE)"),
            (590, 60, 520, 675, "LỚP 2 — BACKEND BMSSafetyEngine (TẦNG 2)"),
        ],
        nodes=[
            {"kind": "start", "x": 290, "y": 115},
            {"kind": "act", "x": 290, "y": 175, "w": 360, "h": 46, "lines": ["Đọc DHT22 (nhiệt tủ), MQ-2 (khói), CAN BMS 6 ngăn"]},
            {"kind": "decision", "x": 290, "y": 265, "w": 290, "h": 64, "lines": ["Nhiệt độ ≥ 60°C HOẶC", "Khói ≥ 380 ppm?"]},
            {"kind": "act", "x": 290, "y": 376, "w": 390, "h": 54, "lines": ["KÍCH HOẠT EDGE FAIL-SAFE ĐỘC LẬP (cả khi mất WiFi):", "Ngắt 6 relay sạc, bật Quạt + Dập cháy + Còi, khóa QUARANTINE"], "fill": "#FEE2E2", "stroke": "#DC2626", "text_color": "#7F1D1D"},
            {"kind": "decision", "x": 290, "y": 480, "w": 240, "h": 56, "lines": ["Kết nối WiFi ổn định?"]},
            {"kind": "act", "x": 290, "y": 580, "w": 340, "h": 48, "lines": ["Lưu Serial Log tại chỗ, đợi khôi phục mạng"]},
            {"kind": "act", "x": 850, "y": 235, "w": 390, "h": 50, "lines": ["Nhận POST /api/iot/telemetry (X-Station-Key)", "Kiểm tra stale-telemetry guards & lưu bms_telemetry"]},
            {"kind": "decision", "x": 850, "y": 335, "w": 290, "h": 62, "lines": ["Vượt ngưỡng CRITICAL /", "WARNING / Lệch cell / SoH?"]},
            {"kind": "act", "x": 850, "y": 445, "w": 390, "h": 56, "lines": ["Chuyển trạm EMERGENCY/FAULT, chống trùng lặp Alert", "Sinh lệnh PENDING trả ngay trong HTTP response"], "fill": "#FEF3C7", "stroke": "#D97706"},
            {"kind": "act", "x": 850, "y": 548, "w": 390, "h": 48, "lines": ["Phát SSE telemetry + alert tức thì tới App Tầng 3"]},
            {"kind": "end", "x": 850, "y": 645},
        ],
        edges=[
            {"pts": [(290, 127), (290, 152)]},
            {"pts": [(290, 198), (290, 233)]},
            {"pts": [(290, 297), (290, 349)], "label": "Nguy hiểm", "label_pos": (335, 322), "color": "#DC2626"},
            {"pts": [(290, 403), (290, 452)]},
            {"pts": [(435, 265), (500, 265), (500, 480), (410, 480)], "label": "An toàn", "label_pos": (468, 254), "color": "#1E40AF"},
            {"pts": [(290, 508), (290, 556)], "label": "Mất mạng", "label_pos": (330, 532), "color": "#B91C1C"},
            {"pts": [(170, 480), (70, 480), (70, 680), (540, 680), (540, 235), (655, 235)], "label": "Có WiFi", "label_pos": (118, 469), "color": "#1E40AF"},
            {"pts": [(290, 604), (290, 645), (837, 645)], "dashed": True},
            {"pts": [(850, 260), (850, 304)]},
            {"pts": [(850, 366), (850, 417)], "label": "Có vi phạm", "label_pos": (892, 392), "color": "#D97706"},
            {"pts": [(995, 335), (1075, 335), (1075, 548), (1045, 548)], "label": "Bình thường", "label_pos": (1045, 323), "color": "#1E40AF"},
            {"pts": [(850, 473), (850, 524)]},
            {"pts": [(850, 572), (850, 632)]},
        ],
    )
    p = OUT_DIR / "fig09_act_safety_2layer.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)"))

    # ---- HÌNH 10: ACTIVITY INCIDENT ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Xử lý Cảnh báo và Bảo trì Trạm",
        1080, 740,
        nodes=[
            {"kind": "start", "x": 540, "y": 74},
            {"kind": "act", "x": 540, "y": 130, "w": 360, "h": 48, "lines": ["Hệ thống phát hiện cảnh báo vượt ngưỡng hoặc", "Quản trị viên mở phiên bảo trì / xử lý sự cố"]},
            {"kind": "act", "x": 540, "y": 208, "w": 360, "h": 48, "lines": ["Thực hiện lệnh bảo vệ ngăn / trạm tương ứng", "và gửi thông báo tới khách hàng (nếu cần)"]},
            {"kind": "decision", "x": 540, "y": 294, "w": 240, "h": 58, "lines": ["Chọn chế độ xử lý nào?"]},
            {"kind": "act", "x": 230, "y": 388, "w": 260, "h": 54, "lines": ["Kỹ thuật viên xử lý từng bước", "và nhấn xác nhận hoàn thành"]},
            {"kind": "act", "x": 850, "y": 388, "w": 260, "h": 54, "lines": ["Tiến trình nền Auto-Resolver (3s)", "tự động kiểm tra và chạy bước kế"]},
            {"kind": "decision", "x": 540, "y": 486, "w": 270, "h": 62, "lines": ["Điều kiện an toàn đạt chưa?", "(nhiệt < 45°C / khói / online)"]},
            {"kind": "act", "x": 190, "y": 486, "w": 230, "h": 50, "lines": ["Trả 409 CONDITION_NOT_MET hoặc", "tiếp tục chờ ở chu kỳ sau"]},
            {"kind": "act", "x": 540, "y": 584, "w": 350, "h": 48, "lines": ["Khôi phục trạng thái trạm & ngăn tủ,", "đánh dấu sự cố và cảnh báo đã xử lý"]},
            {"kind": "act", "x": 540, "y": 656, "w": 350, "h": 44, "lines": ["Kết thúc thông báo bảo trì & đồng bộ SSE"]},
            {"kind": "end", "x": 540, "y": 712},
        ],
        edges=[
            {"pts": [(540, 86), (540, 106)]},
            {"pts": [(540, 154), (540, 184)]},
            {"pts": [(540, 232), (540, 265)]},
            {"pts": [(420, 294), (230, 294), (230, 361)], "label": "Thủ công", "label_pos": (320, 282)},
            {"pts": [(660, 294), (850, 294), (850, 361)], "label": "Tự động", "label_pos": (760, 282)},
            {"pts": [(230, 415), (230, 444), (540, 444), (540, 455)]},
            {"pts": [(850, 415), (850, 444), (540, 444)]},
            {"pts": [(405, 486), (305, 486)], "label": "Chưa đạt", "label_pos": (356, 474)},
            {"pts": [(75, 486), (55, 486), (55, 294), (420, 294)], "dashed": True},
            {"pts": [(540, 517), (540, 560)], "label": "Đạt", "label_pos": (564, 538)},
            {"pts": [(540, 608), (540, 634)]},
            {"pts": [(540, 678), (540, 699)]},
        ],
    )
    p = OUT_DIR / "fig10_act_incident.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Xử lý Cảnh báo và Bảo trì Trạm"))

    # ---- HÌNH 11: ACTIVITY REMOTE CONTROL & RESET ----
    svg, w, h = build_activity_svg(
        "Biểu đồ Activity: Quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động",
        1120, 730,
        nodes=[
            {"kind": "start", "x": 560, "y": 74},
            {"kind": "act", "x": 560, "y": 130, "w": 360, "h": 46, "lines": ["Admin gửi lệnh điều khiển từ NOC", "(POST /api/stations/{code}/control)"]},
            {"kind": "decision", "x": 560, "y": 216, "w": 270, "h": 64, "lines": ["Loại lệnh thuộc nhóm nào?"]},
            {"kind": "act", "x": 205, "y": 324, "w": 260, "h": 56, "lines": ["SET_CHARGER (Bật sạc):", "Kiểm tra khóa liên động an toàn"]},
            {"kind": "act", "x": 560, "y": 324, "w": 270, "h": 56, "lines": ["SET_CHARGE_CURRENT / FAN /", "BUZZER / UNLOCK / REPAIR_SLOT"]},
            {"kind": "act", "x": 915, "y": 324, "w": 260, "h": 56, "lines": ["RESET_ALARM:", "Đưa nhiệt 29°C, khói 16ppm, tắt còi/quạt"]},
            {"kind": "decision", "x": 205, "y": 442, "w": 330, "h": 74, "lines": ["Trạm EMERGENCY hoặc", "ngăn EMPTY / FAULT / QUARANTINE?"]},
            {"kind": "act", "x": 205, "y": 564, "w": 270, "h": 48, "lines": ["Chặn 409 SAFETY_INTERLOCK", "Không cho phép đóng relay sạc"], "fill": "#FEE2E2", "stroke": "#DC2626", "text_color": "#7F1D1D"},
            {"kind": "act", "x": 700, "y": 484, "w": 390, "h": 54, "lines": ["Ghi hàng đợi commands (PENDING), cập nhật DB,", "đóng Alert liên quan & phát SSE command/telemetry"]},
            {"kind": "act", "x": 700, "y": 578, "w": 390, "h": 46, "lines": ["Tầng 1 thực thi phần cứng & gửi ACK (ACKED)"]},
            {"kind": "end", "x": 560, "y": 672},
        ],
        edges=[
            {"pts": [(560, 86), (560, 107)]},
            {"pts": [(560, 153), (560, 184)]},
            {"pts": [(425, 216), (205, 216), (205, 296)], "label": "Bật sạc", "label_pos": (305, 205)},
            {"pts": [(560, 248), (560, 296)], "label": "Điều chỉnh / Sửa", "label_pos": (615, 272)},
            {"pts": [(695, 216), (915, 216), (915, 296)], "label": "Đặt lại", "label_pos": (810, 205)},
            {"pts": [(205, 352), (205, 405)]},
            {"pts": [(205, 479), (205, 540)], "label": "Có (Vi phạm)", "label_pos": (254, 509), "color": "#DC2626"},
            {"pts": [(370, 442), (505, 442), (505, 484)], "label": "An toàn", "label_pos": (435, 430), "color": "#1E40AF"},
            {"pts": [(560, 352), (560, 457)]},
            {"pts": [(915, 352), (915, 484), (895, 484)]},
            {"pts": [(700, 511), (700, 555)]},
            {"pts": [(205, 588), (205, 672), (547, 672)], "dashed": True},
            {"pts": [(700, 601), (700, 672), (573, 672)]},
        ],
    )
    p = OUT_DIR / "fig11_act_control_reset.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Activity quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động"))

    # ---- HÌNH 12: SEQ AUTH ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học",
        [
            ("UI", "Client SPA\n(app.js)"),
            ("EP", "AuthEndpoints\n(Minimal API)"),
            ("SVC", "AuthService"),
            ("SEC", "CryptoHelper"),
            ("REPO", "UserRepository\n(SQLite)"),
        ],
        [
            {"from": "UI", "to": "EP", "text": "POST /api/auth/login (identifier, password)"},
            {"from": "EP", "to": "SVC", "text": "Login(identifier, password)"},
            {"from": "SVC", "to": "REPO", "text": "GetByIdentifier(username / email / NormalizePhone)"},
            {"from": "REPO", "to": "SVC", "text": "UserRow (password_hash, role, rfid_uid)", "dashed": True},
            {"from": "SVC", "to": "SEC", "text": "VerifyPassword(password, password_hash) [PBKDF2 120k]"},
            {"from": "SEC", "to": "SVC", "text": "SignPayload({sub, role, amr, exp}) → HMAC Token", "dashed": True},
            {"from": "SVC", "to": "EP", "text": "401 INVALID_CREDENTIALS", "dashed": True, "color": "#B91C1C"},
            {"from": "EP", "to": "UI", "text": "200 OK {token, user}", "dashed": True, "color": "#1E40AF"},
            {"from": "UI", "to": "EP", "text": "POST /api/auth/otp/request {phone}"},
            {"from": "EP", "to": "SVC", "text": "RequestOtp(phone) → 6-digit OTP (TTL 300s)"},
            {"from": "UI", "to": "EP", "text": "POST /api/auth/otp/verify {phone, otp}"},
            {"from": "SVC", "to": "UI", "text": "200 OK {token (amr=SMS_OTP), user}", "dashed": True, "color": "#1E40AF"},
            {"from": "UI", "to": "EP", "text": "POST /api/auth/biometric/login {credential_id, device_secret}"},
            {"from": "SVC", "to": "REPO", "text": "GetBiometric(credential_id) & Verify Sha256Hex"},
            {"from": "EP", "to": "UI", "text": "200 OK {token (amr=BIOMETRIC)} / 401 BIOMETRIC_REVOKED", "dashed": True, "color": "#1E40AF"},
        ],
        blocks=[
            {"kind": "alt", "cond": "[Sai mật khẩu / Không tìm thấy]", "else_cond": "[Hợp lệ]", "left": "UI", "right": "SEC", "start_row": 6, "end_row": 7, "else_row": 7, "fill": "#FEF2F2", "stroke": "#DC2626"},
        ],
    )
    p = OUT_DIR / "fig12_seq_auth.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học"))

    # ---- HÌNH 13: SEQ SWAP ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Chức năng Đổi pin tự động QR / RFID và Thanh toán theo kWh",
        [
            ("UI", "Client / Tủ ESP32"),
            ("EP", "SwapEndpoints"),
            ("SVC", "SwapPaymentService"),
            ("SREPO", "StationSlotRepo"),
            ("TREPO", "SwapPaymentRepo"),
            ("SSE", "SseBroker"),
        ],
        [
            {"from": "UI", "to": "EP", "text": "POST /api/swaps/initiate (QR hoặc RFID)"},
            {"from": "EP", "to": "SVC", "text": "InitiateSwap(userId, stationCode, method)"},
            {"from": "SVC", "to": "SREPO", "text": "FindEmptySlot() & FindBestReadySlot(SoC≥80%, SoH≥75%)"},
            {"from": "SVC", "to": "TREPO", "text": "CreateSwapSession(SWP-...) + Reserve 2 slots + UNLOCK_SLOT"},
            {"from": "SVC", "to": "SSE", "text": "Publish('swap_update' & 'command')"},
            {"from": "EP", "to": "UI", "text": "201 Created {session, return_slot}", "dashed": True, "color": "#1E40AF"},
            {"from": "UI", "to": "EP", "text": "POST /api/swaps/{id}/return (BMS telemetry pin cũ)"},
            {"from": "SVC", "to": "SVC", "text": "Kiểm định T<60°C, ΔV≤120mV, SoH≥75% → LOCK return & UNLOCK dispense"},
            {"from": "SVC", "to": "SSE", "text": "Publish('swap_update', state='DISPENSING')"},
            {"from": "UI", "to": "EP", "text": "POST /api/swaps/{id}/dispense (discount_vnd)"},
            {"from": "SVC", "to": "SVC", "text": "Tính ΔWh, phí = 10.000đ + kWh×5.000đ - discount"},
            {"from": "SVC", "to": "TREPO", "text": "RunInTransaction: trừ ví, tạo SWAP_PAYMENT, chuyển chủ pin"},
            {"from": "SVC", "to": "SSE", "text": "Publish('payment' & 'swap_update', COMPLETED)"},
            {"from": "EP", "to": "UI", "text": "200 OK {swap, fee_vnd, wallet_balance_vnd}", "dashed": True, "color": "#1E40AF"},
        ],
        width=1220,
    )
    p = OUT_DIR / "fig13_seq_swap.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Đổi pin tự động QR/RFID và Thanh toán theo kWh"))

    # ---- HÌNH 14: SEQ TELEMETRY FIRE ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp",
        [
            ("HW", "VirtualStation\n(Tầng 1)"),
            ("GW", "DirectStationGateway\n/ IoTEndpoints"),
            ("IOT", "IoTService"),
            ("BMS", "BmsSafetyEngine"),
            ("AREPO", "AlertCommandRepo\n(SQLite)"),
            ("SSE", "SseBroker"),
        ],
        [
            {"from": "HW", "to": "HW", "text": "StepPhysics(): Kiểm tra T≥60°C hoặc Khói≥380ppm → Edge Fail-Safe"},
            {"from": "HW", "to": "GW", "text": "SyncWithBackend(stationCode, apiKey, telemetry)"},
            {"from": "GW", "to": "IOT", "text": "IngestTelemetry(stationCode, apiKey, payload)"},
            {"from": "IOT", "to": "AREPO", "text": "Kiểm tra pending RESET_ALARM / REPAIR_SLOT"},
            {"from": "IOT", "to": "BMS", "text": "EvaluateStationTelemetry(station, rule, temp, smoke, slots)"},
            {"from": "BMS", "to": "AREPO", "text": "RaiseDedupAlert(CRITICAL) + Chuyển EMERGENCY + Cách ly ngăn"},
            {"from": "BMS", "to": "AREPO", "text": "CreateCommand(SET_CHARGER=false, SET_FAN=true, TRIGGER_FIRE=true)"},
            {"from": "IOT", "to": "SSE", "text": "Publish('telemetry') & Publish('alert')"},
            {"from": "IOT", "to": "GW", "text": "{commands: [PENDING...]}", "dashed": True, "color": "#1E40AF"},
            {"from": "GW", "to": "HW", "text": "ApplyCommands() → POST /api/iot/commands/{id}/ack", "dashed": True},
        ],
        blocks=[
            {"kind": "alt", "cond": "[Ngưỡng CRITICAL: T≥60°C hoặc Khói≥380ppm]", "left": "BMS", "right": "AREPO", "start_row": 5, "end_row": 6, "fill": "#FEF2F2", "stroke": "#DC2626"},
        ],
        width=1220,
    )
    p = OUT_DIR / "fig14_seq_telemetry_fire.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp"))

    # ---- HÌNH 15: SEQ REMOTE CONTROL ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Điều khiển phần cứng từ xa và Khóa liên động an toàn",
        [
            ("ADM", "Admin NOC\n(Client UI)"),
            ("EP", "StationSafety\nEndpoints"),
            ("IOT", "IoTService"),
            ("SREPO", "StationSlotRepo"),
            ("AREPO", "AlertCommandRepo"),
            ("SIM", "HardwareSimCluster"),
        ],
        [
            {"from": "ADM", "to": "EP", "text": "POST /api/stations/{code}/control {action, slot_number, value}"},
            {"from": "EP", "to": "IOT", "text": "AdminControlStation(code, payload, adminUsername)"},
            {"from": "IOT", "to": "SREPO", "text": "Đọc trạng thái Station & Slot hiện tại"},
            {"from": "IOT", "to": "EP", "text": "409 SAFETY_INTERLOCK (nếu bật sạc lúc EMERGENCY/FAULT)", "dashed": True, "color": "#B91C1C"},
            {"from": "IOT", "to": "SREPO", "text": "Cập nhật DB (Dòng sạc 2–25A / Quạt / Còi / Sửa ngăn / Reset)"},
            {"from": "IOT", "to": "AREPO", "text": "CreateCommand(PENDING) + AddAuditLog('ADMIN_CONTROL_...')"},
            {"from": "IOT", "to": "SIM", "text": "Đồng bộ tức thời trên chu kỳ SyncWithBackend kế tiếp"},
            {"from": "EP", "to": "ADM", "text": "200 OK {station, command} + SSE 'command' & 'telemetry'", "dashed": True, "color": "#1E40AF"},
        ],
        blocks=[
            {"kind": "alt", "cond": "[Vi phạm Safety Interlock]", "else_cond": "[Hợp lệ]", "left": "EP", "right": "SREPO", "start_row": 3, "end_row": 5, "else_row": 4, "fill": "#FEF2F2", "stroke": "#DC2626"},
        ],
        width=1220,
    )
    p = OUT_DIR / "fig15_seq_remote_control.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Điều khiển phần cứng từ xa và Khóa liên động an toàn"))

    # ---- HÌNH 16: SEQ INCIDENT ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục",
        [
            ("ADM", "Quản trị viên"),
            ("EP", "StationSafety\nEndpoints"),
            ("INC", "IncidentService"),
            ("IOT", "IoTService"),
            ("IREPO", "IncidentRepo"),
            ("BG", "AutoResolver\n(3s Hosted)"),
        ],
        [
            {"from": "ADM", "to": "EP", "text": "POST /api/alerts/{id}/ack hoặc tạo hồ sơ xử lý"},
            {"from": "EP", "to": "INC", "text": "Ghi nhận xử lý và bật chế độ theo dõi khôi phục"},
            {"from": "INC", "to": "IOT", "text": "Thực thi lệnh bảo vệ ngăn / chuyển bảo trì nếu cần"},
            {"from": "INC", "to": "IREPO", "text": "Lưu hồ sơ xử lý OPEN + phát Notice tới khách"},
            {"from": "EP", "to": "ADM", "text": "200 OK {incident, notice} + SSE 'incident' & 'notices'", "dashed": True},
            {"from": "BG", "to": "INC", "text": "Tick() mỗi 3 giây → ListOpenAuto()"},
            {"from": "INC", "to": "INC", "text": "CheckCondition(cool45 / smoke_ok / online)"},
            {"from": "INC", "to": "IOT", "text": "Khi điều kiện đạt → chạy lệnh khôi phục ngăn/trạm"},
            {"from": "INC", "to": "IREPO", "text": "Đánh dấu RESOLVED + EndNoticesForIncident()"},
            {"from": "INC", "to": "ADM", "text": "SSE 'incident' & 'notices' (Đã hoàn tất)", "dashed": True},
        ],
        blocks=[
            {"kind": "loop", "cond": "[Mỗi 3 giây khi bật theo dõi tự động]", "left": "INC", "right": "BG", "start_row": 5, "end_row": 8},
        ],
        width=1220,
    )
    p = OUT_DIR / "fig16_seq_incident.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục"))

    # ---- HÌNH 17: SEQ WALLET & NOC ----
    svg, w, h = build_sequence_svg(
        "Biểu đồ Sequence: Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC",
        [
            ("USR", "Khách / Admin"),
            ("EP", "SwapWallet &\nEngagementEP"),
            ("PSVC", "SwapPaymentSvc"),
            ("PREPO", "SwapPaymentRepo"),
            ("IREPO", "IncidentRepo\n/ UserRepo"),
            ("DB", "SqliteDatabase\n(WAL)"),
        ],
        [
            {"from": "USR", "to": "EP", "text": "POST /api/wallet/topup {amount_vnd, method: 'MOMO_QR'}"},
            {"from": "EP", "to": "PSVC", "text": "TopupWallet(userId, amount, method)"},
            {"from": "PSVC", "to": "DB", "text": "RunInTransaction: +balance, Insert TOPUP tx, WALLET_TOPUP audit"},
            {"from": "EP", "to": "USR", "text": "200 OK {wallet_balance_vnd, transaction}", "dashed": True, "color": "#1E40AF"},
            {"from": "USR", "to": "EP", "text": "POST /api/promos (Admin tạo mã giảm giá mới)"},
            {"from": "EP", "to": "IREPO", "text": "UpsertPromo(promo) → SSE Publish('promos')"},
            {"from": "USR", "to": "EP", "text": "GET /api/stats/me (Khách xem tác động xanh & 7 ngày)"},
            {"from": "EP", "to": "PREPO", "text": "GetUserStats(userId) → kWh, green_km (×35), co2 (×0.8)"},
            {"from": "USR", "to": "EP", "text": "GET /api/admin/overview (Admin NOC)"},
            {"from": "EP", "to": "PREPO", "text": "Tổng doanh thu, tổng lượt đổi, kWh + ListRidersWithStats"},
            {"from": "EP", "to": "USR", "text": "200 OK {total_revenue_vnd, completed_swaps, riders, recent_swaps}", "dashed": True, "color": "#1E40AF"},
        ],
        width=1200,
    )
    p = OUT_DIR / "fig17_seq_wallet_noc.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ Sequence chức năng Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC"))

    # ---- HÌNH 18: CLASS ENTITIES ----
    svg, w, h = build_class_svg(
        "Biểu đồ lớp: Các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV",
        1220, 740,
        classes=[
            {"x": 40, "y": 75, "w": 240, "name": "User", "attrs": ["+long Id", "+string Username", "+string FullName", "+string Role (ADMIN/RIDER)", "+string RfidUid", "+long WalletBalanceVnd"], "methods": ["+HasSufficientBalance()"]},
            {"x": 360, "y": 75, "w": 250, "name": "SwapSession", "attrs": ["+long Id", "+string SessionCode", "+string AuthMethod (QR/RFID)", "+string State", "+double EnergyDeltaWh", "+long FeeVnd"], "methods": ["+CalculateEnergyDelta()"]},
            {"x": 690, "y": 75, "w": 235, "name": "Transaction", "attrs": ["+long Id", "+string TxCode", "+string TxType", "+long AmountVnd", "+long BalanceAfterVnd", "+string PaymentMethod"], "methods": ["+IsDebit()"]},
            {"x": 965, "y": 75, "w": 215, "name": "BiometricCredential", "attrs": ["+long Id", "+string CredentialId", "+string DeviceName", "+string Method", "+string SecretHash"], "methods": ["+VerifySecret()"]},

            {"x": 40, "y": 325, "w": 240, "name": "Station", "attrs": ["+long Id", "+string StationCode", "+string Status", "+double CabinetTempC", "+double SmokePpm", "+bool FanOn / FireOn / BuzzerOn", "+double MaxChargeCurrentA"], "methods": ["+IsEmergency()"]},
            {"x": 360, "y": 325, "w": 250, "name": "Slot", "attrs": ["+long Id", "+int SlotNumber (1..6)", "+string Status", "+bool LockEngaged", "+bool DoorClosed", "+bool ChargerOn", "+double SlotTempC"], "methods": ["+IsAvailableForDispense()"]},
            {"x": 690, "y": 325, "w": 235, "name": "Battery", "attrs": ["+long Id", "+string BatteryUid", "+double CapacityWh (1800)", "+double Soc / Soh", "+double VoltageV / CurrentA", "+double CellDeltaMv", "+string BmsStatus"], "methods": ["+IsHealthyBms()"]},
            {"x": 965, "y": 325, "w": 215, "name": "SafetyRule", "attrs": ["+long StationId", "+double MaxTempWarn/Crit", "+double MaxSmokeWarn/Crit", "+double MinSohHealthy", "+double MaxCellDeltaMv", "+long SwapBaseFeeVnd"], "methods": ["+ComputeFee()"]},

            {"x": 40, "y": 545, "w": 240, "name": "Alert", "attrs": ["+long Id", "+string AlertType", "+string Severity (WARN/CRIT)", "+string Status (OPEN/ACK/RES)", "+double MetricValue"], "methods": ["+Acknowledge()", "+Resolve()"]},
            {"x": 360, "y": 545, "w": 250, "name": "DeviceCommand", "attrs": ["+long Id", "+int SlotNumber", "+string CommandType", "+string PayloadJson", "+string Status (PENDING/ACKED)"], "methods": ["+MarkAcked()"]},
            {"x": 690, "y": 545, "w": 240, "name": "Incident", "attrs": ["+long Id", "+string PlaybookId", "+string Status", "+bool AutoMode", "+string StepsJson"], "methods": ["+NextPendingStep()"]},
            {"x": 965, "y": 545, "w": 215, "name": "Promo & Feedback", "attrs": ["+string Code / Type", "+int Value / MaxDiscount", "+int Rating (1..5)", "+string Comment"], "methods": ["+ApplyDiscount()"]},
        ],
        relations=[
            {"pts": [(280, 145), (360, 145)], "kind": "plain", "m1": "1", "m1_pos": (288, 138), "m2": "*", "m2_pos": (346, 138)},
            {"pts": [(610, 145), (690, 145)], "kind": "plain", "m1": "1", "m1_pos": (618, 138), "m2": "0..1", "m2_pos": (662, 138)},
            {"pts": [(160, 75), (160, 56), (1072, 56), (1072, 75)], "kind": "plain", "m1": "1", "m1_pos": (168, 68), "m2": "*", "m2_pos": (1055, 68)},
            {"pts": [(280, 400), (360, 400)], "kind": "comp", "m1": "1", "m1_pos": (288, 392), "m2": "6", "m2_pos": (345, 392)},
            {"pts": [(610, 400), (690, 400)], "kind": "plain", "m1": "0..1", "m1_pos": (615, 392), "m2": "0..1", "m2_pos": (660, 392)},
            {"pts": [(280, 465), (320, 465), (320, 498), (945, 498), (945, 400), (965, 400)], "kind": "plain", "m1": "1", "m1_pos": (286, 458), "m2": "1", "m2_pos": (952, 392)},
            {"pts": [(485, 222), (485, 325)], "kind": "uses", "label": "tham chiếu", "label_pos": (522, 275)},
            {"pts": [(160, 488), (160, 545)], "kind": "plain", "m1": "1", "m1_pos": (168, 505), "m2": "*", "m2_pos": (168, 538)},
            {"pts": [(240, 488), (240, 520), (485, 520), (485, 545)], "kind": "plain"},
            {"pts": [(240, 488), (240, 520), (810, 520), (810, 545)], "kind": "plain"},
        ],
    )
    p = OUT_DIR / "fig18_class_entities.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV"))

    # ---- HÌNH 19: CLASS LAYERED ----
    svg, w, h = build_class_svg(
        "Biểu đồ lớp: Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)",
        1060, 660,
        classes=[
            {"x": 90, "y": 75, "w": 360, "stereo": "<<Presentation / Web>>", "name": "Endpoints & Tier 3 Client App", "hdr_fill": "#DBEAFE", "stroke": "#1D4ED8", "attrs": ["-SmartSwapContainer _c", "-HardwareSimCluster _sim"], "methods": ["+Map(WebApplication app)", "+WriteJson / ReadBodyAsync()"]},
            {"x": 610, "y": 75, "w": 360, "stereo": "<<Hardware Tier 1>>", "name": "HardwareSimCluster & VirtualStation", "hdr_fill": "#CCFBF1", "stroke": "#0F766E", "attrs": ["-IStationGateway _gateway", "-List<VirtualStation> _stations"], "methods": ["+StepPhysics()", "+TriggerEdgeFailSafe()", "+SyncWithBackend()"]},
            {"x": 90, "y": 270, "w": 360, "stereo": "<<Business Logic>>", "name": "Core Services Layer", "hdr_fill": "#EDE9FE", "stroke": "#5B21B6", "attrs": ["-AuthService / SwapPaymentService", "-BmsSafetyEngine / IoTService / IncidentService"], "methods": ["+InitiateSwap / ConfirmReturn / Dispense()", "+EvaluateStationTelemetry()", "+AdminControlStation / Tick()"]},
            {"x": 610, "y": 270, "w": 360, "stereo": "<<Interface / Gateway>>", "name": "IStationGateway & DirectStationGateway", "hdr_fill": "#FEF3C7", "stroke": "#D97706", "attrs": ["-IoTService _iot"], "methods": ["+SendTelemetry(code, key, payload)", "+SendRfidTap(code, key, uid)", "+AckCommand(cmdId, detail)"]},
            {"x": 90, "y": 465, "w": 360, "stereo": "<<Data Access>>", "name": "Repositories Layer (6 Repositories)", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "attrs": ["-SqliteDatabase _db"], "methods": ["+UserRepository / StationSlotRepository", "+BatteryTelemetryRepository / SwapPaymentRepo", "+AlertCommandRepository / IncidentRepository"]},
            {"x": 610, "y": 465, "w": 360, "stereo": "<<Infrastructure>>", "name": "SqliteDatabase & SseBroker & CryptoHelper", "hdr_fill": "#F1F5F9", "stroke": "#334155", "attrs": ["-SqliteConnection _conn (WAL)", "-object SyncRoot"], "methods": ["+RunInTransaction(Action)", "+QueryList / ExecuteInsert()", "+HashPassword / SignPayload / Publish()"]},
        ],
        relations=[
            {"pts": [(270, 198), (270, 270)], "kind": "uses", "label": "gọi nghiệp vụ", "label_pos": (320, 234)},
            {"pts": [(790, 212), (790, 270)], "kind": "uses", "label": "gửi Telemetry", "label_pos": (844, 240)},
            {"pts": [(610, 345), (450, 345)], "kind": "uses", "label": "gọi IoTService", "label_pos": (530, 332)},
            {"pts": [(270, 405), (270, 465)], "kind": "uses", "label": "truy xuất DAO", "label_pos": (322, 435)},
            {"pts": [(450, 540), (610, 540)], "kind": "uses", "label": "SQLite WAL", "label_pos": (530, 526)},
        ],
    )
    p = OUT_DIR / "fig19_class_layered.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ lớp Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)"))

    # ---- HÌNH 20: CLASS MODULES ----
    svg, w, h = build_class_svg(
        "Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService",
        1220, 660,
        classes=[
            {"x": 40, "y": 75, "w": 210, "name": "Auth & EngagementEP", "hdr_fill": "#DBEAFE", "stroke": "#1D4ED8", "methods": ["+Login / Otp / Bio / QrToken", "+Notices / Promos / Feedback"]},
            {"x": 280, "y": 75, "w": 215, "name": "SwapWalletEndpoints", "hdr_fill": "#DBEAFE", "stroke": "#1D4ED8", "methods": ["+Initiate / Return / Dispense", "+Wallet / Topup / Overview"]},
            {"x": 525, "y": 75, "w": 225, "name": "StationSafetyEndpoints", "hdr_fill": "#DBEAFE", "stroke": "#1D4ED8", "methods": ["+Stations / Control / Rules", "+Incidents / Playbook / Alerts"]},
            {"x": 780, "y": 75, "w": 200, "name": "IoT & StreamEndpoints", "hdr_fill": "#DBEAFE", "stroke": "#1D4ED8", "methods": ["+Telemetry / Ack / RfidTap", "+Health / Stream SSE"]},
            {"x": 1005, "y": 75, "w": 175, "name": "HostedServices (×3)", "hdr_fill": "#CCFBF1", "stroke": "#0F766E", "methods": ["+Watchdog (4s)", "+AutoResolver (3s)", "+HardwareSim (1.5s)"]},

            {"x": 40, "y": 255, "w": 210, "name": "AuthService", "hdr_fill": "#EDE9FE", "stroke": "#5B21B6", "methods": ["+AuthenticateBearer()", "+VerifyQrToken()"]},
            {"x": 280, "y": 255, "w": 215, "name": "SwapPaymentService", "hdr_fill": "#EDE9FE", "stroke": "#5B21B6", "methods": ["+InitiateSwap / ExpireStale()", "+ConfirmReturn / Dispense()"]},
            {"x": 525, "y": 255, "w": 225, "name": "IncidentService", "hdr_fill": "#EDE9FE", "stroke": "#5B21B6", "methods": ["+Activate / Broadcast()", "+RunStep / Tick()"]},
            {"x": 780, "y": 255, "w": 200, "name": "IoTService", "hdr_fill": "#EDE9FE", "stroke": "#5B21B6", "methods": ["+IngestTelemetry()", "+AdminControlStation()"]},
            {"x": 1005, "y": 255, "w": 175, "name": "BmsSafetyEngine", "hdr_fill": "#FEF3C7", "stroke": "#D97706", "methods": ["+EvaluateStation()", "+RaiseDedupAlert()"]},

            {"x": 40, "y": 465, "w": 210, "name": "UserRepository", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "methods": ["+CreateRider()", "+ListRidersWithStats()"]},
            {"x": 280, "y": 465, "w": 215, "name": "SwapPaymentRepo", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "methods": ["+CreateSwap / Tx()", "+ListStalePendingSwaps()"]},
            {"x": 525, "y": 465, "w": 225, "name": "IncidentRepository", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "methods": ["+Incidents / Notices", "+Promos / Loyalty / Feedback"]},
            {"x": 780, "y": 465, "w": 200, "name": "StationSlotRepo", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "methods": ["+FindEmpty / BestReady()", "+UpdateStationState()"]},
            {"x": 1005, "y": 465, "w": 175, "name": "AlertCmd & BatteryRepo", "hdr_fill": "#E0E7FF", "stroke": "#3730A3", "methods": ["+CreateAlert / Cmd()", "+InsertTelemetry()"]},
        ],
        relations=[
            {"pts": [(145, 147), (145, 255)], "kind": "uses"},
            {"pts": [(387, 147), (387, 255)], "kind": "uses"},
            {"pts": [(637, 147), (637, 255)], "kind": "uses"},
            {"pts": [(880, 147), (880, 255)], "kind": "uses"},
            {"pts": [(1092, 163), (1092, 202), (880, 202), (880, 255)], "kind": "uses"},
            {"pts": [(1092, 163), (1092, 224), (637, 224), (637, 255)], "kind": "uses"},
            {"pts": [(1092, 163), (1092, 188), (387, 188), (387, 255)], "kind": "uses"},
            {"pts": [(980, 300), (1005, 300)], "kind": "uses"},
            {"pts": [(750, 300), (780, 300)], "kind": "uses"},
            {"pts": [(145, 327), (145, 465)], "kind": "uses"},
            {"pts": [(387, 327), (387, 465)], "kind": "uses"},
            {"pts": [(637, 327), (637, 465)], "kind": "uses"},
            {"pts": [(880, 327), (880, 465)], "kind": "uses"},
            {"pts": [(1092, 327), (1092, 465)], "kind": "uses"},
        ],
    )
    p = OUT_DIR / "fig20_class_modules.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService"))

    # ---- HÌNH 21: ERD 18 BẢNG ----
    svg, w, h = build_erd_svg()
    p = OUT_DIR / "fig21_erd_full.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV"))

    # ---- HÌNH 22: ARCHITECTURE 3 TIERS ----
    svg, w, h = build_arch_svg()
    p = OUT_DIR / "fig22_arch_3tier.png"
    _render_png(svg, p, w, h)
    generated.append((p.name, "Kiến trúc tổng thể hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)"))

    return generated


def build_erd_svg() -> tuple[str, int, int]:
    w, h = 1520, 1080
    # 18 tables arranged cleanly in 4 rows × 5 cols (well spaced gaps for lines)
    tables = [
        # Row 1: Users & Auth & Engagement
        {"id": "users", "x": 40, "y": 72, "w": 250, "rows": [
            ("PK", "id", "INTEGER"), ("UK", "username / rfid_uid", "TEXT"), ("", "password_hash", "TEXT"), ("", "role (ADMIN/RIDER)", "TEXT"), ("", "email / phone", "TEXT"), ("", "wallet_balance_vnd", "INTEGER")
        ]},
        {"id": "biometric_credentials", "x": 340, "y": 72, "w": 260, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "user_id → users", "INTEGER"), ("UK", "credential_id", "TEXT"), ("", "method / device_name", "TEXT"), ("", "secret_hash", "TEXT")
        ]},
        {"id": "user_loyalty", "x": 650, "y": 72, "w": 240, "rows": [
            ("PK,FK", "user_id → users", "INTEGER"), ("", "state_json", "TEXT"), ("", "updated_at", "TEXT")
        ]},
        {"id": "feedback", "x": 940, "y": 72, "w": 240, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "user_id → users", "INTEGER"), ("", "rating (1..5)", "INTEGER"), ("", "category / comment", "TEXT")
        ]},
        {"id": "promos", "x": 1230, "y": 72, "w": 245, "rows": [
            ("PK", "code", "TEXT"), ("", "title / promo_type", "TEXT"), ("", "value / max_discount", "INTEGER"), ("", "builtin", "INTEGER")
        ]},

        # Row 2: Swap & Transactions & Audit & Settings
        {"id": "swap_sessions", "x": 40, "y": 318, "w": 280, "rows": [
            ("PK", "id", "INTEGER"), ("UK", "session_code", "TEXT"), ("FK", "user_id → users", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("FK", "return/dispense_slot_id", "INTEGER"), ("FK", "returned/dispensed_bat_id", "INTEGER"), ("", "energy_delta_wh / fee_vnd", "REAL/INT")
        ]},
        {"id": "transactions", "x": 370, "y": 318, "w": 270, "rows": [
            ("PK", "id", "INTEGER"), ("UK", "tx_code", "TEXT"), ("FK", "user_id → users", "INTEGER"), ("FK", "swap_session_id", "INTEGER"), ("", "tx_type / amount_vnd", "TEXT/INT"), ("", "balance_after_vnd", "INTEGER")
        ]},
        {"id": "audit_logs", "x": 690, "y": 318, "w": 260, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "actor_user_id → users", "INTEGER"), ("", "action / target_type", "TEXT"), ("", "target_id / detail_json", "TEXT"), ("", "created_at", "TEXT")
        ]},
        {"id": "notices", "x": 1000, "y": 318, "w": 245, "rows": [
            ("PK", "id", "INTEGER"), ("", "station_code / level", "TEXT"), ("", "title / message", "TEXT"), ("", "source / incident_id", "TEXT/INT"), ("", "active / ended_at", "INT/TEXT")
        ]},
        {"id": "app_settings", "x": 1295, "y": 318, "w": 180, "rows": [
            ("PK", "key", "TEXT"), ("", "value", "TEXT")
        ]},

        # Row 3: Stations, Slots, Batteries, SafetyRules
        {"id": "stations", "x": 40, "y": 590, "w": 275, "rows": [
            ("PK", "id", "INTEGER"), ("UK", "station_code", "TEXT"), ("", "name / address / lat / lng", "TEXT/REAL"), ("", "status / max_charge_current_a", "TEXT/REAL"), ("", "cabinet_temp_c / smoke_ppm", "REAL"), ("", "fan_on / fire_supp_on / buzzer", "INTEGER")
        ]},
        {"id": "slots", "x": 375, "y": 590, "w": 275, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("UK", "slot_number (1..6)", "INTEGER"), ("FK,UK", "battery_id → batteries", "INTEGER"), ("", "status / lock / door / charger", "TEXT/INT"), ("", "slot_temp_c", "REAL")
        ]},
        {"id": "batteries", "x": 710, "y": 590, "w": 285, "rows": [
            ("PK", "id", "INTEGER"), ("UK", "battery_uid", "TEXT"), ("", "capacity_wh (1800)", "REAL"), ("", "soc / soh / voltage / current", "REAL"), ("", "cell_delta_mv / bms_status", "REAL/TEXT"), ("FK", "holder_type / holder_user_id", "TEXT/INT")
        ]},
        {"id": "safety_rules", "x": 1055, "y": 590, "w": 285, "rows": [
            ("PK", "id", "INTEGER"), ("FK,UK", "station_id → stations", "INTEGER"), ("", "max_temp_warn / crit", "REAL"), ("", "max_smoke_warn / crit", "REAL"), ("", "min_soh / max_delta / min_soc", "REAL"), ("", "base_fee / price_per_kwh", "INTEGER")
        ]},

        # Row 4: Telemetry, Alerts, Commands, Incidents
        {"id": "bms_telemetry", "x": 40, "y": 848, "w": 290, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("FK", "slot_id / battery_id", "INTEGER"), ("", "cabinet_temp_c / smoke_ppm", "REAL"), ("", "soc / soh / voltage / current", "REAL"), ("", "recorded_at", "TEXT")
        ]},
        {"id": "alerts", "x": 385, "y": 848, "w": 295, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("FK", "slot_id / battery_id", "INTEGER"), ("", "alert_type / severity / status", "TEXT"), ("FK", "acknowledged_by / resolved_by", "INTEGER")
        ]},
        {"id": "commands", "x": 735, "y": 848, "w": 295, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("", "slot_number / command_type", "INT/TEXT"), ("", "payload_json / status", "TEXT"), ("", "issued_by / acked_at", "TEXT")
        ]},
        {"id": "incidents", "x": 1085, "y": 848, "w": 295, "rows": [
            ("PK", "id", "INTEGER"), ("FK", "station_id → stations", "INTEGER"), ("", "playbook_id / title / severity", "TEXT"), ("", "status / auto_mode", "TEXT/INT"), ("", "steps_json / log_json", "TEXT")
        ]},
    ]

    t_rect: dict[str, tuple[int, int, int, int]] = {}
    for t in tables:
        th = 28 + len(t["rows"]) * 20 + 8
        t["h"] = th
        t_rect[t["id"]] = (t["x"], t["y"], t["w"], th)

    parts = [
        f'<text x="{w//2}" y="40" text-anchor="middle" font-size="18" font-weight="700" fill="#000000">Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV</text>'
    ]

    # Clean orthogonal Crow's Foot relationships routed along inter-row corridors
    rels = [
        # users -> biometric_credentials, user_loyalty, feedback
        ([(290, 125), (340, 125)], "1", "0..*"),
        ([(165, 72), (165, 52), (770, 52), (770, 72)], "1", "0..1"),
        ([(165, 72), (165, 48), (1060, 48), (1060, 72)], "1", "0..1"),
        # users -> swap_sessions, transactions, audit_logs
        ([(100, 224), (100, 318)], "1", "*"),
        ([(220, 224), (220, 275), (505, 275), (505, 318)], "1", "*"),
        ([(260, 224), (260, 265), (820, 265), (820, 318)], "1", "*"),
        # swap_sessions -> transactions
        ([(320, 390), (370, 390)], "0..1", "*"),
        # stations -> swap_sessions (bottom-up along left margin)
        ([(40, 660), (22, 660), (22, 410), (40, 410)], "1", "*"),
        # stations -> slots, safety_rules
        ([(315, 665), (375, 665)], "1", "6"),
        ([(175, 590), (175, 558), (1195, 558), (1195, 590)], "1", "1"),
        # slots -> batteries
        ([(650, 665), (710, 665)], "0..1", "0..1"),
        # stations -> bms_telemetry, alerts, commands, incidents (routed cleanly at y=812)
        ([(110, 742), (110, 848)], "1", "*"),
        ([(145, 742), (145, 812), (532, 812), (532, 848)], "1", "*"),
        ([(145, 742), (145, 812), (882, 812), (882, 848)], "1", "*"),
        ([(145, 742), (145, 812), (1232, 812), (1232, 848)], "1", "*"),
        # slots & batteries -> bms_telemetry / alerts
        ([(460, 742), (460, 796), (250, 796), (250, 848)], "0..1", "*"),
        ([(550, 742), (550, 848)], "0..1", "*"),
        # users -> batteries (holder_user_id) via right corridor
        ([(275, 224), (275, 290), (988, 290), (988, 590)], "0..1", "*"),
        # notices -> incidents
        ([(1122, 450), (1122, 535), (1398, 535), (1398, 920), (1380, 920)], "0..1", "*"),
    ]

    for pts, m1, m2 in rels:
        d = "M " + " L ".join(f"{x},{y}" for x, y in pts)
        end_marker = "url(#crowOne)" if m2 in ("1", "0..1") else "url(#crowMany)"
        parts.append(f'<path d="{d}" fill="none" stroke="#111827" stroke-width="1.4" marker-start="url(#crowOne)" marker-end="{end_marker}"/>')

    # Draw entity boxes
    for t in tables:
        x, y, tw, th = t["x"], t["y"], t["w"], t["h"]
        parts.append(f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="5" fill="#FFFFFF" stroke="#111827" stroke-width="1.4"/>')
        parts.append(f'<rect x="{x}" y="{y}" width="{tw}" height="28" rx="5" fill="#E5E7EB" stroke="#111827" stroke-width="1.1"/>')
        parts.append(f'<rect x="{x}" y="{y+22}" width="{tw}" height="6" fill="#E5E7EB"/>')
        parts.append(f'<text x="{x+tw//2}" y="{y+19}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">{_esc(t["id"])}</text>')
        for i, (k, col, typ) in enumerate(t["rows"]):
            ry = y + 28 + i * 20
            if i % 2 == 1:
                parts.append(f'<rect x="{x+1}" y="{ry}" width="{tw-2}" height="20" fill="#F9FAFB"/>')
            if k:
                parts.append(f'<text x="{x+8}" y="{ry+14}" font-size="10" font-weight="700" fill="#000000">{_esc(k)}</text>')
            parts.append(f'<text x="{x+46}" y="{ry+14}" font-size="10.8" font-weight="600" fill="#000000">{_esc(col)}</text>')
            parts.append(f'<text x="{x+tw-8}" y="{ry+14}" text-anchor="end" font-size="10" fill="#374151">{_esc(typ)}</text>')

    # Legend at bottom
    parts.append('<rect x="40" y="1018" width="1440" height="36" rx="5" fill="#F3F4F6" stroke="#9CA3AF"/>')
    parts.append(
        '<text x="760" y="1040" text-anchor="middle" font-size="11.5" font-weight="600" fill="#000000">'
        'Chú giải:  PK = Khóa chính (Primary Key)  |  FK = Khóa ngoại (Foreign Key)  |  UK = Duy nhất (Unique)  |  '
        '||── = Một (One)  |  ──∈ = Nhiều (Many)  |  Tổng số: 18 bảng chuẩn 3NF trên SQLite WAL'
        '</text>'
    )
    return _wrap_svg(w, h, "\n".join(parts)), w, h


def build_arch_svg() -> tuple[str, int, int]:
    w, h = 1180, 740
    parts = [
        f'<text x="{w//2}" y="40" text-anchor="middle" font-size="17" font-weight="700" fill="#000000">Kiến trúc tổng thể Hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)</text>',

        # TIER 3
        '<rect x="55" y="68" width="1070" height="154" rx="8" fill="#F9FAFB" stroke="#111827" stroke-width="1.6"/>',
        '<text x="80" y="96" font-size="14" font-weight="700" fill="#000000">TẦNG 3 — ỨNG DỤNG NGƯỜI DÙNG &amp; QUẢN TRỊ (Port 3000 • wwwroot)</text>',
        '<rect x="85" y="114" width="470" height="88" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="320" y="140" text-anchor="middle" font-size="13" font-weight="700" fill="#000000">Ứng dụng Khách hàng (Rider Web/Mobile SPA)</text>',
        '<text x="320" y="160" text-anchor="middle" font-size="11.5" fill="#111827">Trang chủ, Bản đồ trạm &amp; 6 ngăn, Đổi pin QR/RFID, Ví &amp; Biểu đồ 7 ngày,</text>',
        '<text x="320" y="178" text-anchor="middle" font-size="11.5" fill="#111827">Theo dõi thông số pin BMS, Ưu đãi, Đánh giá dịch vụ, Giao diện Mobile</text>',

        '<rect x="585" y="114" width="510" height="88" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="840" y="140" text-anchor="middle" font-size="13" font-weight="700" fill="#000000">Cổng Quản trị Mạng lưới Trạm (Admin NOC)</text>',
        '<text x="840" y="160" text-anchor="middle" font-size="11.5" fill="#111827">Tổng quan doanh thu &amp; 12 ngăn pin, Giám sát chỉ số an toàn &amp; Telemetry,</text>',
        '<text x="840" y="178" text-anchor="middle" font-size="11.5" fill="#111827">Điều khiển ngăn/dòng sạc 2–25A, Cấu hình ngưỡng, Khách hàng &amp; Audit Log</text>',

        # Arrow T3 <-> T2
        '<line x1="590" y1="222" x2="590" y2="274" stroke="#111827" stroke-width="1.8" marker-start="url(#arrowSolid)" marker-end="url(#arrowSolid)"/>',
        '<rect x="440" y="236" width="300" height="22" rx="4" fill="#FFFFFF" stroke="#9CA3AF"/>',
        '<text x="590" y="251" text-anchor="middle" font-size="11.5" font-weight="700" fill="#000000">HTTP REST JSON + SSE (/api/stream)</text>',

        # TIER 2
        '<rect x="55" y="276" width="1070" height="232" rx="8" fill="#F9FAFB" stroke="#111827" stroke-width="1.6"/>',
        '<text x="80" y="304" font-size="14" font-weight="700" fill="#000000">TẦNG 2 — MÁY CHỦ NGHIỆP VỤ &amp; CSDL (ASP.NET Core .NET 10 + SmartSwapEV.Core)</text>',

        '<rect x="85" y="322" width="235" height="164" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="202" y="346" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">Presentation &amp; Auth</text>',
        '<text x="202" y="368" text-anchor="middle" font-size="11.2" fill="#111827">• 6 lớp Minimal API Endpoints</text>',
        '<text x="202" y="388" text-anchor="middle" font-size="11.2" fill="#111827">• CORS &amp; Xử lý ngoại lệ JSON</text>',
        '<text x="202" y="408" text-anchor="middle" font-size="11.2" fill="#111827">• PBKDF2-SHA256 (120k vòng)</text>',
        '<text x="202" y="428" text-anchor="middle" font-size="11.2" fill="#111827">• HMAC-SHA256 Token (RBAC)</text>',
        '<text x="202" y="448" text-anchor="middle" font-size="11.2" fill="#111827">• SSE Broker (hàng đợi 200)</text>',

        '<rect x="345" y="322" width="250" height="164" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="470" y="346" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">Business Services (×6)</text>',
        '<text x="470" y="368" text-anchor="middle" font-size="11.2" fill="#111827">• AuthService (QR, OTP, Bio)</text>',
        '<text x="470" y="388" text-anchor="middle" font-size="11.2" fill="#111827">• SwapPaymentService (ΔWh)</text>',
        '<text x="470" y="408" text-anchor="middle" font-size="11.2" fill="#111827">• BmsSafetyEngine (an toàn BMS)</text>',
        '<text x="470" y="428" text-anchor="middle" font-size="11.2" fill="#111827">• IoTService (Telemetry &amp; Lệnh)</text>',
        '<text x="470" y="448" text-anchor="middle" font-size="11.2" fill="#111827">• IncidentService (Theo dõi xử lý)</text>',

        '<rect x="620" y="322" width="225" height="164" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="732" y="346" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">HostedServices (×3)</text>',
        '<text x="732" y="372" text-anchor="middle" font-size="11.2" fill="#111827">• HeartbeatWatchdog (4s)</text>',
        '<text x="732" y="392" text-anchor="middle" font-size="11" fill="#374151">  OFFLINE &gt;18s &amp; Hủy phiên 10p</text>',
        '<text x="732" y="418" text-anchor="middle" font-size="11.2" fill="#111827">• IncidentAutoResolver (3s)</text>',
        '<text x="732" y="444" text-anchor="middle" font-size="11.2" fill="#111827">• HardwareSimHosted (1.5s)</text>',

        '<rect x="870" y="322" width="225" height="164" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="982" y="346" text-anchor="middle" font-size="12.5" font-weight="700" fill="#000000">Repositories &amp; Data</text>',
        '<text x="982" y="370" text-anchor="middle" font-size="11.2" fill="#111827">• 6 Repository chuyên biệt</text>',
        '<text x="982" y="392" text-anchor="middle" font-size="11.2" fill="#111827">• SqliteDatabase (Thread-safe)</text>',
        '<text x="982" y="414" text-anchor="middle" font-size="11.2" fill="#111827">• PRAGMA journal_mode=WAL</text>',
        '<text x="982" y="436" text-anchor="middle" font-size="11.2" fill="#111827">• 18 bảng chuẩn 3NF</text>',
        '<text x="982" y="458" text-anchor="middle" font-size="11.2" fill="#111827">• Tỉa telemetry ≤ 1.200 dòng/trạm</text>',

        # Arrow T2 <-> T1
        '<line x1="590" y1="508" x2="590" y2="558" stroke="#111827" stroke-width="1.8" marker-start="url(#arrowSolid)" marker-end="url(#arrowSolid)"/>',
        '<rect x="395" y="521" width="390" height="22" rx="4" fill="#FFFFFF" stroke="#9CA3AF"/>',
        '<text x="590" y="536" text-anchor="middle" font-size="11.5" font-weight="700" fill="#000000">IStationGateway (In-Process) / HTTP REST (X-Station-Key)</text>',

        # TIER 1
        '<rect x="55" y="560" width="1070" height="150" rx="8" fill="#F9FAFB" stroke="#111827" stroke-width="1.6"/>',
        '<text x="80" y="588" font-size="14" font-weight="700" fill="#000000">TẦNG 1 — PHẦN CỨNG TỦ ĐỔI PIN &amp; MÔ PHỎNG BIÊN (SmartSwapEV.HardwareSim + ESP32 Wokwi)</text>',

        '<rect x="85" y="604" width="490" height="88" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="330" y="628" text-anchor="middle" font-size="13" font-weight="700" fill="#000000">Quản lý tủ đổi pin ảo (HardwareSimCluster + VirtualStation)</text>',
        '<text x="330" y="648" text-anchor="middle" font-size="11.5" fill="#111827">• Tủ STN-HUST-01 &amp; STN-CG-02 (6 ngăn/tủ, đồng bộ 1.5s/nhịp)</text>',
        '<text x="330" y="668" text-anchor="middle" font-size="11.5" fill="#111827">• Bảo vệ biên Edge Fail-Safe độc lập khi vượt ngưỡng an toàn</text>',

        '<rect x="605" y="604" width="490" height="88" rx="6" fill="#FFFFFF" stroke="#374151" stroke-width="1.3"/>',
        '<text x="850" y="628" text-anchor="middle" font-size="13" font-weight="700" fill="#000000">Phần cứng ESP32 DevKitC V4 &amp; Wokwi (esp32-wokwi/sketch.ino)</text>',
        '<text x="850" y="648" text-anchor="middle" font-size="11.5" fill="#111827">• Cảm biến: DHT22 (GPIO 4), MQ-2 ADC (GPIO 34), RFID MFRC522 (GPIO 5/17)</text>',
        '<text x="850" y="668" text-anchor="middle" font-size="11.5" fill="#111827">• Chấp hành: 6 Solenoid, 6 Relay sạc, Quạt (25), Dập cháy (26), Còi (27)</text>',
    ]
    return _wrap_svg(w, h, "\n".join(parts)), w, h


if __name__ == "__main__":
    items = generate_all()
    print(f"Generated {len(items)} diagrams into {OUT_DIR}:")
    for fname, cap in items:
        sz = (OUT_DIR / fname).stat().st_size
        print(f"  - {fname} ({sz:,} bytes): {cap}")
