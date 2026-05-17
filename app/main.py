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

        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开 .map 文件...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")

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


if __name__ == '__main__':
    App()
