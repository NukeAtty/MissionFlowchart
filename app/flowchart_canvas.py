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
EDGE_LABEL = '开启'

CANVAS_BG = '#1E1E1E'
TEXT_COLOR = '#E0E0E0'
TEXT_LIGHT = '#FFFFFF'
OUTLINE_COLOR = '#555555'
OUTLINE_DISABLED = '#444444'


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

        max_x = max(n.x for n in graph.nodes.values()) + 190 + 60
        max_y = max(n.y for n in graph.nodes.values()) + 84 + 60
        self.canvas.configure(scrollregion=(0, 0, max_x, max_y))

        for edge in graph.edges:
            self._draw_edge(edge)

        for nid, node in graph.nodes.items():
            self._draw_node(node)

    def _draw_node(self, node):
        x, y = node.x, node.y
        w, h = 190, 84
        trigger = node.trigger

        color = '#4A4A4A'
        if self.house_color_map:
            color = self.house_color_map.get(trigger.house)
        if not color:
            color = HOUSE_COLORS.get(trigger.house, '#4A4A4A')

        outline_style = OUTLINE_DISABLED if trigger.disabled else OUTLINE_COLOR
        fill_color = self._mix_dark(color) if trigger.disabled else color

        self.canvas.create_rectangle(x, y, x + w, y + h,
                                     fill=fill_color, outline=outline_style, width=2)

        text_color = TEXT_LIGHT

        name = trigger.name if trigger.name else f"#{trigger.id}"
        if trigger.disabled:
            name = f"[关] {name}"
        self.canvas.create_text(x + w/2, y + 14, text=name,
                                font=('Microsoft YaHei', 10, 'bold'), fill=text_color,
                                width=w - 10)

        house_text = trigger.house if trigger.house != '<none>' else '(无)'
        self.canvas.create_text(x + w/2, y + 34, text=f"ID:{trigger.id} | {house_text}",
                                font=('Consolas', 8), fill=TEXT_COLOR)

        evt_types = ','.join(str(e.event_type) for e in trigger.events) if trigger.events else '-'
        act_types = ','.join(str(a.action_type) for a in trigger.actions) if trigger.actions else '-'
        self.canvas.create_text(x + w/2, y + 54, text=f"E:{evt_types}    A:{act_types}",
                                font=('Consolas', 8), fill=TEXT_COLOR)

        diff = f"{'√' if trigger.easy=='1' else '-'}{'√' if trigger.normal=='1' else '-'}{'√' if trigger.hard=='1' else '-'}"
        self.canvas.create_text(x + w/2, y + 72, text=f"{'重' if trigger.persistence=='1' else ''}    {diff}",
                                font=('Consolas', 7), fill=TEXT_COLOR)

    def _mix_dark(self, hex_color: str) -> str:
        r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
        r = int(r * 0.45)
        g = int(g * 0.45)
        b = int(b * 0.45)
        return f'#{r:02x}{g:02x}{b:02x}'

    def _draw_edge(self, edge):
        from_node = self.graph.nodes.get(edge.from_id)
        to_node = self.graph.nodes.get(edge.to_id)
        if not from_node or not to_node:
            return

        w = 190
        h = 84

        fx = from_node.x + w / 2
        fy = from_node.y + h
        tx = to_node.x + w / 2
        ty = to_node.y

        self.canvas.create_line(fx, fy, tx, ty, fill=EDGE_COLOR, width=2,
                                arrow=tk.LAST, arrowshape=(10, 12, 5),
                                smooth=True, splinesteps=24)

        mid_x = (fx + tx) / 2
        mid_y = (fy + ty) / 2
        self.canvas.create_text(mid_x + 10, mid_y - 4, text=EDGE_LABEL,
                                font=('Microsoft YaHei', 7), fill=EDGE_COLOR,
                                anchor=tk.W)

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
