import os
import tkinter as tk
from PIL import Image, ImageTk
from graph_builder import Graph
from map_parser import get_event_desc, get_action_desc

ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons')


HOUSE_COLORS = {
    '<none>':       '#D9D9D9',
    'Americans':    '#4488FF',
    'Alliance':     '#4488FF',
    'French':       '#4466DD',
    'Germans':      '#888888',
    'British':      '#CC4444',
    'Africans':     '#44AA44',
    'Arabs':        '#DD8800',
    'Confederation':'#44AAAA',
    'Russians':     '#CC4444',
    'Libyans':      '#44AA44',
    'Iraqis':       '#44AA44',
    'Cubans':       '#44AA44',
    'Koreans':      '#AAAA44',
    'YuriCountry':  '#AA44FF',
    'Neutral':      '#AAAAAA',
    'Special':      '#DDDD00',
}

EDGE_COLOR = '#4CAF50'

CANVAS_BG = '#1E1E1E'
TEXT_COLOR = '#D0D0D0'
TEXT_LIGHT = '#FFFFFF'

FONT_FAMILY = 'HarmonyOS Sans SC'

PERSISTENCE_ICONS = {
    0: 'volatile.png',
    1: 'semi-persistent.png',
    2: 'persistent.png',
}


def _load_icon(filename: str, size: int) -> ImageTk.PhotoImage:
    path = os.path.join(ICONS_DIR, filename)
    img = Image.open(path)
    img = img.resize((size, size), Image.LANCZOS)
    return ImageTk.PhotoImage(img)

_icon_cache: dict[str, ImageTk.PhotoImage] = {}

def _cached_icon(filename: str, size: int) -> ImageTk.PhotoImage:
    key = f'{filename}:{size}'
    if key not in _icon_cache:
        _icon_cache[key] = _load_icon(filename, size)
    return _icon_cache[key]

NODE_W = 250
NODE_H = 200
BANNER_H = 24
MAX_LIST_ITEMS = 4


class FlowchartCanvas:
    def __init__(self, parent):
        self.canvas = tk.Canvas(parent, bg=CANVAS_BG, highlightthickness=0,
                                cursor='hand2')
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.graph: Graph | None = None
        self.house_color_map: dict[str, str] | None = None
        self.tag_persistence: dict[str, int] = {}
        self._images: list = []  # keep PhotoImage references alive

        self.canvas.bind('<ButtonPress-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_release)
        self.canvas.bind('<MouseWheel>', self._on_mousewheel)

    def render(self, graph: Graph, house_hex_map: dict[str, str] | None = None,
               tag_persistence: dict[str, int] | None = None):
        self.canvas.delete('all')
        self._images.clear()
        self.graph = graph
        self.house_color_map = house_hex_map
        self.tag_persistence = tag_persistence or {}

        if not graph.nodes:
            w = self.canvas.winfo_width() or 800
            h = self.canvas.winfo_height() or 600
            self.canvas.create_text(w/2, h/2, text="没有触发器数据",
                                    font=(FONT_FAMILY, 16), fill='#888')
            return

        max_x = max(n.x for n in graph.nodes.values()) + NODE_W + 60
        max_y = max(n.y for n in graph.nodes.values()) + NODE_H + 60
        self.canvas.configure(scrollregion=(0, 0, max_x, max_y))

        for edge in graph.edges:
            self._draw_edge(edge)

        for nid, node in graph.nodes.items():
            self._draw_node(node)

    def _pick_color(self, trigger):
        color = None
        if self.house_color_map:
            color = self.house_color_map.get(trigger.house)
        if not color:
            color = HOUSE_COLORS.get(trigger.house, '#4A4A4A')
        return color

    def _draw_node(self, node):
        x, y = node.x, node.y
        w = NODE_W
        trigger = node.trigger

        base = self._pick_color(trigger)

        if trigger.disabled:
            fill = base
            outline = self._darken(base, 0.4)
            outline_w = 1
        else:
            fill = base
            outline = self._darken(base, 0.4)
            outline_w = 2

        # Build event/action lines
        evt_lines: list[str] = []
        for e in trigger.events:
            desc = get_event_desc(e.event_type)
            if desc:
                evt_lines.append(f"{e.event_type} {desc}")
            else:
                evt_lines.append(str(e.event_type))

        if len(evt_lines) > MAX_LIST_ITEMS:
            evt_lines = evt_lines[:MAX_LIST_ITEMS]
            evt_lines.append(f"+{len(trigger.events) - MAX_LIST_ITEMS} more")

        act_lines: list[str] = []
        for a in trigger.actions:
            desc = get_action_desc(a.action_type)
            if desc:
                act_lines.append(f"{a.action_type} {desc}")
            else:
                act_lines.append(str(a.action_type))

        if len(act_lines) > MAX_LIST_ITEMS:
            act_lines = act_lines[:MAX_LIST_ITEMS]
            act_lines.append(f"+{len(trigger.actions) - MAX_LIST_ITEMS} more")

        h = NODE_H

        # Drop shadow
        self.canvas.create_rectangle(x + 3, y + 3, x + w + 3, y + h + 3,
                                     fill='#000000', outline='', width=0)

        # Main body
        self.canvas.create_rectangle(x, y, x + w, y + h,
                                     fill=fill, outline=outline, width=outline_w)

        # Banner bar
        accent = self._lighten(base, 0.2)
        self.canvas.create_rectangle(x, y, x + w, y + BANNER_H,
                                     fill=accent, outline='', width=0)

        # Left: persistence icon (from Tags)
        icon_size = BANNER_H - 4
        tp = self.tag_persistence.get(trigger.id)
        if tp is not None and tp in PERSISTENCE_ICONS:
            img = _cached_icon(PERSISTENCE_ICONS[tp], icon_size)
            self._images.append(img)
            self.canvas.create_image(x + icon_size // 2 + 4, y + BANNER_H / 2,
                                     image=img, anchor=tk.CENTER)
            icon_x = icon_size + 10
        else:
            icon_x = 14

        # Status icon (disabled)
        if trigger.disabled:
            dimg = _cached_icon('disabled.png', icon_size)
            self._images.append(dimg)
            self.canvas.create_image(x + icon_x + icon_size // 2, y + BANNER_H / 2,
                                     image=dimg, anchor=tk.CENTER)
            icon_x += icon_size + 6

        # Right: E | M | H
        diff_parts = []
        for label, val in [('E', trigger.easy), ('M', trigger.normal), ('H', trigger.hard)]:
            clr = '#FFFFFF' if val == '1' else '#808080'
            diff_parts.append((label, clr))

        sep_color = '#555555'
        cur_x = x + w - 10
        for label, clr in reversed(diff_parts):
            self.canvas.create_text(cur_x, y + BANNER_H / 2,
                                    text=label, font=(FONT_FAMILY, 8, 'bold'),
                                    fill=clr, anchor=tk.E)
            cur_x -= 12
            if label != 'E':
                self.canvas.create_text(cur_x, y + BANNER_H / 2,
                                        text='|', font=(FONT_FAMILY, 8),
                                        fill=sep_color, anchor=tk.E)
                cur_x -= 6

        # Name (single line)
        name = trigger.name if trigger.name else f"#{trigger.id}"
        self.canvas.create_text(x + w/2, y + BANNER_H + 12, text=name,
                                font=(FONT_FAMILY, 10, 'bold'),
                                fill=TEXT_LIGHT, anchor=tk.N)

        # ID | House
        house_text = trigger.house if trigger.house != '<none>' else '(无)'
        self.canvas.create_text(x + w/2, y + BANNER_H + 30,
                                text=f"ID:{trigger.id} | {house_text}",
                                font=(FONT_FAMILY, 8), fill=TEXT_COLOR)

        # Events / Actions list
        list_y = y + BANNER_H + 50
        list_w = w - 12
        list_x = x + 6
        list_h = h - (BANNER_H + 50) - 8

        self.canvas.create_rectangle(list_x, list_y, list_x + list_w, list_y + list_h,
                                     fill='#2A2A2A', outline='', width=0)

        line_y = list_y + 4
        self.canvas.create_text(list_x + 8, line_y, text='Events:',
                                font=(FONT_FAMILY, 8, 'bold'), fill='#999999', anchor=tk.W)
        line_y += 15
        for line in evt_lines:
            text = line[:60] + ('\u2026' if len(line) > 60 else '')
            self.canvas.create_text(list_x + 12, line_y, text=text,
                                    font=(FONT_FAMILY, 7), fill='#B0B0B0', anchor=tk.W)
            line_y += 14

        line_y += 3
        self.canvas.create_text(list_x + 8, line_y, text='Actions:',
                                font=(FONT_FAMILY, 8, 'bold'), fill='#999999', anchor=tk.W)
        line_y += 15
        for line in act_lines:
            text = line[:60] + ('\u2026' if len(line) > 60 else '')
            self.canvas.create_text(list_x + 12, line_y, text=text,
                                    font=(FONT_FAMILY, 7), fill='#B0B0B0', anchor=tk.W)
            line_y += 14

        # Events / Actions
        evt_types = ','.join(str(e.event_type) for e in trigger.events) if trigger.events else '-'
        act_types = ','.join(str(a.action_type) for a in trigger.actions) if trigger.actions else '-'
        self.canvas.create_text(x + w/2, y + BANNER_H + 68,
                                text=f"E:{evt_types}    A:{act_types}",
                                font=(FONT_FAMILY, 8), fill=TEXT_COLOR)

    def _draw_edge(self, edge):
        from_node = self.graph.nodes.get(edge.from_id)
        to_node = self.graph.nodes.get(edge.to_id)
        if not from_node or not to_node:
            return

        fx = from_node.x + NODE_W / 2
        fy = from_node.y + NODE_H
        tx = to_node.x + NODE_W / 2
        ty = to_node.y

        mid_y = (fy + ty) / 2

        self.canvas.create_line(fx, fy, fx, mid_y, tx, mid_y, tx, ty,
                                fill=EDGE_COLOR, width=2,
                                arrow=tk.LAST, arrowshape=(12, 14, 6))

    # ── color helpers ──────────────────────────────────────────

    def _darken(self, hex_color: str, factor: float) -> str:
        r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
        r, g, b = int(r * factor), int(g * factor), int(b * factor)
        return f'#{r:02x}{g:02x}{b:02x}'

    def _lighten(self, hex_color: str, factor: float) -> str:
        r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
        r = min(255, int(r + (255 - r) * factor))
        g = min(255, int(g + (255 - g) * factor))
        b = min(255, int(b + (255 - b) * factor))
        return f'#{r:02x}{g:02x}{b:02x}'

    # ── interaction ────────────────────────────────────────────

    def _on_press(self, event):
        self.canvas.scan_mark(event.x, event.y)
        self.canvas.configure(cursor='fleur')

    def _on_drag(self, event):
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_release(self, event):
        self.canvas.configure(cursor='hand2')

    def _on_mousewheel(self, event):
        delta = int(-1 * (event.delta / 120)) * 3
        if event.state & 0x1:
            self.canvas.xview_scroll(delta, "units")
        else:
            self.canvas.yview_scroll(delta, "units")
