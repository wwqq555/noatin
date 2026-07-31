# -*- coding: utf-8 -*-
"""
图形化界面模块
基于tkinter的作文批改系统可视化界面
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading

from config import ConfigManager
from grader import EssayGrader
import storage


# ─── 配色方案 ───
C = {
    "primary":   "#2563EB",
    "primary_bg":"#EFF6FF",
    "secondary": "#059669",
    "secondary_bg":"#ECFDF5",
    "warning":   "#D97706",
    "warning_bg":"#FFFBEB",
    "danger":    "#DC2626",
    "danger_bg": "#FEF2F2",
    "purple":    "#7C3AED",
    "purple_bg": "#F5F3FF",
    "bg":        "#F1F5F9",
    "card":      "#FFFFFF",
    "text":      "#1E293B",
    "text_sec":  "#64748B",
    "border":    "#E2E8F0",
    "radius":    8,
}


class EssayGraderGUI:
    """作文批改系统图形界面"""

    def __init__(self, config):
        self.config = config
        self.grading = False

        self.window = tk.Tk()
        self.window.title("初中语文AI作文批改系统")
        self.window.geometry("960x720")
        self.window.minsize(840, 620)
        self.window.configure(bg=C["bg"])

        self.font_family = "微软雅黑"

        self._setup_style()
        self._build_ui()

        if not config.is_ready():
            self.notebook.select(2)

    # ─────────── 主题样式 ───────────

    def _setup_style(self):
        """配置ttk全局样式"""
        style = ttk.Style()
        available = style.theme_names()
        for t in ("vista", "xpnative", "winnative", "clam"):
            if t in available:
                style.theme_use(t)
                break

        style.configure("TFrame", background=C["bg"])
        style.configure("TLabel", background=C["bg"], foreground=C["text"])
        style.configure("TLabelframe", background=C["bg"], relief="solid", bordercolor=C["border"])
        style.configure("TLabelframe.Label", background=C["bg"], foreground=C["text"],
                        font=(self.font_family, 10, "bold"))
        style.configure("TNotebook", background=C["bg"], bordercolor=C["border"])
        style.configure("TNotebook.Tab", padding=(18, 6), font=(self.font_family, 10))
        style.map("TNotebook.Tab", background=[("selected", C["primary_bg"])])

        style.configure("Accent.TButton", font=(self.font_family, 10, "bold"),
                        foreground="white", background=C["primary"],
                        padding=(16, 6))
        style.map("Accent.TButton",
                  background=[("active", "#1D4ED8"), ("disabled", "#94A3B8")])

        style.configure("Card.TLabelframe", background=C["card"], relief="solid",
                        bordercolor=C["border"])
        style.configure("Card.TLabelframe.Label", background=C["card"],
                        foreground=C["text"], font=(self.font_family, 10, "bold"))

        style.configure("Primary.Horizontal.TProgressbar", background=C["primary"],
                        troughcolor=C["border"], thickness=16)

    # ─────────── 界面构建 ───────────

    def _build_ui(self):
        """构建整体界面"""
        self._build_header()

        self.notebook = ttk.Notebook(self.window, style="TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self._build_grade_tab()
        self._build_history_tab()
        self._build_settings_tab()

    def _build_header(self):
        """顶部横幅"""
        hdr = tk.Frame(self.window, bg=C["primary"], height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="  🎯  初中语文  AI  作文批改系统",
                 font=(self.font_family, 17, "bold"),
                 bg=C["primary"], fg="white", anchor="w").pack(side="left", padx=20)

        status = "已配置" if self.config.is_ready() else "未配置密钥"
        fg_status = "#BBF7D0" if self.config.is_ready() else "#FECACA"
        tk.Label(hdr, text=status, font=(self.font_family, 9),
                 bg=C["primary"], fg=fg_status, anchor="e").pack(side="right", padx=20)

    # ─────────── Tab 1: 批改作文 ───────────

    def _build_grade_tab(self):
        """构建批改作文标签页"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="  ✏️  批改作文  ")

        # 输入卡片
        card = ttk.LabelFrame(tab, text="作文输入", style="Card.TLabelframe", padding=14)
        card.pack(fill="x", padx=10, pady=(10, 6))

        ttk.Label(card, text="标题", font=(self.font_family, 10, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self.title_entry = ttk.Entry(card, font=(self.font_family, 11))
        self.title_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text="正文", font=(self.font_family, 10, "bold")).grid(
            row=2, column=0, sticky="w", pady=(0, 4))
        self.content_text = scrolledtext.ScrolledText(
            card, height=7, font=(self.font_family, 11), wrap="word",
            relief="solid", borderwidth=1, padx=6, pady=6)
        self.content_text.grid(row=3, column=0, columnspan=2, sticky="ew")

        # 操作栏
        ops = tk.Frame(tab, bg=C["bg"])
        ops.pack(fill="x", padx=12, pady=(6, 4))

        self.grade_btn = tk.Button(ops, text="🚀  开始批改",
                                   font=(self.font_family, 11, "bold"),
                                   bg=C["primary"], fg="white", relief="flat",
                                   padx=20, pady=6, cursor="hand2",
                                   activebackground="#1D4ED8", activeforeground="white",
                                   command=self._start_grading)
        self.grade_btn.pack(side="left")

        self.status_label = tk.Label(ops, text="", font=(self.font_family, 9),
                                     bg=C["bg"], fg=C["text_sec"])
        self.status_label.pack(side="left", padx=14)

        # 结果卡片（可滚动）
        result_card = ttk.LabelFrame(tab, text="批改结果", style="Card.TLabelframe", padding=10)
        result_card.pack(fill="both", expand=True, padx=10, pady=(4, 10))

        canvas = tk.Canvas(result_card, highlightthickness=0, bg=C["card"])
        scrollbar = ttk.Scrollbar(result_card, orient="vertical", command=canvas.yview)
        self.result_inner = ttk.Frame(canvas, style="TFrame")

        self.result_inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.result_inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 鼠标滚轮支持
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self._show_placeholder()

    def _show_placeholder(self):
        for w in self.result_inner.winfo_children():
            w.destroy()
        lbl = tk.Label(self.result_inner,
                       text="📝 完成批改后，结果将在这里展示",
                       font=(self.font_family, 12), bg=C["card"], fg=C["text_sec"])
        lbl.pack(pady=50)

    def _start_grading(self):
        if self.grading:
            return

        title = self.title_entry.get().strip()
        content = self.content_text.get("1.0", "end-1c").strip()

        if not title:
            messagebox.showwarning("提示", "请输入作文标题")
            return
        if not content:
            messagebox.showwarning("提示", "请输入作文正文")
            return
        if not self.config.is_ready():
            messagebox.showwarning("提示", "请先在系统设置中配置API密钥")
            self.notebook.select(2)
            return

        self.grading = True
        self.grade_btn.config(state="disabled", bg="#94A3B8", text="⏳  批改中...")
        self.status_label.config(text="正在批改...")

        for w in self.result_inner.winfo_children():
            w.destroy()
        tk.Label(self.result_inner, text="⏳  AI老师正在批改中，请稍候...",
                 font=(self.font_family, 12), bg=C["card"], fg=C["text_sec"]).pack(pady=50)

        def task():
            grader = EssayGrader(
                api_key=self.config.config["api_key"],
                base_url=self.config.config["base_url"],
                model=self.config.config["model"]
            )
            result = grader.grade(title, content)
            self.window.after(0, self._display_result, title, content, result)

        threading.Thread(target=task, daemon=True).start()
        self._animate()

    def _animate(self, frame=0):
        if not self.grading:
            return
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        hints = ["AI老师正在审题", "AI老师正在分析结构", "AI老师正在评估语言",
                 "AI老师正在创意点评", "AI老师正在撰写评语"]
        self.status_label.config(text=f"{frames[frame % 10]} {hints[(frame // 8) % 5]}...")
        self.window.after(120, self._animate, frame + 1)

    def _display_result(self, title, content, result):
        self.grading = False
        self.grade_btn.config(state="normal", bg=C["primary"], text="🚀  开始批改")
        self.status_label.config(text="批改完成  ✅")

        for w in self.result_inner.winfo_children():
            w.destroy()

        if "error" in result:
            tk.Label(self.result_inner, text=f"❌  批改失败：{result['error']}",
                     font=(self.font_family, 11), bg=C["card"], fg=C["danger"]).pack(pady=20)
            return

        try:
            storage.save_record(title, content, result)
        except Exception:
            pass

        total = result["total_score"]
        dims = result["dimensions"]

        if total >= 90:
            level, color, bg_c = "优秀", C["secondary"], C["secondary_bg"]
        elif total >= 80:
            level, color, bg_c = "良好", C["primary"], C["primary_bg"]
        elif total >= 70:
            level, color, bg_c = "中等", C["warning"], C["warning_bg"]
        elif total >= 60:
            level, color, bg_c = "及格", C["text_sec"], "#F8FAFC"
        else:
            level, color, bg_c = "不及格", C["danger"], C["danger_bg"]

        # ── 总分卡片 ──
        score_frame = tk.Frame(self.result_inner, bg=bg_c, highlightbackground=color,
                               highlightthickness=2, padx=16, pady=12)
        score_frame.pack(fill="x", pady=(0, 8))
        tk.Label(score_frame,
                 text=f"综合评分：{total} 分（{level}）",
                 font=(self.font_family, 18, "bold"),
                 bg=bg_c, fg=color).pack()

        # ── 维度评分 ──
        df = ttk.LabelFrame(self.result_inner, text="维度评分",
                            style="Card.TLabelframe", padding=12)
        df.pack(fill="x", pady=6)
        for name, score in dims.items():
            row = ttk.Frame(df)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=f"{name}：", width=6,
                      font=(self.font_family, 10)).pack(side="left")
            bar = ttk.Progressbar(row, length=260, value=score, maximum=25,
                                  style="Primary.Horizontal.TProgressbar")
            bar.pack(side="left", padx=6)
            ttk.Label(row, text=f"{score}/25",
                      font=(self.font_family, 9, "bold")).pack(side="left")

        # ── ⚡ 优势 · 不足 ──
        row2 = ttk.Frame(self.result_inner)
        row2.pack(fill="x", pady=6)

        strengths = result.get("strengths", [])
        weaknesses = result.get("weaknesses", [])

        # 左侧优势
        if strengths:
            left = tk.Frame(row2, bg=C["secondary_bg"], highlightbackground=C["secondary"],
                            highlightthickness=1, padx=10, pady=8)
            left.pack(side="left", fill="both", expand=True, padx=(0, 4))
            tk.Label(left, text="✅  优点", font=(self.font_family, 10, "bold"),
                     bg=C["secondary_bg"], fg=C["secondary"]).pack(anchor="w")
            for s in strengths[:3]:
                tk.Label(left, text=f"  {s}", font=(self.font_family, 10),
                         bg=C["secondary_bg"], fg=C["text"], anchor="w").pack(
                             anchor="w", pady=1)

        # 右侧不足
        if weaknesses:
            right = tk.Frame(row2, bg=C["danger_bg"], highlightbackground=C["danger"],
                             highlightthickness=1, padx=10, pady=8)
            right.pack(side="right", fill="both", expand=True, padx=(4, 0))
            tk.Label(right, text="❌  不足", font=(self.font_family, 10, "bold"),
                     bg=C["danger_bg"], fg=C["danger"]).pack(anchor="w")
            for w in weaknesses[:3]:
                tk.Label(right, text=f"  {w}", font=(self.font_family, 10),
                         bg=C["danger_bg"], fg=C["text"], anchor="w").pack(
                             anchor="w", pady=1)

        # ── 改进建议 ──
        suggestions = result.get("suggestions", "")
        if suggestions:
            sug = tk.Frame(self.result_inner, bg=C["warning_bg"],
                           highlightbackground=C["warning"], highlightthickness=1,
                           padx=12, pady=8)
            sug.pack(fill="x", pady=6)
            tk.Label(sug, text="💡  改进建议",
                     font=(self.font_family, 10, "bold"),
                     bg=C["warning_bg"], fg=C["warning"]).pack(anchor="w")
            tk.Label(sug, text=f"  {suggestions}", font=(self.font_family, 10),
                     bg=C["warning_bg"], fg=C["text"],
                     wraplength=700, justify="left").pack(anchor="w")

        # ── 润色示范 ──
        polished = result.get("polished", "")
        if polished:
            pol = tk.Frame(self.result_inner, bg=C["purple_bg"],
                           highlightbackground=C["purple"], highlightthickness=1,
                           padx=12, pady=8)
            pol.pack(fill="x", pady=6)
            tk.Label(pol, text="✨  润色示范",
                     font=(self.font_family, 10, "bold"),
                     bg=C["purple_bg"], fg=C["purple"]).pack(anchor="w")
            tk.Label(pol, text=f"  {polished}", font=(self.font_family, 10),
                     bg=C["purple_bg"], fg=C["text"],
                     wraplength=700, justify="left").pack(anchor="w")

    # ─────────── Tab 2: 历史记录 ───────────

    def _build_history_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="  📚  历史记录  ")

        card = ttk.LabelFrame(tab, text="批改记录", style="Card.TLabelframe", padding=10)
        card.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("id", "title", "score", "time")
        self.tree = ttk.Treeview(card, columns=columns, show="headings", height=12,
                                 selectmode="browse")
        self.tree.heading("id", text="编号")
        self.tree.heading("title", text="标题")
        self.tree.heading("score", text="分数")
        self.tree.heading("time", text="批改时间")
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("title", width=250)
        self.tree.column("score", width=60, anchor="center")
        self.tree.column("time", width=170)

        scroll = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self._view_history_detail())

        ops = tk.Frame(tab, bg=C["bg"])
        ops.pack(fill="x", padx=12, pady=(0, 8))
        for txt, cmd in [("🔄  刷新", self._refresh_history),
                         ("👁  查看详情", self._view_history_detail),
                         ("🗑  删除选中", self._delete_history),
                         ("⚠️  清空全部", self._clear_history)]:
            btn = tk.Button(ops, text=txt, font=(self.font_family, 9),
                            bg=C["card"], fg=C["text"], relief="solid", bd=1,
                            padx=10, cursor="hand2",
                            activebackground=C["primary_bg"], command=cmd)
            btn.pack(side="left", padx=4)

        self._refresh_history()

    def _refresh_history(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in storage.get_all_records():
            self.tree.insert("", "end", values=(r["id"], r["title"], r["score"], r["timestamp"]))

    def _view_history_detail(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选择一条记录")
            return
        item = self.tree.item(sel[0])
        record = storage.get_record_by_id(item["values"][0])
        if not record:
            messagebox.showerror("错误", "记录不存在")
            return

        win = tk.Toplevel(self.window)
        win.title(f"批改详情 - {record['title']}")
        win.geometry("620x540")
        win.configure(bg=C["bg"])

        text = scrolledtext.ScrolledText(win, font=(self.font_family, 10), wrap="word",
                                         relief="solid", bd=1, padx=10, pady=10)
        text.pack(fill="both", expand=True, padx=12, pady=12)

        result = record["result"]
        text.insert("end", f"标题：{record['title']}\n")
        text.insert("end", f"时间：{record['timestamp']}\n")
        text.insert("end", "─" * 50 + "\n\n")
        if "error" in result:
            text.insert("end", f"错误：{result['error']}\n")
        else:
            text.insert("end", f"综合评分：{result['total_score']}分\n\n")
            text.insert("end", "维度评分：\n")
            for k, v in result["dimensions"].items():
                text.insert("end", f"  {k}：{v}/25\n")
            text.insert("end", "\n优点：\n")
            for s in result.get("strengths", []):
                text.insert("end", f"  {s}\n")
            text.insert("end", "\n不足：\n")
            for w in result.get("weaknesses", []):
                text.insert("end", f"  {w}\n")
            text.insert("end", f"\n改进建议：\n  {result.get('suggestions', '')}\n")
            text.insert("end", f"\n润色示范：\n  {result.get('polished', '')}\n")
        text.config(state="disabled")

    def _delete_history(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选择一条记录")
            return
        if messagebox.askyesno("确认", "确定删除该记录？"):
            item = self.tree.item(sel[0])
            storage.delete_record(item["values"][0])
            self._refresh_history()

    def _clear_history(self):
        if messagebox.askyesno("确认", "确定清空全部记录？"):
            storage.clear_all()
            self._refresh_history()

    # ─────────── Tab 3: 系统设置 ───────────

    def _build_settings_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="  🔧  系统设置  ")

        card = ttk.LabelFrame(tab, text="API配置", style="Card.TLabelframe", padding=16)
        card.pack(fill="x", padx=16, pady=(16, 8))

        # 状态
        sf = tk.Frame(card, bg=C["card"])
        sf.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        tk.Label(sf, text="API状态：", font=(self.font_family, 10),
                 bg=C["card"], fg=C["text"]).pack(side="left")
        st = "已配置" if self.config.is_ready() else "未配置"
        sc = C["secondary"] if self.config.is_ready() else C["danger"]
        self.setting_status_label = tk.Label(sf, text=st,
                                             font=(self.font_family, 10, "bold"),
                                             bg=C["card"], fg=sc)
        self.setting_status_label.pack(side="left", padx=6)

        # 密钥
        tk.Label(card, text="API密钥", font=(self.font_family, 10, "bold"),
                 bg=C["card"], fg=C["text"]).grid(row=1, column=0, sticky="w", pady=(6, 2))
        self.key_entry = tk.Entry(card, width=50, font=(self.font_family, 10),
                                  relief="solid", bd=1, show="*", bg="#FAFAFA")
        self.key_entry.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.key_entry.insert(0, self.config.config.get("api_key", ""))
        card.columnconfigure(1, weight=1)

        # 地址
        tk.Label(card, text="API地址", font=(self.font_family, 10, "bold"),
                 bg=C["card"], fg=C["text"]).grid(row=3, column=0, sticky="w", pady=(6, 2))
        self.url_entry = tk.Entry(card, width=50, font=(self.font_family, 10),
                                  relief="solid", bd=1, bg="#FAFAFA")
        self.url_entry.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.url_entry.insert(0, self.config.config.get("base_url", ""))

        # 模型
        tk.Label(card, text="模型名称", font=(self.font_family, 10, "bold"),
                 bg=C["card"], fg=C["text"]).grid(row=5, column=0, sticky="w", pady=(6, 2))
        self.model_entry = tk.Entry(card, width=50, font=(self.font_family, 10),
                                    relief="solid", bd=1, bg="#FAFAFA")
        self.model_entry.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.model_entry.insert(0, self.config.config.get("model", ""))

        # 保存
        save_btn = tk.Button(card, text="💾  保存设置",
                             font=(self.font_family, 10, "bold"),
                             bg=C["primary"], fg="white", relief="flat",
                             padx=20, pady=5, cursor="hand2",
                             activebackground="#1D4ED8", activeforeground="white",
                             command=self._save_settings)
        save_btn.grid(row=7, column=0, columnspan=2, pady=12)

        # 注册指引卡片
        guide_card = ttk.LabelFrame(tab, text="注册指引", style="Card.TLabelframe", padding=12)
        guide_card.pack(fill="x", padx=16, pady=(4, 16))

        guide_text = (
            "1. DeepSeek（推荐）：https://platform.deepseek.com\n"
            "2. 阿里通义千问：https://dashscope.aliyun.com\n"
            "3. 百度文心一言：https://yiyan.baidu.com\n\n"
            "注册后可领取免费额度，创建API密钥后填写到上方配置中。"
        )
        tk.Label(guide_card, text=guide_text, font=(self.font_family, 9),
                 bg=C["card"], fg=C["text_sec"],
                 wraplength=650, justify="left").pack(anchor="w")

    def _save_settings(self):
        key = self.key_entry.get().strip()
        url = self.url_entry.get().strip()
        model = self.model_entry.get().strip()

        if key:
            self.config.update("api_key", key)
        if url:
            self.config.update("base_url", url)
        if model:
            self.config.update("model", model)

        if self.config.is_ready():
            self.setting_status_label.config(text="已配置", fg=C["secondary"])
        else:
            self.setting_status_label.config(text="未配置", fg=C["danger"])

        messagebox.showinfo("成功", "设置已保存")

    # ─────────────── 启动 ───────────────

    def run(self):
        self.window.mainloop()
