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
NODE_H = 110
BANNER_H = 24


class FlowchartCanvas:
    def __init__(self, parent):
        self.canvas = tk.Canvas(parent, bg=CANVAS_BG, highlightthickness=0,
                                cursor='hand2')
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.graph: Graph | None = None
        self.house_color_map: dict[str, str] | None = None
        self.tag_persistence: dict[str, int] = {}
        self._images: list = []  # keep PhotoImage references alive
        self._press_x = 0
        self._press_y = 0
        self._popup_active = False
        self._popup_rect = (0, 0, 0, 0)
        self._hovered_node: str | None = None

        self.canvas.bind('<ButtonPress-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_release)
        self.canvas.bind('<MouseWheel>', self._on_mousewheel)
        self.canvas.bind('<Motion>', self._on_motion)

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
        h = NODE_H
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

        # Drop shadow
        self.canvas.create_rectangle(x + 3, y + 3, x + w + 3, y + h + 3,
                                     fill='#000000', outline='', width=0)

        # Main body (tag for click detection)
        body = self.canvas.create_rectangle(x, y, x + w, y + h,
                                            fill=fill, outline=outline, width=outline_w)
        self.canvas.itemconfig(body, tags=('node', trigger.id))

        # Banner bar
        accent = self._lighten(base, 0.2)
        self.canvas.create_rectangle(x, y, x + w, y + BANNER_H,
                                     fill=accent, outline='', width=0,
                                     tags=('node', trigger.id))

        # Left: persistence icon (from Tags)
        icon_size = BANNER_H - 4
        tp = self.tag_persistence.get(trigger.id)
        if tp is not None and tp in PERSISTENCE_ICONS:
            img = _cached_icon(PERSISTENCE_ICONS[tp], icon_size)
            self._images.append(img)
            self.canvas.create_image(x + icon_size // 2 + 4, y + BANNER_H / 2,
                                     image=img, anchor=tk.CENTER,
                                     tags=('node', trigger.id))
            icon_x = icon_size + 10
        else:
            icon_x = 14

        # Status icon (disabled)
        if trigger.disabled:
            dimg = _cached_icon('disabled.png', icon_size)
            self._images.append(dimg)
            self.canvas.create_image(x + icon_x + icon_size // 2, y + BANNER_H / 2,
                                     image=dimg, anchor=tk.CENTER,
                                     tags=('node', trigger.id))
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
                                    fill=clr, anchor=tk.E,
                                    tags=('node', trigger.id))
            cur_x -= 12
            if label != 'E':
                self.canvas.create_text(cur_x, y + BANNER_H / 2,
                                        text='|', font=(FONT_FAMILY, 8),
                                        fill=sep_color, anchor=tk.E,
                                        tags=('node', trigger.id))
                cur_x -= 6

        # Name (single line)
        name = trigger.name if trigger.name else f"#{trigger.id}"
        self.canvas.create_text(x + w/2, y + BANNER_H + 12, text=name,
                                font=(FONT_FAMILY, 10, 'bold'),
                                fill=TEXT_LIGHT, anchor=tk.N,
                                tags=('node', trigger.id))

        # ID | House
        house_text = trigger.house if trigger.house != '<none>' else '(无)'
        self.canvas.create_text(x + w/2, y + BANNER_H + 40,
                                text=f"ID:{trigger.id} | {house_text}",
                                font=(FONT_FAMILY, 8), fill=TEXT_COLOR,
                                tags=('node', trigger.id))

        # Events: N | Actions: N
        ec = len(trigger.events)
        ac = len(trigger.actions)
        self.canvas.create_text(x + w/2, y + BANNER_H + 62,
                                text=f"Events: {ec} | Actions: {ac}",
                                font=(FONT_FAMILY, 8, 'bold'), fill=TEXT_COLOR,
                                tags=('node', trigger.id))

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

        # Check if path passes through any node
        path = self._route_around_nodes(fx, fy, tx, ty, mid_y, edge.from_id, edge.to_id)
        self.canvas.create_line(*path,
                                fill=EDGE_COLOR, width=2,
                                arrow=tk.LAST, arrowshape=(12, 14, 6),
                                tags=(f'edge:{edge.from_id}:{edge.to_id}',
                                      f'from:{edge.from_id}'))

    def _route_around_nodes(self, fx, fy, tx, ty, mid_y, from_id, to_id) -> list[float]:
        x_min, x_max = min(fx, tx), max(fx, tx)

        obstacles = []
        for nid, node in self.graph.nodes.items():
            if nid == from_id or nid == to_id:
                continue
            nx, ny = node.x, node.y
            if (ny + NODE_H > min(fy, ty) - 5 and ny < max(fy, ty) + 5 and
                    nx + NODE_W > x_min - 5 and nx < x_max + 5):
                obstacles.append(node)

        if not obstacles:
            return [fx, fy, fx, mid_y, tx, mid_y, tx, ty]

        def path_ok(y_h):
            # Check horizontal segment
            for node in obstacles:
                nx, ny = node.x, node.y
                if (x_min < nx + NODE_W and x_max > nx and
                        y_h >= ny - 2 and y_h <= ny + NODE_H + 2):
                    return False
            # Check left vertical (from fx,fy down to fx,y_h)
            for node in obstacles:
                nx, ny = node.x, node.y
                if (abs(fx - (nx + NODE_W/2)) < NODE_W/2 + 4 and
                        fy < ny + NODE_H and y_h > ny - 4):
                    return False
            # Check right vertical (from tx,y_h down to tx,ty)
            for node in obstacles:
                nx, ny = node.x, node.y
                if (abs(tx - (nx + NODE_W/2)) < NODE_W/2 + 4 and
                        ty > ny - 4 and y_h < ny + NODE_H):
                    return False
            return True

        if path_ok(mid_y):
            return [fx, fy, fx, mid_y, tx, mid_y, tx, ty]

        for offset in range(40, int(abs(ty - fy)) + 60, 20):
            trial = fy + offset
            if trial >= ty:
                break
            if path_ok(trial):
                return [fx, fy, fx, trial, tx, trial, tx, ty]

        # Route outside all nodes: go far right, then down, then left
        far_x = max(n.x + NODE_W for n in obstacles) + 80 if obstacles else max(fx, tx) + NODE_W + 80
        return [fx, fy, fx, fy + 30, far_x, fy + 30,
                far_x, ty - 30, tx, ty - 30, tx, ty]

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
        if self._popup_active:
            return
        self._press_x = event.x
        self._press_y = event.y
        self.canvas.scan_mark(event.x, event.y)
        self.canvas.configure(cursor='fleur')

    def _on_drag(self, event):
        if self._popup_active:
            return
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_release(self, event):
        self.canvas.configure(cursor='hand2')
        if self._popup_active:
            self._on_popup_click(event)
            return
        dx = abs(event.x - self._press_x)
        dy = abs(event.y - self._press_y)
        if dx < 5 and dy < 5:
            self._on_click(event)

    def _on_click(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        overlapping = self.canvas.find_overlapping(cx - 1, cy - 1, cx + 1, cy + 1)
        for item_id in overlapping:
            tags = self.canvas.gettags(item_id)
            if 'node' in tags:
                for tag in tags:
                    if tag != 'node' and tag in self.graph.nodes:
                        self._show_node_details(tag)
                        return

    def _on_mousewheel(self, event):
        delta = int(-1 * (event.delta / 120)) * 3
        if event.state & 0x1:
            self.canvas.xview_scroll(delta, "units")
        else:
            self.canvas.yview_scroll(delta, "units")

    def _show_node_details(self, trig_id: str):
        trigger = self.graph.nodes[trig_id].trigger
        border_color = self._pick_color(trigger)

        # Canvas dimensions
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw < 100:
            cw = 800
            ch = 600

        # Detail panel — centered in viewport regardless of scroll
        pw, ph = 460, 400
        center_x = self.canvas.canvasx(cw / 2)
        center_y = self.canvas.canvasy(ch / 2)
        px = center_x - pw / 2
        py = center_y - ph / 2
        px = max(self.canvas.canvasx(20), px)
        py = max(self.canvas.canvasy(20), py)

        self.canvas.create_rectangle(px, py, px + pw, py + ph,
                                     fill='#252525', outline=border_color, width=3,
                                     tags=('popup',))

        self._popup_active = True
        self._popup_rect = (px, py, px + pw, py + ph)

        # Header
        self.canvas.create_text(px + 16, py + 18, text=trigger.name,
                                font=(FONT_FAMILY, 12, 'bold'), fill='#FFFFFF',
                                anchor=tk.W, tags=('popup',))

        status = '关闭' if trigger.disabled else '开启'
        self.canvas.create_text(px + pw - 16, py + 18,
                                text=f"ID: {trigger.id} | {trigger.house} | {status}",
                                font=(FONT_FAMILY, 8), fill='#888888',
                                anchor=tk.E, tags=('popup',))

        # Divider
        self.canvas.create_line(px + 12, py + 38, px + pw - 12, py + 38,
                                fill='#444444', width=1, tags=('popup',))

        # Events
        ty = py + 50
        self.canvas.create_text(px + 16, ty, text=f"Events ({len(trigger.events)})",
                                font=(FONT_FAMILY, 9, 'bold'), fill='#AAAAAA',
                                anchor=tk.W, tags=('popup',))
        ty += 22
        if trigger.events:
            for e in trigger.events:
                desc = get_event_desc(e.event_type)
                line = self._format_desc(e.event_type, desc, e.params) if desc else str(e.event_type)
                line = line[:75] + ('…' if len(line) > 75 else '')
                self.canvas.create_text(px + 24, ty, text=line,
                                        font=(FONT_FAMILY, 8), fill='#B0B0B0',
                                        anchor=tk.W, tags=('popup',))
                ty += 17
                if ty > py + ph - 100:
                    self.canvas.create_text(px + 24, ty, text='…',
                                            font=(FONT_FAMILY, 8), fill='#666666',
                                            anchor=tk.W, tags=('popup',))
                    break
        else:
            self.canvas.create_text(px + 24, ty, text='(无)',
                                    font=(FONT_FAMILY, 8), fill='#666666',
                                    anchor=tk.W, tags=('popup',))
            ty += 17

        # Divider
        ty += 6
        self.canvas.create_line(px + 12, ty, px + pw - 12, ty,
                                fill='#444444', width=1, tags=('popup',))
        ty += 10

        # Actions
        self.canvas.create_text(px + 16, ty, text=f"Actions ({len(trigger.actions)})",
                                font=(FONT_FAMILY, 9, 'bold'), fill='#AAAAAA',
                                anchor=tk.W, tags=('popup',))
        ty += 22
        if trigger.actions:
            for a in trigger.actions:
                desc = get_action_desc(a.action_type)
                line = self._format_desc(a.action_type, desc, a.params) if desc else str(a.action_type)
                line = line[:75] + ('…' if len(line) > 75 else '')
                self.canvas.create_text(px + 24, ty, text=line,
                                        font=(FONT_FAMILY, 8), fill='#B0B0B0',
                                        anchor=tk.W, tags=('popup',))
                ty += 17
        else:
            self.canvas.create_text(px + 24, ty, text='(无)',
                                    font=(FONT_FAMILY, 8), fill='#666666',
                                    anchor=tk.W, tags=('popup',))

        # Close hint
        self.canvas.create_text(px + pw / 2, py + ph - 14, text='点击弹窗外关闭',
                                font=(FONT_FAMILY, 7), fill='#555555',
                                anchor=tk.CENTER, tags=('popup',))

    def _format_desc(self, type_num: int, desc: str, params: list[str]) -> str:
        """Replace P1..P7 placeholders with actual param values"""
        result = f'{type_num}  {desc}'
        for i, val in enumerate(params):
            if val and val not in ('0', 'A', 'B'):
                placeholder = f'P{i + 1}'
                if placeholder in result:
                    result = result.replace(placeholder, val)
        return result

    def _dismiss_popup(self, event=None):
        self._popup_active = False
        self.canvas.delete('popup')

    def _on_popup_click(self, event):
        x1, y1, x2, y2 = self._popup_rect
        if x1 <= event.x <= x2 and y1 <= event.y <= y2:
            return
        self._dismiss_popup()

    def _on_motion(self, event):
        if self._popup_active or not self.graph:
            return
        # Find node under cursor
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        hit = None
        for nid, node in self.graph.nodes.items():
            if (node.x <= cx <= node.x + NODE_W and
                    node.y <= cy <= node.y + NODE_H):
                hit = nid
                break

        if hit != self._hovered_node:
            # Reset previous
            if self._hovered_node:
                edges = self.canvas.find_withtag(f'from:{self._hovered_node}')
                for eid in edges:
                    self.canvas.itemconfig(eid, fill=EDGE_COLOR, width=2)
            # Highlight new
            if hit:
                edges = self.canvas.find_withtag(f'from:{hit}')
                # Glow layer (thicker, dimmer)
                for eid in edges:
                    self.canvas.tag_raise(eid)
                for eid in edges:
                    self.canvas.itemconfig(eid, fill='#FFFFFF', width=3)
            self._hovered_node = hit
        delta = int(-1 * (event.delta / 120)) * 3
        if event.state & 0x1:
            self.canvas.xview_scroll(delta, "units")
        else:
            self.canvas.yview_scroll(delta, "units")
