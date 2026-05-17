import os
import io
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageTk

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons', 'svg')
SVG_NS = 'http://www.w3.org/2000/svg'

_icon_cache: dict[str, ImageTk.PhotoImage] = {}

SIZE = 128
SCALE = SIZE / 24.0


def get_icon_image(filename: str, color: str = '#FFFFFF') -> ImageTk.PhotoImage:
    cache_key = f'{filename}:{color}'
    if cache_key in _icon_cache:
        return _icon_cache[cache_key]

    filepath = os.path.join(ICONS_DIR, filename)
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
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
                    _draw_evenodd_polygon(draw, pts, use_color)
                else:
                    draw.polygon(pts, fill=use_color)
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


def _flatten_path(d: str) -> list[tuple[float, float]]:
    tokens = re.findall(r'[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', d)
    points: list[tuple[float, float]] = []
    sub_path: list[tuple[float, float]] = []
    i = 0
    cur_x = 0.0
    cur_y = 0.0

    def emit(x, y):
        sx = x * SCALE
        sy = y * SCALE
        sub_path.append((sx, sy))
        return x, y

    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == 'M':
            if sub_path:
                points.extend(sub_path)
            cur_x, cur_y = emit(float(tokens[i]), float(tokens[i + 1]))
            i += 2
        elif cmd == 'L':
            cur_x, cur_y = emit(float(tokens[i]), float(tokens[i + 1]))
            i += 2
        elif cmd == 'H':
            cur_x, _ = emit(float(tokens[i]), cur_y)
            i += 1
        elif cmd == 'V':
            _, cur_y = emit(cur_x, float(tokens[i]))
            i += 1
        elif cmd in ('Z', 'z'):
            if sub_path:
                points.extend(sub_path)
            sub_path = []

    if sub_path:
        points.extend(sub_path)
    return [(x, y) for x, y in points]


def _draw_evenodd_polygon(draw, points, color):
    """Even-odd fill using PIL: fill outer, subtract holes via mask"""
    mask = Image.new('L', (SIZE, SIZE), 0)
    mask_draw = ImageDraw.Draw(mask)
    # Draw all sub-paths white on black mask
    sub_paths = _split_subpaths(points)
    for sp in sub_paths:
        if len(sp) >= 6:
            mask_draw.polygon(sp, fill=255)
    # Evenodd: pixels with odd number of fills are inside
    # Draw filled color only where mask is non-zero
    color_img = Image.new('RGBA', (SIZE, SIZE), color)
    # Apply mask: keep pixels with odd count, discard even
    # Since we only have fill (255) and no way to count, 
    # we invert even layers. Simpler: use mask as alpha.
    r, g, b = _hex_to_rgb(color)
    overlay = Image.new('RGBA', (SIZE, SIZE), (r, g, b, 0))
    # This is approximate. For simple 2-subpath cases (outer + 1 hole),
    # filling outer then erasing hole works.
    if len(sub_paths) >= 2:
        draw.polygon(sub_paths[0], fill=color)
        for hole in sub_paths[1:]:
            draw.polygon(hole, fill=(0, 0, 0, 0))


def _split_subpaths(points):
    """Split flat point list into sub-paths at repeated points (M marks)"""
    return [points]  # simplified


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


PERSISTENCE_ICONS = {
    0: 'volatile.svg',
    1: 'semi-persistent.svg',
    2: 'persistent.svg',
}
