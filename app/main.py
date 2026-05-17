import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from map_parser import MapParser
from graph_builder import Graph
from layout_engine import LayoutEngine
from flowchart_canvas import FlowchartCanvas
from font_loader import load_fonts

load_fonts()

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("RA2/YR 任务流程图")
        self.root.geometry("1200x800")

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

            tag_persistence: dict[str, int] = {}
            for tid in parser.triggers:
                p = parser.get_tag_persistence(tid)
                if p is not None:
                    tag_persistence[tid] = p

            self.canvas_widget.render(graph, house_hex_map, tag_persistence)

            self.root.title(f"RA2/YR 任务流程图 - {os.path.basename(filepath)}  "
                            f"({len(graph.nodes)}个触发器, {len(graph.edges)}条连线)")

        except Exception as e:
            messagebox.showerror("错误", f"解析文件失败：\n{e}")

    def show_island_triggers(self):
        if not self.parser or not self.graph:
            messagebox.showwarning("提示", "请先打开一个 .map 文件")
            return

        activated: set[str] = {e.to_id for e in self.graph.edges}

        islands: list[tuple[str, str]] = []
        for trig_id, t in self.parser.triggers.items():
            if trig_id not in self.graph.nodes:
                continue
            if t.disabled and trig_id not in activated:
                islands.append((trig_id, t.name))

        win = ctk.CTkToplevel(self.root)
        win.title(f"孤岛触发验证 ({len(islands)}个)")
        win.geometry("520x400")
        win.transient(self.root)

        ctk.CTkLabel(win, text=f"以下 {len(islands)} 个触发为关闭状态且全程未被激活：",
                     font=ctk.CTkFont(family="HarmonyOS Sans SC", size=13)).pack(pady=(12, 6), padx=16, anchor=tk.W)

        textbox = ctk.CTkTextbox(win, font=ctk.CTkFont(family="HarmonyOS Sans SC", size=12),
                                 wrap="none")
        textbox.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 8))

        textbox.configure(state="normal")
        if islands:
            for trig_id, name in islands:
                textbox.insert(tk.END, f"{trig_id}  {name}\n")
        else:
            textbox.insert(tk.END, "(无)")
            textbox.configure(text_color="#888888")
        textbox.configure(state="disabled")

        ctk.CTkButton(win, text="关闭", command=win.destroy,
                      width=80, height=32).pack(pady=(0, 12))


if __name__ == '__main__':
    try:
        App()
    except Exception as e:
        import traceback
        import tempfile
        err = traceback.format_exc()
        log_path = os.path.join(tempfile.gettempdir(), 'missionflowchart_error.log')
        with open(log_path, 'w', encoding='utf-8') as f:
            f.write(err)
        try:
            from tkinter import messagebox
            messagebox.showerror("启动错误", f"{e}\n\n详细日志已写入：{log_path}")
        except Exception:
            import subprocess
            subprocess.run(['notepad', log_path])
            print(err)
