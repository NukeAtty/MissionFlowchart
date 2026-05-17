import os
import io
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageTk

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons', 'svg')
SVG_NS = 'http://www.w3.org/2000/svg'

_icon_cache: dict[str, ImageTk.PhotoImage] = {}

ICON_SIZE = 20
SCALE = ICON_SIZE / 24.0


def get_icon_image(filename: str, color: str = '#FFFFFF') -> ImageTk.PhotoImage:
    cache_key = f'{filename}:{color}'
    if cache_key in _icon_cache:
        return _icon_cache[cache_key]

    filepath = os.path.join(ICONS_DIR, filename)
    img = Image.new('RGBA', (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    tree = ET.parse(filepath)
    root = tree.getroot()

    def walk(elem):
        tag = elem.tag
        if '}' in tag:
            tag = tag.split('}', 1)[1]
        if tag == 'path':
            d = elem.get('d', '')
            fill_rule = elem.get('fill-rule', 'nonzero')
            path_fill = elem.get('fill', None)
            if path_fill is None or path_fill == 'none':
                return
            if path_fill in ('#000000', '#000'):
                use_color = color
            elif path_fill in ('white', '#FFFFFF', '#FFF'):
                use_color = '#FFFFFF'
            else:
                use_color = color

            subpaths = _flatten_path(d)
            if subpaths:
                if fill_rule == 'evenodd':
                    _draw_evenodd_polygon(draw, subpaths, use_color)
                else:
                    for sp in subpaths:
                        if len(sp) >= 3:
                            draw.polygon(sp, fill=use_color)
        elif tag == 'rect':
            x = float(elem.get('x', 0)) * SCALE
            y = float(elem.get('y', 0)) * SCALE
            w = float(elem.get('width', 0)) * SCALE
            h = float(elem.get('height', 0)) * SCALE
            rect_fill = elem.get('fill', None)
            if rect_fill and rect_fill != 'none':
                if rect_fill in ('#000000', '#000'):
                    use_color = color
                else:
                    use_color = rect_fill
                draw.rectangle([x, y, x + w, y + h], fill=use_color)

        for child in elem:
            walk(child)

    walk(root)

    try:
        photo = ImageTk.PhotoImage(img)
    except RuntimeError:
        photo = img
    _icon_cache[cache_key] = photo
    return photo


def _flatten_path(d: str) -> list[list[tuple[float, float]]]:
    """Parse SVG path d string, return list of sub-paths (each a list of points)"""
    tokens = re.findall(r'[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', d)
    all_subpaths: list[list[tuple[float, float]]] = []
    cur_subpath: list[tuple[float, float]] = []
    i = 0
    cur_x = 0.0
    cur_y = 0.0

    def emit(x, y):
        nonlocal cur_x, cur_y
        cur_subpath.append((x * SCALE, y * SCALE))
        cur_x, cur_y = x, y

    def close_subpath():
        nonlocal cur_subpath
        if len(cur_subpath) >= 2:
            all_subpaths.append(cur_subpath)
        cur_subpath = []

    def _num():
        nonlocal i
        v = float(tokens[i])
        i += 1
        return v

    def _bezier(cx1, cy1, cx2, cy2, ex, ey):
        # Sample cubic bezier: current point → (ex,ey) with control points (cx1,cy1) (cx2,cy2)
        sx, sy = cur_x, cur_y
        for s in (0.25, 0.5, 0.75):
            u = 1 - s
            bx = u**3 * sx + 3 * u**2 * s * cx1 + 3 * u * s**2 * cx2 + s**3 * ex
            by = u**3 * sy + 3 * u**2 * s * cy1 + 3 * u * s**2 * cy2 + s**3 * ey
            emit(bx, by)

    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == 'M':
            close_subpath()
            emit(_num(), _num())
        elif cmd == 'm':
            close_subpath()
            emit(cur_x + _num(), cur_y + _num())
        elif cmd == 'L':
            emit(_num(), _num())
        elif cmd == 'l':
            emit(cur_x + _num(), cur_y + _num())
        elif cmd == 'H':
            emit(_num(), cur_y)
        elif cmd == 'h':
            emit(cur_x + _num(), cur_y)
        elif cmd == 'V':
            emit(cur_x, _num())
        elif cmd == 'v':
            emit(cur_x, cur_y + _num())
        elif cmd == 'C':
            cx1, cy1 = _num(), _num()
            cx2, cy2 = _num(), _num()
            ex, ey = _num(), _num()
            _bezier(cx1, cy1, cx2, cy2, ex, ey)
            emit(ex, ey)
        elif cmd == 'c':
            cx1, cy1 = cur_x + _num(), cur_y + _num()
            cx2, cy2 = cur_x + _num(), cur_y + _num()
            ex, ey = cur_x + _num(), cur_y + _num()
            _bezier(cx1, cy1, cx2, cy2, ex, ey)
            emit(ex, ey)
        elif cmd in ('Z', 'z'):
            if cur_subpath:
                cur_subpath.append(cur_subpath[0])
            close_subpath()
        else:
            # Unknown command (e.g. S, Q, A, T) — skip safely by scanning to next command
            while i < len(tokens) and not tokens[i].isalpha():
                i += 1

    close_subpath()
    return all_subpaths


def _draw_evenodd_polygon(draw, subpaths: list[list[tuple[float, float]]], color):
    if not subpaths:
        return
    outer = subpaths[0]
    if len(outer) >= 3:
        draw.polygon(outer, fill=color)
    for hole in subpaths[1:]:
        if len(hole) >= 3:
            draw.polygon(hole, fill=(0, 0, 0, 0))


PERSISTENCE_ICONS = {
    0: 'volatile.svg',
    1: 'semi-persistent.svg',
    2: 'persistent.svg',
}
