import os
import re
import xml.etree.ElementTree as ET

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons', 'svg')

SVG_NS = 'http://www.w3.org/2000/svg'


class SvgIcon:
    """解析 SVG 文件并绘制到 tkinter Canvas"""

    def __init__(self, filename: str):
        filepath = os.path.join(ICONS_DIR, filename)
        tree = ET.parse(filepath)
        root = tree.getroot()
        self.paths: list[dict] = []
        vb = root.get('viewBox')
        if vb:
            parts = [float(x) for x in vb.split()]
            self.vb_w = parts[2] - parts[0]
            self.vb_h = parts[3] - parts[1]
            self.vb_x = parts[0]
            self.vb_y = parts[1]
        else:
            self.vb_w = 24
            self.vb_h = 24
            self.vb_x = 0
            self.vb_y = 0

        for elem in root.iter():
            tag = elem.tag
            if '}' in tag:
                tag = tag.split('}', 1)[1]
            if tag == 'path':
                d = elem.get('d', '')
                self.paths.append({'d': d, 'type': 'path'})
            elif tag == 'rect':
                self.paths.append({
                    'type': 'rect',
                    'x': float(elem.get('x', 0)),
                    'y': float(elem.get('y', 0)),
                    'w': float(elem.get('width', 0)),
                    'h': float(elem.get('height', 0)),
                })

    def draw(self, canvas, cx: float, cy: float, size: float, color: str = '#FFFFFF'):
        scale = size / max(self.vb_w, self.vb_h)
        ox = cx - (self.vb_w * scale) / 2
        oy = cy - (self.vb_h * scale) / 2

        for item in self.paths:
            if item['type'] == 'rect':
                rx = ox + (item['x'] - self.vb_x) * scale
                ry = oy + (item['y'] - self.vb_y) * scale
                rw = item['w'] * scale
                rh = item['h'] * scale
                canvas.create_rectangle(rx, ry, rx + rw, ry + rh,
                                        fill=color, outline='', width=0)
            elif item['type'] == 'path':
                self._draw_path(canvas, item['d'], ox, oy, scale, color)

    def _draw_path(self, canvas, d: str, ox: float, oy: float,
                   scale: float, color: str):
        points = []
        commands = self._parse_path(d, self.vb_x, self.vb_y, scale, ox, oy)

        for cmd in commands:
            if cmd[0] == 'M':
                points = [(cmd[1], cmd[2])]
            elif cmd[0] == 'L':
                points.append((cmd[1], cmd[2]))
            elif cmd[0] == 'Z':
                if len(points) >= 3:
                    flat = []
                    for px, py in points:
                        flat.extend([px, py])
                    canvas.create_polygon(*flat, fill=color, outline=color, width=0)

    def _parse_path(self, d: str, vb_x: float, vb_y: float,
                    scale: float, ox: float, oy: float) -> list:
        tokens = re.findall(r'[A-Za-z]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', d)
        result = []
        i = 0
        cur_x = 0.0
        cur_y = 0.0

        while i < len(tokens):
            cmd = tokens[i]
            i += 1

            if cmd == 'M':
                x = float(tokens[i]); y = float(tokens[i + 1]); i += 2
                cur_x, cur_y = x, y
                result.append(('M', ox + (x - vb_x) * scale, oy + (y - vb_y) * scale))
            elif cmd == 'm':
                x = float(tokens[i]); y = float(tokens[i + 1]); i += 2
                cur_x += x; cur_y += y
                result.append(('M', ox + (cur_x - vb_x) * scale, oy + (cur_y - vb_y) * scale))
            elif cmd == 'L':
                x = float(tokens[i]); y = float(tokens[i + 1]); i += 2
                cur_x, cur_y = x, y
                result.append(('L', ox + (x - vb_x) * scale, oy + (y - vb_y) * scale))
            elif cmd == 'l':
                x = float(tokens[i]); y = float(tokens[i + 1]); i += 2
                cur_x += x; cur_y += y
                result.append(('L', ox + (cur_x - vb_x) * scale, oy + (cur_y - vb_y) * scale))
            elif cmd == 'H':
                x = float(tokens[i]); i += 1
                cur_x = x
                result.append(('L', ox + (x - vb_x) * scale, oy + (cur_y - vb_y) * scale))
            elif cmd == 'h':
                x = float(tokens[i]); i += 1
                cur_x += x
                result.append(('L', ox + (cur_x - vb_x) * scale, oy + (cur_y - vb_y) * scale))
            elif cmd == 'V':
                y = float(tokens[i]); i += 1
                cur_y = y
                result.append(('L', ox + (cur_x - vb_x) * scale, oy + (y - vb_y) * scale))
            elif cmd == 'v':
                y = float(tokens[i]); i += 1
                cur_y += y
                result.append(('L', ox + (cur_x - vb_x) * scale, oy + (cur_y - vb_y) * scale))
            elif cmd == 'Z' or cmd == 'z':
                result.append(('Z', 0, 0))

        return result


_icon_cache: dict[str, SvgIcon] = {}


def get_icon(name: str) -> SvgIcon:
    if name not in _icon_cache:
        _icon_cache[name] = SvgIcon(name)
    return _icon_cache[name]


PERSISTENCE_ICONS = {
    0: 'volatile.svg',
    1: 'semi-persistent.svg',
    2: 'persistent.svg',
}
