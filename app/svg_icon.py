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

    def parse_paths(elem):
        tag = elem.tag
        if '}' in tag:
            tag = tag.split('}', 1)[1]
        if tag == 'path':
            d = elem.get('d', '')
            fill_rule = elem.get('fill-rule', 'nonzero')
            path_fill = elem.get('fill', None)
            if path_fill is None or path_fill == 'none':
                return
            if path_fill == '#000000' or path_fill == '#000':
                use_color = color
            elif path_fill == 'white' or path_fill == '#FFFFFF' or path_fill == '#FFF':
                use_color = '#FFFFFF'
            else:
                use_color = color

            pts = _flatten_path(d)
            if len(pts) >= 6:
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
                if rect_fill == '#000000' or rect_fill == '#000':
                    use_color = color
                else:
                    use_color = rect_fill
                draw.rectangle([x, y, x + w, y + h], fill=use_color)

        for child in elem:
            parse_paths(child)

    parse_paths(root)

    try:
        photo = ImageTk.PhotoImage(img)
    except RuntimeError:
        # No tkinter root yet — return PIL image for later conversion
        photo = img
    _icon_cache[cache_key] = photo
    return photo


def _flatten_path(d: str) -> list[list[tuple[float, float]]]:
    """Returns list of sub-paths, each being a list of (x, y) points"""
    tokens = re.findall(r'[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', d)
    all_subpaths: list[list[tuple[float, float]]] = []
    cur_subpath: list[tuple[float, float]] = []
    i = 0
    cur_x = 0.0
    cur_y = 0.0

    def emit(x, y):
        nonlocal cur_x, cur_y
        sx = x * SCALE
        sy = y * SCALE
        cur_subpath.append((sx, sy))
        cur_x, cur_y = x, y

    def close_subpath():
        nonlocal cur_subpath
        if len(cur_subpath) >= 2:
            all_subpaths.append(cur_subpath)
        cur_subpath = []

    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == 'M':
            close_subpath()
            emit(float(tokens[i]), float(tokens[i + 1]))
            i += 2
        elif cmd == 'L':
            emit(float(tokens[i]), float(tokens[i + 1]))
            i += 2
        elif cmd == 'H':
            emit(float(tokens[i]), cur_y)
            i += 1
        elif cmd == 'V':
            emit(cur_x, float(tokens[i]))
            i += 1
        elif cmd in ('Z', 'z'):
            if cur_subpath:
                cur_subpath.append(cur_subpath[0])
            close_subpath()

    close_subpath()
    return all_subpaths


def _draw_evenodd_polygon(draw, subpaths: list[list[tuple[float, float]]], color):
    """Even-odd fill: fill first sub-path (outer), erase subsequent (holes) with transparent"""
    if not subpaths:
        return
    # Fill outer boundary
    outer = subpaths[0]
    if len(outer) >= 3:
        draw.polygon(outer, fill=color)
    # Erase holes
    for hole in subpaths[1:]:
        if len(hole) >= 3:
            draw.polygon(hole, fill=(0, 0, 0, 0))


PERSISTENCE_ICONS = {
    0: 'volatile.svg',
    1: 'semi-persistent.svg',
    2: 'persistent.svg',
}
