"""tkinter GUI：分组工具栏（浏览/技能/技能包/触发词测试），深浅一致。"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from .core import SkillLibrary, Skill, CATEGORIES, BUILTIN_TEMPLATES, validate_package

def run_gui(lib=None, smoke=False):
    lib = lib or SkillLibrary(); lib.seed_builtins()
    root = tk.Tk(); root.title("小狗技能库 v1.3.0"); root.geometry("1180x680")
    dark = {"on": False}
    themed = []  # 随深浅色切换的文本控件

    def group(parent, title):
        f = ttk.LabelFrame(parent, text=title)
        f.pack(side="left", padx=4, pady=4, fill="y")
        return f

    bar = ttk.Frame(root); bar.pack(fill="x", padx=8, pady=4)
    # 浏览组
    g1 = group(bar, "浏览")
    q = tk.StringVar(); cat = tk.StringVar(value="全部")
    ttk.Entry(g1, textvariable=q, width=18).pack(side="left", padx=2, pady=4)
    ttk.Combobox(g1, textvariable=cat, values=["全部"] + CATEGORIES, width=9,
                 state="readonly").pack(side="left", padx=2)
    status = tk.StringVar(value="")
    body = ttk.Frame(root); body.pack(fill="both", expand=True, padx=8)
    lst = tk.Listbox(body, width=34); lst.pack(side="left", fill="y"); themed.append(lst)
    right = ttk.Frame(body); right.pack(side="left", fill="both", expand=True, padx=8)
    fields = {}
    for label, key in [("名称(小写-连字符)", "name"), ("描述(做什么+何时用)", "description"),
                       ("分类", "category"), ("标签(逗号分隔)", "tags"),
                       ("触发词(逗号分隔)", "triggers"), ("版本", "version")]:
        row = ttk.Frame(right); row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=20).pack(side="left")
        v = tk.StringVar(); fields[key] = v
        if key == "category":
            ttk.Combobox(row, textvariable=v, values=CATEGORIES, state="readonly").pack(side="left", fill="x", expand=True)
        else:
            ttk.Entry(row, textvariable=v).pack(side="left", fill="x", expand=True)
    txt = tk.Text(right, height=18, wrap="word"); txt.pack(fill="both", expand=True, pady=4)
    themed.append(txt)
    names = []

    def refresh(*_):
        lst.delete(0, "end"); names.clear()
        for s in lib.search(q.get(), None if cat.get() == "全部" else cat.get()):
            names.append(s.name)
            lst.insert("end", f"{'★' if s.favorite else ' '} {s.name} [{s.category}] v{s.version}")
        st = lib.stats()
        status.set(f"共 {st['total']} 个技能 · 收藏 {st['favorites']} · 累计使用 {st['total_uses']} 次")
    def selected():
        return names[lst.curselection()[0]] if lst.curselection() else None
    def show(_=None):
        n = selected()
        if not n: return
        s = lib.get(n)
        fields["name"].set(s.name); fields["description"].set(s.description)
        fields["category"].set(s.category); fields["tags"].set(", ".join(s.tags))
        fields["triggers"].set(", ".join(s.triggers)); fields["version"].set(s.version)
        txt.delete("1.0", "end"); txt.insert("1.0", s.body)
    def save():
        try:
            lib.save(Skill(fields["name"].get().strip(), fields["description"].get().strip(),
                           fields["category"].get() or "其他",
                           [t.strip() for t in fields["tags"].get().split(",") if t.strip()],
                           fields["version"].get().strip() or "1.0.0", txt.get("1.0", "end"),
                           triggers=[t.strip() for t in fields["triggers"].get().split(",") if t.strip()]))
            refresh(); messagebox.showinfo("小狗技能库", "已保存（旧版已进历史记录）")
        except Exception as e: messagebox.showerror("保存失败", str(e))
    def new():
        for v in fields.values(): v.set("")
        fields["category"].set("其他"); fields["version"].set("1.0.0"); txt.delete("1.0", "end")
    def act(fn):
        n = selected()
        if not n: return
        try: fn(n); refresh()
        except Exception as e: messagebox.showerror("失败", str(e))
    def copy_use(name):
        s = lib.use(name); root.clipboard_clear(); root.clipboard_append(s.to_skill_md())
        messagebox.showinfo("已复制", f"{name} 已复制到剪贴板，粘贴给 AI 即可用（第 {s.uses} 次）")
    def show_text(title, content):
        win = tk.Toplevel(root); win.title(title); win.geometry("720x480")
        t = tk.Text(win, wrap="word"); t.pack(fill="both", expand=True)
        t.insert("1.0", content); t.configure(state="disabled")
        bg, fg = ("#222222", "#eeeeee") if dark["on"] else ("white", "black")
        t.configure(bg=bg, fg=fg)
        ttk.Button(win, text="关闭", command=win.destroy).pack(pady=4)
    def pick_package():
        return filedialog.askopenfilename(filetypes=[("技能包", "*.zip")]) or filedialog.askdirectory()
    def validate_pkg():
        p = pick_package()
        if not p: return
        issues = validate_package(p)
        errors = sum(i.level == "error" for i in issues)
        show_text("技能包校验", "\n".join(str(i) for i in issues) or "无问题，格式合格"
                  + f"\n\n{errors} 个错误，{len(issues)-errors} 个警告")
    def install_pkg():
        p = pick_package()
        if not p: return
        try:
            hints = "\n".join(o["hint"] for o in lib.check_update(p))
            if not messagebox.askyesno("安装技能包", hints + "\n\n确认安装？重名将覆盖（旧版自动备份可回滚）"):
                return
            out = lib.install_package(p, overwrite=True)
            refresh()
            show_text("安装结果", "\n".join(
                f"{o['name']}: {o['action']} v{o['to_version']}" for o in out))
        except Exception as e: messagebox.showerror("安装失败", str(e))
    def installed():
        lines = [f"{o['name']}  v{o['version']}  [{o['category']}]  来源:{o['source']}"
                 + (f"  上一版:v{o['previous_version']}" if o["previous_version"] else "")
                 + ("  可回滚" if o["can_rollback"] else "")
                 for o in lib.installed_list()]
        show_text("已装技能", "\n".join(lines) or "（无）")
    def uninstall_pkg(name):
        if messagebox.askyesno("卸载", f"确认卸载 {name}？备份与历史保留。"):
            lib.uninstall(name, confirm=True)
    def rollback_pkg(name):
        out = lib.rollback(name)
        messagebox.showinfo("回滚", f"{name} 已回滚 v{out['from_version']} → v{out['to_version']}")
        show()
    def templates():
        lines = [f"{t['name']}  [{t['category']}]  {'已装' if lib.exists(t['name']) else '未装'}  {t['description']}"
                 for t in BUILTIN_TEMPLATES]
        if messagebox.askyesno("模板库（自写）", "\n".join(lines) + "\n\n安装全部未装模板？"):
            out = lib.install_builtin_templates()
            refresh()
            messagebox.showinfo("模板库", f"已安装 {len(out['installed'])} 个，跳过已装 {len(out['skipped'])} 个")
    def imp():
        p = pick_package()
        if p:
            try: messagebox.showinfo("导入", "已导入：" + ", ".join(lib.import_path(p, overwrite=True))); refresh()
            except Exception as e: messagebox.showerror("导入失败", str(e))
    def exp():
        n = selected()
        if not n: return
        d = filedialog.askdirectory()
        if d: messagebox.showinfo("导出", f"已导出 {lib.export_zip(n, d)}")
    def toggle_dark():
        dark["on"] = not dark["on"]
        bg, fg = ("#222222", "#eeeeee") if dark["on"] else ("white", "black")
        for w in themed: w.configure(bg=bg, fg=fg, insertbackground=fg)

    # 技能组
    g2 = group(bar, "技能")
    for label, fn in [("新建", new), ("保存", save),
                      ("★收藏", lambda: act(lib.toggle_favorite)),
                      ("复制使用", lambda: act(copy_use)),
                      ("删除", lambda: act(lambda n: messagebox.askyesno("删除", f"删 {n}？") and lib.delete(n)))]:
        ttk.Button(g2, text=label, command=fn).pack(side="left", padx=2, pady=4)
    # 技能包组
    g3 = group(bar, "技能包")
    for label, fn in [("校验", validate_pkg), ("安装", install_pkg), ("已装列表", installed),
                      ("卸载", lambda: act(uninstall_pkg)), ("回滚", lambda: act(rollback_pkg)),
                      ("模板库", templates), ("导入", imp), ("导出zip", exp)]:
        ttk.Button(g3, text=label, command=fn).pack(side="left", padx=2, pady=4)
    ttk.Button(bar, text="深/浅色", command=toggle_dark).pack(side="left", padx=4)
    # 触发词测试组（底部）
    g4 = ttk.LabelFrame(root, text="触发词测试：输入一句用户话术，看命中哪些技能")
    g4.pack(fill="x", padx=8, pady=4)
    utterance = tk.StringVar()
    ttk.Entry(g4, textvariable=utterance).pack(side="left", fill="x", expand=True, padx=4, pady=4)
    def trigger_test():
        hits = lib.trigger_test(utterance.get())
        if not hits:
            show_text("触发词测试", "未命中任何技能（可给技能补触发词）"); return
        show_text("触发词测试", "\n".join(
            f"{h['name']}  分数{h['score']} {h['level']}  "
            f"触发词:{','.join(h['matched_triggers']) or '-'}  "
            f"标签:{','.join(h['matched_tags']) or '-'}  "
            f"关键词:{','.join(h['matched_keywords']) or '-'}" for h in hits))
    ttk.Button(g4, text="测试命中", command=trigger_test).pack(side="left", padx=4)
    def audit():
        out = lib.audit_library()
        lines = [f"审计 {out['skills']} 个技能：high {out['by_level']['high']} · "
                 f"medium {out['by_level']['medium']} · low {out['by_level']['low']}",
                 f"路由上下文约 {out['routing_tokens_total_est']} tokens/轮（估算，静态预检非安全证明）", ""]
        lines += [f"[{f['level']}] {f['skill']} {f['where']} {f['code']}: {f['message']}"
                  for f in out["findings"]] or ["无发现"]
        show_text("安全审计（只读，不执行代码）", "\n".join(lines))
    def collisions():
        out = lib.collisions()
        show_text("触发碰撞", "\n".join(
            f"[{c['level']}] {c['a']} ↔ {c['b']} 共享触发词:"
            f"{','.join(c['shared_triggers']) or '-'} 描述重叠:{c['description_jaccard']}"
            for c in out) or "未发现触发碰撞。")
    ttk.Button(g4, text="安全审计", command=audit).pack(side="left", padx=4)
    ttk.Button(g4, text="触发碰撞", command=collisions).pack(side="left", padx=4)
    # v1.3 工程技能包/流水线/质量检查组
    g5 = ttk.LabelFrame(root, text="工程技能包（自写中文模板）/ 组合流水线 / 质量检查")
    g5.pack(fill="x", padx=8, pady=4)
    topic = tk.StringVar(value="给小狗技能库加流水线")
    ttk.Entry(g5, textvariable=topic, width=36).pack(side="left", padx=4, pady=4)
    def eng_pack():
        from .packs import ENGINEERING_TEMPLATES, install_engineering_pack
        lines = [f"{t['name']}  {'已装' if lib.exists(t['name']) else '未装'}  {t['description']}"
                 for t in ENGINEERING_TEMPLATES]
        if messagebox.askyesno("工程技能包（自写，灵感见 RESEARCH）",
                               "\n".join(lines) + "\n\n安装全部未装的工程技能？"):
            out = install_engineering_pack(lib)
            refresh()
            messagebox.showinfo("工程技能包", f"已安装 {len(out['installed'])} 个，跳过已装 {len(out['skipped'])} 个")
    def pipeline():
        from .packs import build_pipeline
        try:
            show_text("流水线提示包 feature-flow（拷问→规格→计划→TDD→审查→验证→复盘）",
                      build_pipeline(lib, "feature-flow", topic.get()))
        except ValueError as e:
            messagebox.showerror("流水线", str(e))
    def quality():
        from .packs import quality_report
        out = quality_report(lib)
        lines = [f"全库 {out['total']} 个技能，平均 {out['average']} 分（{out['note']}）", ""]
        lines += [f"{r['score']:3d} [{r['grade']}] {r['name']}"
                  + (f"  待改进:{'；'.join(r['issues'])}" if r['issues'] else "")
                  for r in out["skills"]]
        show_text("技能质量检查（最差在前）", "\n".join(lines))
    ttk.Button(g5, text="装工程技能包", command=eng_pack).pack(side="left", padx=4)
    ttk.Button(g5, text="生成流水线", command=pipeline).pack(side="left", padx=4)
    ttk.Button(g5, text="质量检查", command=quality).pack(side="left", padx=4)
    q.trace_add("write", refresh); cat.trace_add("write", refresh)
    lst.bind("<<ListboxSelect>>", show)
    ttk.Label(root, textvariable=status).pack(fill="x", padx=8, pady=4)
    refresh()
    if names: lst.selection_set(0); show()
    if smoke:
        root.after(600, root.destroy)
    root.mainloop(); return 0
