"""Renders post JSON into 1080x1350 carousel slides (PNG) using Pillow only."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
MARGIN = 80
THEME = {
    "bg": (13, 17, 23),
    "card": (24, 30, 40),
    "accent": (56, 189, 248),
    "accent2": (167, 139, 250),
    "text": (230, 237, 243),
    "muted": (139, 148, 158),
}
_REGULAR = ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "Arial.ttf", "arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]
_BOLD = ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "Arial Bold.ttf",
         "arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]


@lru_cache(maxsize=64)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for name in (_BOLD if bold else _REGULAR):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and draw.textlength(trial, font=fnt) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def fit_text(draw, text, max_w, max_h, start=72, minimum=24, bold=False):
    """Largest font size (down to `minimum`) where wrapped text fits the box."""
    size = start
    while True:
        fnt = font(size, bold)
        lines = wrap(draw, text, fnt, max_w)
        line_h = int(size * 1.25)
        if len(lines) * line_h <= max_h or size <= minimum:
            return fnt, lines, line_h
        size -= 2


def draw_block(draw, lines, fnt, line_h, x, y, fill, align="left", width=0):
    for i, line in enumerate(lines):
        if align == "center":
            draw.text((x + width / 2, y + i * line_h), line, font=fnt, fill=fill, anchor="ma")
        else:
            draw.text((x, y + i * line_h), line, font=fnt, fill=fill)
    return y + len(lines) * line_h


def _base(idx: int, total: int, brand_name: str, handle: str):
    img = Image.new("RGB", (W, H), THEME["bg"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=THEME["accent"])
    d.text((MARGIN, 60), brand_name, font=font(28, True), fill=THEME["muted"])
    d.text((MARGIN, H - 90), handle, font=font(30, True), fill=THEME["accent"])
    d.text((W - MARGIN, H - 90), f"{idx}/{total}", font=font(30), fill=THEME["muted"], anchor="ra")
    if idx < total:
        d.text((W - MARGIN, 60), "swipe  >", font=font(28, True), fill=THEME["accent2"], anchor="ra")
    return img, d


# ---------- diagram layout ----------

def compute_layers(node_ids: list[str], edges: list[dict]) -> list[list[str]]:
    """Group nodes into top-to-bottom layers; cycles are broken by ignoring back edges."""
    adj = {n: [] for n in node_ids}
    indeg = {n: 0 for n in node_ids}
    for e in edges:
        adj[e["from"]].append(e["to"])
        indeg[e["to"]] += 1
    state: dict[str, int] = {}
    back: set[tuple[str, str]] = set()

    def dfs(u):
        state[u] = 1
        for v in adj[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif v not in state:
                dfs(v)
        state[u] = 2

    roots = [n for n in node_ids if indeg[n] == 0] or [node_ids[0]]
    for r in roots + node_ids:
        if r not in state:
            dfs(r)
    layer = {n: 0 for n in node_ids}
    dag = [(e["from"], e["to"]) for e in edges
           if (e["from"], e["to"]) not in back and e["from"] != e["to"]]
    for _ in range(len(node_ids) + 1):
        changed = False
        for a, b in dag:
            if layer[b] < layer[a] + 1:
                layer[b] = layer[a] + 1
                changed = True
        if not changed:
            break
    out: dict[int, list[str]] = {}
    for n in node_ids:
        out.setdefault(layer[n], []).append(n)
    return [out[k] for k in sorted(out)]


def _arrow(d, p1, p2, color, width=5):
    d.line([p1, p2], fill=color, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    s = 24
    left = (p2[0] - s * math.cos(ang - 0.4), p2[1] - s * math.sin(ang - 0.4))
    right = (p2[0] - s * math.cos(ang + 0.4), p2[1] - s * math.sin(ang + 0.4))
    d.polygon([p2, left, right], fill=color)


def draw_diagram(d, nodes, edges, box):
    x0, y0, x1, y1 = box
    area_w, area_h = x1 - x0, y1 - y0
    ids = [n["id"] for n in nodes]
    labels = {n["id"]: n["label"] for n in nodes}
    layers = compute_layers(ids, edges)
    n_layers = len(layers)
    box_h = int(min(110, (area_h - (n_layers - 1) * 50) / n_layers))
    gap = min(130, (area_h - n_layers * box_h) / (n_layers - 1)) if n_layers > 1 else 0
    total_h = n_layers * box_h + (n_layers - 1) * gap
    top = y0 + (area_h - total_h) / 2

    pos, layer_of = {}, {}
    for li, layer in enumerate(layers):
        k = len(layer)
        bw = min(320, (area_w - (k - 1) * 40) / k)
        start_x = x0 + (area_w - (k * bw + (k - 1) * 40)) / 2
        for ni, nid in enumerate(layer):
            pos[nid] = (start_x + ni * (bw + 40), top + li * (box_h + gap), bw, box_h)
            layer_of[nid] = li

    # edges first so nodes sit on top of any line passing behind them
    label_jobs = []
    for e in edges:
        a, b = pos[e["from"]], pos[e["to"]]
        down = layer_of[e["to"]] > layer_of[e["from"]]
        dx = 0 if down else 30
        color = THEME["muted"] if down else THEME["accent2"]
        if down:
            p1, p2 = (a[0] + a[2] / 2 + dx, a[1] + a[3]), (b[0] + b[2] / 2 + dx, b[1])
        else:
            p1, p2 = (a[0] + a[2] / 2 + dx, a[1]), (b[0] + b[2] / 2 + dx, b[1] + b[3])
        _arrow(d, p1, p2, color)
        if e.get("label"):
            label_jobs.append(((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, e["label"]))

    for nid, (x, y, w, h) in pos.items():
        colour = THEME["accent"] if layer_of[nid] % 2 == 0 else THEME["accent2"]
        d.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=THEME["card"], outline=colour, width=4)
        fnt, lines, lh = fit_text(d, labels[nid], int(w - 30), int(h - 20), start=34, minimum=18, bold=True)
        ty = y + (h - len(lines) * lh) / 2
        for i, line in enumerate(lines):
            d.text((x + w / 2, ty + i * lh + lh / 2), line, font=fnt, fill=THEME["text"], anchor="mm")

    f = font(24)
    for cx, cy, text in label_jobs:
        tw = d.textlength(text, font=f)
        d.rounded_rectangle([cx - tw / 2 - 10, cy - 18, cx + tw / 2 + 10, cy + 18], radius=10, fill=THEME["bg"])
        d.text((cx, cy), text, font=f, fill=THEME["text"], anchor="mm")


# ---------- slides ----------

def _cover(s, idx, total, brand, handle):
    img, d = _base(idx, total, brand, handle)
    fnt, lines, lh = fit_text(d, s["heading"], W - 2 * MARGIN, 560, start=84, minimum=44, bold=True)
    y = draw_block(d, lines, fnt, lh, MARGIN, 330, THEME["text"])
    d.rectangle([MARGIN, y + 30, MARGIN + 140, y + 38], fill=THEME["accent"])
    if s.get("subtitle"):
        sf, sl, slh = fit_text(d, s["subtitle"], W - 2 * MARGIN, 200, start=42, minimum=26)
        draw_block(d, sl, sf, slh, MARGIN, y + 70, THEME["muted"])
    return img


def _content(s, idx, total, brand, handle):
    img, d = _base(idx, total, brand, handle)
    hf, hl, hlh = fit_text(d, s["heading"], W - 2 * MARGIN, 190, start=68, minimum=40, bold=True)
    draw_block(d, hl, hf, hlh, MARGIN, 160, THEME["accent"])
    bullets = s["bullets"]
    top, bottom, gap = 380, H - 160, 26
    card_h = int(min(230, (bottom - top - (len(bullets) - 1) * gap) / len(bullets)))
    for i, text in enumerate(bullets):
        y = top + i * (card_h + gap)
        d.rounded_rectangle([MARGIN, y, W - MARGIN, y + card_h], radius=26, fill=THEME["card"])
        cy = y + card_h / 2
        d.ellipse([MARGIN + 28, cy - 32, MARGIN + 92, cy + 32], fill=THEME["accent"])
        d.text((MARGIN + 60, cy), str(i + 1), font=font(34, True), fill=THEME["bg"], anchor="mm")
        tx = MARGIN + 130
        bf, bl, blh = fit_text(d, text, W - MARGIN - 30 - tx, card_h - 36, start=42, minimum=24)
        ty = y + (card_h - len(bl) * blh) / 2
        draw_block(d, bl, bf, blh, tx, ty, THEME["text"])
    return img


def _diagram(s, idx, total, brand, handle):
    img, d = _base(idx, total, brand, handle)
    hf, hl, hlh = fit_text(d, s["heading"], W - 2 * MARGIN, 150, start=60, minimum=38, bold=True)
    draw_block(d, hl, hf, hlh, MARGIN, 150, THEME["accent"])
    has_cap = bool(s.get("caption"))
    draw_diagram(d, s["nodes"], s.get("edges", []), (MARGIN, 300, W - MARGIN, 1090 if has_cap else 1200))
    if has_cap:
        cf, cl, clh = fit_text(d, s["caption"], W - 2 * MARGIN, 120, start=32, minimum=22)
        draw_block(d, cl, cf, clh, MARGIN, 1120, THEME["muted"])
    return img


def _cta(s, idx, total, brand, handle):
    img, d = _base(idx, total, brand, handle)
    hf, hl, hlh = fit_text(d, s["heading"], W - 2 * MARGIN, 420, start=76, minimum=44, bold=True)
    y = draw_block(d, hl, hf, hlh, MARGIN, 380, THEME["text"], align="center", width=W - 2 * MARGIN)
    if s.get("subtitle"):
        sf, sl, slh = fit_text(d, s["subtitle"], W - 2 * MARGIN, 160, start=40, minimum=26)
        y = draw_block(d, sl, sf, slh, MARGIN, y + 30, THEME["muted"], align="center", width=W - 2 * MARGIN)
    d.text((W / 2, y + 90), handle, font=font(54, True), fill=THEME["accent"], anchor="ma")
    return img


_RENDERERS = {"cover": _cover, "content": _content, "diagram": _diagram, "cta": _cta}


def render_post(post: dict, out_dir: str | Path, brand_name: str, handle: str) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    total = len(post["slides"])
    paths = []
    for i, s in enumerate(post["slides"], 1):
        img = _RENDERERS[s["type"]](s, i, total, brand_name, handle)
        p = out / f"slide_{i:02d}.png"
        img.save(p, "PNG")
        paths.append(p)
    return paths
