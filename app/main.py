import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk
from tkinter import filedialog, messagebox
from map_parser import MapParser
from graph_builder import Graph
from layout_engine import LayoutEngine
from flowchart_canvas import FlowchartCanvas


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("RA2/YR 任务流程图")
        self.root.geometry("1200x800")
        self.root.configure(bg='white')

        self.parser: MapParser | None = None
        self.graph: Graph | None = None

        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开 .map 文件...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")

        tool_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tool_menu)
        tool_menu.add_command(label="孤岛触发验证", command=self.show_island_triggers)

        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-q>', lambda e: self.root.quit())

        self.canvas_widget = FlowchartCanvas(self.root)

        self.root.mainloop()

    def open_file(self):
        filepath = filedialog.askopenfilename(
            title="选择 .map 文件",
            filetypes=[("红警地图文件", "*.map"), ("所有文件", "*.*")]
        )
        if not filepath:
            return

        try:
            parser = MapParser()
            parser.parse(filepath)

            graph = Graph()
            graph.build(parser)

            self.parser = parser
            self.graph = graph

            layout = LayoutEngine(graph)
            layout.layout()

            house_hex_map: dict[str, str] = {}
            for t in parser.triggers.values():
                h = t.house
                if h not in house_hex_map:
                    hex_c = parser.get_house_hex(h)
                    if hex_c:
                        house_hex_map[h] = hex_c

            self.canvas_widget.render(graph, house_hex_map)

            self.root.title(f"RA2/YR 任务流程图 - {os.path.basename(filepath)}  "
                            f"({len(graph.nodes)}个触发器, {len(graph.edges)}条连线)")

        except Exception as e:
            messagebox.showerror("错误", f"解析文件失败：\n{e}")

    def show_island_triggers(self):
        if not self.parser or not self.graph:
            messagebox.showwarning("提示", "请先打开一个 .map 文件")
            return

        # Collect targets of all action type 53 edges
        activated: set[str] = set()
        for edge in self.graph.edges:
            activated.add(edge.to_id)

        # Island: DISABLED=1 AND not activated by any edge
        islands: list[tuple[str, str]] = []
        for trig_id, t in self.parser.triggers.items():
            if trig_id not in self.graph.nodes:
                continue
            if t.disabled and trig_id not in activated:
                islands.append((trig_id, t.name))

        # Show in popup window
        win = tk.Toplevel(self.root)
        win.title(f"孤岛触发验证 ({len(islands)}个)")
        win.geometry("520x400")
        win.configure(bg='white')
        win.transient(self.root)

        frame = tk.Frame(win, bg='white')
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        tk.Label(frame, text=f"以下 {len(islands)} 个触发为关闭状态且全程未被激活：",
                 font=('Microsoft YaHei', 10), bg='white', anchor=tk.W).pack(fill=tk.X)

        list_frame = tk.Frame(frame, bg='white')
        list_frame.pack(fill=tk.BOTH, expand=True, pady=6)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                             font=('Consolas', 10), selectmode=tk.SINGLE)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)

        for trig_id, name in islands:
            listbox.insert(tk.END, f"{trig_id}  {name}")

        if not islands:
            listbox.insert(tk.END, "(无)")
            listbox.config(fg='#999')

        btn = tk.Button(frame, text="关闭", command=win.destroy,
                        font=('Microsoft YaHei', 9))
        btn.pack(pady=(4, 0))


if __name__ == '__main__':
    App()
