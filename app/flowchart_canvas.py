import tkinter as tk
from graph_builder import Graph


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
EDGE_COLOR_DIM = '#2E7D32'
EDGE_LABEL = '开启'

CANVAS_BG = '#1E1E1E'
TEXT_COLOR = '#D0D0D0'
TEXT_LIGHT = '#FFFFFF'

NODE_W = 190
NODE_H = 84
RADIUS = 10


class FlowchartCanvas:
    def __init__(self, parent):
        self.canvas = tk.Canvas(parent, bg=CANVAS_BG, highlightthickness=0,
                                cursor='hand2')
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.graph: Graph | None = None
        self.house_color_map: dict[str, str] | None = None

        self.canvas.bind('<ButtonPress-1>', self._on_press)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_release)
        self.canvas.bind('<MouseWheel>', self._on_mousewheel)

    def render(self, graph: Graph, house_hex_map: dict[str, str] | None = None):
        self.canvas.delete('all')
        self.graph = graph
        self.house_color_map = house_hex_map

        if not graph.nodes:
            w = self.canvas.winfo_width() or 800
            h = self.canvas.winfo_height() or 600
            self.canvas.create_text(w/2, h/2, text="没有触发器数据",
                                    font=('Microsoft YaHei', 16), fill='#888')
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
        w, h = NODE_W, NODE_H
        trigger = node.trigger

        base = self._pick_color(trigger)

        if trigger.disabled:
            fill = self._darken(base, 0.25)
            outline = self._darken(base, 0.5)
            outline_w = 1
        else:
            fill = base
            outline = self._darken(base, 0.4)
            outline_w = 2

        # Drop shadow
        self._rounded_rect(x + 3, y + 3, w, h, RADIUS,
                           fill='#000000', outline='')

        # Main body
        self._rounded_rect(x, y, w, h, RADIUS,
                           fill=fill, outline=outline, outline_width=outline_w)

        # Top accent bar
        accent = self._lighten(base, 0.2)
        self._rounded_rect_top(x, y, w, 14, RADIUS, fill=accent, outline='')

        name = trigger.name if trigger.name else f"#{trigger.id}"
        if trigger.disabled:
            name = f"[关] {name}"

        self.canvas.create_text(x + w/2, y + 20, text=name,
                                font=('Microsoft YaHei', 10, 'bold'),
                                fill=TEXT_LIGHT, width=w - 16)

        house_text = trigger.house if trigger.house != '<none>' else '(无)'
        self.canvas.create_text(x + w/2, y + 40,
                                text=f"ID:{trigger.id} | {house_text}",
                                font=('Consolas', 8), fill=TEXT_COLOR)

        evt_types = ','.join(str(e.event_type) for e in trigger.events) if trigger.events else '-'
        act_types = ','.join(str(a.action_type) for a in trigger.actions) if trigger.actions else '-'
        self.canvas.create_text(x + w/2, y + 56,
                                text=f"E:{evt_types}    A:{act_types}",
                                font=('Consolas', 8), fill=TEXT_COLOR)

        diff = (f"{'√' if trigger.easy=='1' else '-'}"
                f"{'√' if trigger.normal=='1' else '-'}"
                f"{'√' if trigger.hard=='1' else '-'}")
        tag = '重' if trigger.persistence == '1' else ''
        self.canvas.create_text(x + w/2, y + 72,
                                text=f"{tag}    {diff}",
                                font=('Consolas', 7), fill=TEXT_COLOR)

    def _draw_edge(self, edge):
        from_node = self.graph.nodes.get(edge.from_id)
        to_node = self.graph.nodes.get(edge.to_id)
        if not from_node or not to_node:
            return

        fx = from_node.x + NODE_W / 2
        fy = from_node.y + NODE_H
        tx = to_node.x + NODE_W / 2
        ty = to_node.y

        dy = abs(ty - fy)
        cp_offset = max(40, dy * 0.3)

        points = [
            fx, fy,
            fx, fy + cp_offset,
            tx, ty - cp_offset,
            tx, ty,
        ]

        self.canvas.create_line(*points, fill=EDGE_COLOR_DIM, width=4,
                                smooth=True, splinesteps=36)
        self.canvas.create_line(*points, fill=EDGE_COLOR, width=2,
                                smooth=True, splinesteps=36,
                                arrow=tk.LAST, arrowshape=(12, 14, 6))

        mid_x = (fx + tx) / 2
        mid_y = (fy + ty) / 2
        self.canvas.create_text(mid_x + 16, mid_y - 6, text=EDGE_LABEL,
                                font=('Microsoft YaHei', 7), fill=EDGE_COLOR,
                                anchor=tk.W)

    # ── rounded rectangle helpers ──────────────────────────────

    def _rounded_rect(self, x, y, w, h, r, fill='', outline='', outline_width=1):
        items = []
        items.append(self.canvas.create_arc(
            x, y, x + 2*r, y + 2*r, start=90, extent=90,
            fill=fill, outline='', width=0))
        items.append(self.canvas.create_arc(
            x + w - 2*r, y, x + w, y + 2*r, start=0, extent=90,
            fill=fill, outline='', width=0))
        items.append(self.canvas.create_arc(
            x, y + h - 2*r, x + 2*r, y + h, start=180, extent=90,
            fill=fill, outline='', width=0))
        items.append(self.canvas.create_arc(
            x + w - 2*r, y + h - 2*r, x + w, y + h, start=270, extent=90,
            fill=fill, outline='', width=0))

        items.append(self.canvas.create_rectangle(
            x + r, y, x + w - r, y + h, fill=fill, outline='', width=0))
        items.append(self.canvas.create_rectangle(
            x, y + r, x + w, y + h - r, fill=fill, outline='', width=0))

        if outline:
            items.append(self.canvas.create_arc(
                x, y, x + 2*r, y + 2*r, start=90, extent=90,
                style=tk.ARC, outline=outline, width=outline_width))
            items.append(self.canvas.create_arc(
                x + w - 2*r, y, x + w, y + 2*r, start=0, extent=90,
                style=tk.ARC, outline=outline, width=outline_width))
            items.append(self.canvas.create_arc(
                x, y + h - 2*r, x + 2*r, y + h, start=180, extent=90,
                style=tk.ARC, outline=outline, width=outline_width))
            items.append(self.canvas.create_arc(
                x + w - 2*r, y + h - 2*r, x + w, y + h, start=270, extent=90,
                style=tk.ARC, outline=outline, width=outline_width))
            items.append(self.canvas.create_line(
                x + r, y, x + w - r, y, fill=outline, width=outline_width))
            items.append(self.canvas.create_line(
                x + r, y + h, x + w - r, y + h, fill=outline, width=outline_width))
            items.append(self.canvas.create_line(
                x, y + r, x, y + h - r, fill=outline, width=outline_width))
            items.append(self.canvas.create_line(
                x + w, y + r, x + w, y + h - r, fill=outline, width=outline_width))

    def _rounded_rect_top(self, x, y, w, h, r, fill='', outline=''):
        self.canvas.create_arc(x, y, x + 2*r, y + 2*r, start=90, extent=90,
                               fill=fill, outline='', width=0)
        self.canvas.create_arc(x + w - 2*r, y, x + w, y + 2*r, start=0, extent=90,
                               fill=fill, outline='', width=0)
        self.canvas.create_rectangle(x + r, y, x + w - r, y + h,
                                     fill=fill, outline='', width=0)
        self.canvas.create_rectangle(x, y + r, x + w, y + h,
                                     fill=fill, outline='', width=0)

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
