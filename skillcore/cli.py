import argparse, json, sys
from .core import SkillLibrary, Skill, CATEGORIES

def main(argv=None):
    p = argparse.ArgumentParser(prog="puppy-skills", description="小狗技能库")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("gui"); sub.add_parser("list"); sub.add_parser("stats"); sub.add_parser("seed")
    s = sub.add_parser("search"); s.add_argument("query", nargs="?", default="")
    s.add_argument("--category"); s.add_argument("--tag"); s.add_argument("--fav", action="store_true")
    for name in ("show", "use", "fav", "delete", "history"):
        q = sub.add_parser(name); q.add_argument("name")
    n = sub.add_parser("new"); n.add_argument("name"); n.add_argument("--description", required=True)
    n.add_argument("--category", default="其他", choices=CATEGORIES); n.add_argument("--tags", default="")
    n.add_argument("--body", default=""); n.add_argument("--version", default="1.0.0")
    e = sub.add_parser("edit"); e.add_argument("name"); e.add_argument("--description")
    e.add_argument("--category", choices=CATEGORIES); e.add_argument("--tags"); e.add_argument("--body"); e.add_argument("--version")
    i = sub.add_parser("import"); i.add_argument("path"); i.add_argument("--overwrite", action="store_true")
    x = sub.add_parser("export"); x.add_argument("name"); x.add_argument("dest")
    xa = sub.add_parser("export-all"); xa.add_argument("dest")
    sub.add_parser("version")
    a = p.parse_args(argv)
    lib = SkillLibrary()
    try:
        if a.cmd in (None, "gui"):
            from .gui import run_gui; return run_gui(lib)
        if a.cmd == "version": print("puppy-skills 1.0.0")
        elif a.cmd == "seed": print("已装内置技能：", ", ".join(lib.seed_builtins()) or "（库非空，跳过）")
        elif a.cmd == "list":
            lib.seed_builtins()
            for s in lib.list(): print(f"{'★' if s.favorite else ' '} {s.name:20s} [{s.category}] v{s.version} 用{s.uses}次  {s.description}")
        elif a.cmd == "search":
            lib.seed_builtins()
            for s in lib.search(a.query, a.category, a.tag, a.fav): print(f"{s.name} [{s.category}] {s.description}")
        elif a.cmd == "show": print(lib.get(a.name).to_skill_md())
        elif a.cmd == "use": print(lib.use(a.name).to_skill_md())
        elif a.cmd == "fav": s = lib.toggle_favorite(a.name); print(f"{s.name} 收藏={s.favorite}")
        elif a.cmd == "delete": lib.delete(a.name); print("已删除", a.name)
        elif a.cmd == "history": print("\n".join(lib.history(a.name)) or "无历史版本")
        elif a.cmd == "new":
            s = lib.save(Skill(a.name, a.description, a.category,
                               [t.strip() for t in a.tags.split(",") if t.strip()], a.version, a.body))
            print("已新建", s.name)
        elif a.cmd == "edit":
            s = lib.get(a.name)
            for k in ("description", "category", "body", "version"):
                if getattr(a, k) is not None: setattr(s, k, getattr(a, k))
            if a.tags is not None: s.tags = [t.strip() for t in a.tags.split(",") if t.strip()]
            lib.save(s); print("已更新", s.name)
        elif a.cmd == "import": print("已导入：", ", ".join(lib.import_path(a.path, a.overwrite)))
        elif a.cmd == "export": print("已导出", lib.export_zip(a.name, a.dest))
        elif a.cmd == "export-all": print("已导出", lib.export_all_zip(a.dest))
        elif a.cmd == "stats": lib.seed_builtins(); print(json.dumps(lib.stats(), ensure_ascii=False, indent=2))
    except (ValueError, KeyError) as e:
        print("错误：", e, file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
