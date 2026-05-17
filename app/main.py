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

FONT = 'HarmonyOS Sans SC'


class Dropdown(ctk.CTkFrame):
    def __init__(self, parent, items: list[tuple[str, callable]], on_select: callable):
        super().__init__(parent, fg_color='#2B2B2B', corner_radius=6,
                         border_width=1, border_color='#444444')
        for label, cmd in items:
            if label == '---':
                sep = ctk.CTkFrame(self, height=1, fg_color='#444444')
                sep.pack(fill=tk.X, padx=8, pady=2)
            else:
                def handler(c=cmd):
                    on_select()
                    if c:
                        c()
                btn = ctk.CTkButton(self, text=label, command=handler,
                                    fg_color='transparent', hover_color='#3A3A3A',
                                    text_color='#CCCCCC',
                                    font=ctk.CTkFont(family=FONT, size=12),
                                    anchor=tk.W, height=30, corner_radius=0)
                btn.pack(fill=tk.X, padx=8, pady=1)


class App:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("RA2/YR 任务流程图")
        self.root.geometry("1200x800")

        self.parser: MapParser | None = None
        self.graph: Graph | None = None

        self._active_dropdown: Dropdown | None = None

        # ── Custom nav bar ──────────────────────────────────────
        self.nav = ctk.CTkFrame(self.root, height=32, fg_color='#1A1A1A',
                                corner_radius=0)
        self.nav.pack(fill=tk.X, side=tk.TOP)
        self.nav.pack_propagate(False)

        self._btn_file = ctk.CTkButton(self.nav, text='文件',
                                       fg_color='transparent', hover_color='#333333',
                                       font=ctk.CTkFont(family=FONT, size=12),
                                       height=32, width=60, corner_radius=0,
                                       command=self._toggle_file_menu)
        self._btn_file.pack(side=tk.LEFT, padx=(2, 0))

        self._btn_tool = ctk.CTkButton(self.nav, text='工具',
                                       fg_color='transparent', hover_color='#333333',
                                       font=ctk.CTkFont(family=FONT, size=12),
                                       height=32, width=60, corner_radius=0,
                                       command=self._toggle_tool_menu)
        # Hidden until a map is loaded
        self._btn_tool.pack_forget()

        self.root.bind('<Control-o>', lambda e: self.open_file())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        self.root.bind('<ButtonPress-1>', self._on_root_click)

        # ── Canvas ──────────────────────────────────────────────
        self.canvas_widget = FlowchartCanvas(self.root)

        self.root.mainloop()

    # ── menu toggles ──────────────────────────────────────────

    def _toggle_file_menu(self):
        if self._active_dropdown:
            self._active_dropdown.destroy()
            self._active_dropdown = None
            return

        items = [
            ('打开 .map 文件...  Ctrl+O', self.open_file),
            ('---', None),
            ('退出  Ctrl+Q', self.root.quit),
        ]
        self._show_dropdown(self._btn_file, items)

    def _toggle_tool_menu(self):
        if self._active_dropdown:
            self._active_dropdown.destroy()
            self._active_dropdown = None
            return

        items = [
            ('孤岛触发验证', self.show_island_triggers),
        ]
        self._show_dropdown(self._btn_tool, items)

    def _show_dropdown(self, anchor_btn, items):
        if self._active_dropdown:
            self._active_dropdown.destroy()

        d = Dropdown(self.root, items, lambda: self._close_dropdown(d))
        x = anchor_btn.winfo_rootx() - self.root.winfo_rootx()
        y = anchor_btn.winfo_rooty() - self.root.winfo_rooty() + 32
        d.place(x=x, y=y)

        self._active_dropdown = d
        d.lift()

    def _close_dropdown(self, d):
        d.destroy()
        self._active_dropdown = None

    def _on_root_click(self, event):
        if self._active_dropdown:
            widget = self.root.winfo_containing(event.x_root, event.y_root)
            if not self._is_dropdown_child(widget):
                self._active_dropdown.destroy()
                self._active_dropdown = None

    def _is_dropdown_child(self, widget) -> bool:
        if widget is None:
            return False
        if widget == self._active_dropdown or widget == self._btn_file or widget == self._btn_tool:
            return True
        if widget.master:
            return self._is_dropdown_child(widget.master)
        return False

    # ── file operations ────────────────────────────────────────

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

            self._btn_tool.pack(side=tk.LEFT)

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
        win.configure(fg_color='#1E1E1E')
        win.transient(self.root)
        win.after(10, lambda: win.lift())

        # Header
        header = ctk.CTkFrame(win, fg_color='transparent', height=40)
        header.pack(fill=tk.X, padx=16, pady=(12, 4))
        ctk.CTkLabel(header, text=f"孤岛触发验证",
                     font=ctk.CTkFont(family=FONT, size=15, weight='bold'),
                     text_color='#E0E0E0').pack(side=tk.LEFT)
        ctk.CTkLabel(header, text=f"{len(islands)} 个",
                     font=ctk.CTkFont(family=FONT, size=13),
                     text_color='#4CAF50').pack(side=tk.LEFT, padx=8)

        # Subtitle
        ctk.CTkLabel(win, text="以下触发处于关闭状态且全程未被激活",
                     font=ctk.CTkFont(family=FONT, size=11),
                     text_color='#888888').pack(anchor=tk.W, padx=16, pady=(0, 8))

        # List
        textbox = ctk.CTkTextbox(win, font=ctk.CTkFont(family=FONT, size=12),
                                 wrap="none", fg_color='#252525',
                                 border_width=1, border_color='#3A3A3A',
                                 corner_radius=6)
        textbox.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 10))

        textbox.configure(state="normal")
        if islands:
            for trig_id, name in islands:
                textbox.insert(tk.END, f"  {trig_id}    {name}\n")
        else:
            textbox.insert(tk.END, "  (无)")
            textbox.configure(text_color="#888888")
        textbox.configure(state="disabled")

        # Close button — tech style
        btn_frame = ctk.CTkFrame(win, fg_color='transparent')
        btn_frame.pack(fill=tk.X, padx=16, pady=(0, 14))
        ctk.CTkButton(btn_frame, text='关闭', command=win.destroy,
                      width=90, height=34,
                      fg_color='#2A2A2A', hover_color='#3A3A3A',
                      border_color='#4CAF50', border_width=1,
                      text_color='#4CAF50',
                      font=ctk.CTkFont(family=FONT, size=12),
                      corner_radius=6).pack(side=tk.RIGHT)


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
