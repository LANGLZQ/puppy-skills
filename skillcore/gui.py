"""tkinter GUI：左列表搜索/分类，右编辑，收藏/使用统计。"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from .core import SkillLibrary, Skill, CATEGORIES

def run_gui(lib=None):
    lib = lib or SkillLibrary(); lib.seed_builtins()
    root = tk.Tk(); root.title("小狗技能库"); root.geometry("1120x620")
    dark = {"on": False}
    top = ttk.Frame(root); top.pack(fill="x", padx=8, pady=6)
    q = tk.StringVar(); cat = tk.StringVar(value="全部")
    ttk.Entry(top, textvariable=q, width=22).pack(side="left")
    ttk.Combobox(top, textvariable=cat, values=["全部"] + CATEGORIES, width=10, state="readonly").pack(side="left", padx=4)
    status = tk.StringVar(value="")
    body = ttk.Frame(root); body.pack(fill="both", expand=True, padx=8)
    lst = tk.Listbox(body, width=34); lst.pack(side="left", fill="y")
    right = ttk.Frame(body); right.pack(side="left", fill="both", expand=True, padx=8)
    fields = {}
    for label, key in [("名称(小写-连字符)", "name"), ("描述(做什么+何时用)", "description"),
                       ("分类", "category"), ("标签(逗号分隔)", "tags"), ("版本", "version")]:
        row = ttk.Frame(right); row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=20).pack(side="left")
        v = tk.StringVar(); fields[key] = v
        if key == "category":
            ttk.Combobox(row, textvariable=v, values=CATEGORIES, state="readonly").pack(side="left", fill="x", expand=True)
        else:
            ttk.Entry(row, textvariable=v).pack(side="left", fill="x", expand=True)
    txt = tk.Text(right, height=18, wrap="word"); txt.pack(fill="both", expand=True, pady=4)
    names = []

    def refresh(*_):
        lst.delete(0, "end"); names.clear()
        for s in lib.search(q.get(), None if cat.get() == "全部" else cat.get()):
            names.append(s.name)
            lst.insert("end", f"{'★' if s.favorite else ' '} {s.name} [{s.category}]")
        st = lib.stats(); status.set(f"共 {st['total']} 个技能 · 收藏 {st['favorites']} · 累计使用 {st['total_uses']} 次")
    def show(_=None):
        if not lst.curselection(): return
        s = lib.get(names[lst.curselection()[0]])
        fields["name"].set(s.name); fields["description"].set(s.description)
        fields["category"].set(s.category); fields["tags"].set(", ".join(s.tags)); fields["version"].set(s.version)
        txt.delete("1.0", "end"); txt.insert("1.0", s.body)
    def save():
        try:
            lib.save(Skill(fields["name"].get().strip(), fields["description"].get().strip(),
                           fields["category"].get() or "其他",
                           [t.strip() for t in fields["tags"].get().split(",") if t.strip()],
                           fields["version"].get().strip() or "1.0.0", txt.get("1.0", "end")))
            refresh(); messagebox.showinfo("小狗技能库", "已保存（旧版已进历史记录）")
        except Exception as e: messagebox.showerror("保存失败", str(e))
    def new():
        for v in fields.values(): v.set("")
        fields["category"].set("其他"); fields["version"].set("1.0.0"); txt.delete("1.0", "end")
    def act(fn):
        if not lst.curselection(): return
        try: fn(names[lst.curselection()[0]]); refresh()
        except Exception as e: messagebox.showerror("失败", str(e))
    def copy_use(name):
        s = lib.use(name); root.clipboard_clear(); root.clipboard_append(s.to_skill_md())
        messagebox.showinfo("已复制", f"{name} 已复制到剪贴板，粘贴给 AI 即可用（第 {s.uses} 次）")
    def imp():
        p = filedialog.askopenfilename(filetypes=[("技能包", "*.zip")]) or filedialog.askdirectory()
        if p:
            try: messagebox.showinfo("导入", "已导入：" + ", ".join(lib.import_path(p, overwrite=True))); refresh()
            except Exception as e: messagebox.showerror("导入失败", str(e))
    def exp():
        if not lst.curselection(): return
        d = filedialog.askdirectory()
        if d: messagebox.showinfo("导出", f"已导出 {lib.export_zip(names[lst.curselection()[0]], d)}")
    def toggle_dark():
        dark["on"] = not dark["on"]
        bg, fg = ("#222222", "#eeeeee") if dark["on"] else ("white", "black")
        for w in (lst, txt): w.configure(bg=bg, fg=fg, insertbackground=fg)
    for label, fn in [("搜索", refresh), ("新建", new), ("保存", save),
                      ("★收藏", lambda: act(lib.toggle_favorite)), ("复制使用", lambda: act(copy_use)),
                      ("导入", imp), ("导出zip", exp),
                      ("删除", lambda: act(lambda n: messagebox.askyesno("删除", f"删 {n}？") and lib.delete(n))),
                      ("深/浅色", toggle_dark)]:
        ttk.Button(top, text=label, command=fn).pack(side="left", padx=2)
    q.trace_add("write", refresh); cat.trace_add("write", refresh)
    lst.bind("<<ListboxSelect>>", show)
    ttk.Label(root, textvariable=status).pack(fill="x", padx=8, pady=4)
    refresh()
    if names: lst.selection_set(0); show()
    root.mainloop(); return 0
