import argparse, json, sys
from dataclasses import asdict
from . import __version__
from .core import (SkillLibrary, Skill, CATEGORIES, BUILTIN_TEMPLATES,
                   load_eval_cases, validate_package)

def _split(v):
    return [t.strip() for t in (v or "").replace("，", ",").split(",") if t.strip()]

def main(argv=None):
    p = argparse.ArgumentParser(prog="puppy-skills", description="小狗技能库")
    sub = p.add_subparsers(dest="cmd")
    g = sub.add_parser("gui"); g.add_argument("--smoke", action="store_true", help="启动后自动退出（自检用）")
    sub.add_parser("list"); sub.add_parser("stats"); sub.add_parser("seed")
    s = sub.add_parser("search"); s.add_argument("query", nargs="?", default="")
    s.add_argument("--category"); s.add_argument("--tag"); s.add_argument("--fav", action="store_true")
    for name in ("show", "use", "fav", "delete", "history", "rollback"):
        q = sub.add_parser(name); q.add_argument("name")
    n = sub.add_parser("new"); n.add_argument("name"); n.add_argument("--description", required=True)
    n.add_argument("--category", default="其他", choices=CATEGORIES); n.add_argument("--tags", default="")
    n.add_argument("--body", default=""); n.add_argument("--version", default="1.0.0")
    n.add_argument("--triggers", default="", help="触发词，逗号分隔")
    e = sub.add_parser("edit"); e.add_argument("name"); e.add_argument("--description")
    e.add_argument("--category", choices=CATEGORIES); e.add_argument("--tags"); e.add_argument("--body")
    e.add_argument("--version"); e.add_argument("--triggers")
    i = sub.add_parser("import"); i.add_argument("path"); i.add_argument("--overwrite", action="store_true")
    x = sub.add_parser("export"); x.add_argument("name"); x.add_argument("dest")
    xa = sub.add_parser("export-all"); xa.add_argument("dest")
    # v1.1
    v = sub.add_parser("validate", help="校验技能包格式（文件夹/zip/SKILL.md）")
    v.add_argument("path"); v.add_argument("--json", action="store_true")
    ins = sub.add_parser("install", help="从文件夹/zip 安装技能包到本地库")
    ins.add_argument("path"); ins.add_argument("--overwrite", action="store_true")
    ins.add_argument("--check", action="store_true", help="只比对版本给升级提示，不安装")
    ins.add_argument("--json", action="store_true")
    un = sub.add_parser("uninstall", help="卸载已装技能（需 --yes 确认）")
    un.add_argument("name"); un.add_argument("--yes", action="store_true")
    il = sub.add_parser("installed", help="已装技能列表（版本/来源/可否回滚）")
    il.add_argument("--json", action="store_true")
    tt = sub.add_parser("trigger-test", help="给一段话术，测命中哪些技能")
    tt.add_argument("text"); tt.add_argument("--json", action="store_true")
    tt.add_argument("--min-score", type=int, default=4)
    sub.add_parser("templates", help="列出内置模板")
    ti = sub.add_parser("template-install", help="安装内置模板（不填=全部，已装跳过）")
    ti.add_argument("names", nargs="*"); ti.add_argument("--overwrite", action="store_true")
    au = sub.add_parser("audit", help="全库只读安全审计+上下文成本（不执行代码）")
    au.add_argument("--json", action="store_true")
    au.add_argument("--strict", action="store_true", help="有 high 发现时退出码 2")
    co = sub.add_parser("collisions", help="触发碰撞检测（共享触发词/描述重叠）")
    co.add_argument("--json", action="store_true")
    co.add_argument("--threshold", type=float, default=0.35)
    ev = sub.add_parser("eval", help="路由评测：JSON/JSONL 用例 expect/not_expect")
    ev.add_argument("file"); ev.add_argument("--json", action="store_true")
    ev.add_argument("--min-score", type=int, default=4)
    pk = sub.add_parser("pack", help="工程技能包：list 列出 / install 安装（v1.3 自写中文模板）")
    pk.add_argument("action", choices=["list", "install"])
    pk.add_argument("--overwrite", action="store_true")
    pl = sub.add_parser("pipeline", help="技能组合流水线：list / show 生成提示包（v1.3）")
    pl.add_argument("action", choices=["list", "show"])
    pl.add_argument("name", nargs="?", default="feature-flow")
    pl.add_argument("--topic", default="")
    pl.add_argument("--out", help="提示包写到该文件（默认打印）")
    qu = sub.add_parser("quality", help="技能质量检查：触发词/描述/步骤完整性评分（v1.3）")
    qu.add_argument("name", nargs="?", help="只查一个技能（默认全库）")
    qu.add_argument("--json", action="store_true")
    sub.add_parser("version")
    a = p.parse_args(argv)
    lib = SkillLibrary()
    try:
        if a.cmd in (None, "gui"):
            from .gui import run_gui
            return run_gui(lib, smoke=getattr(a, "smoke", False))
        if a.cmd == "pack":
            from .packs import ENGINEERING_TEMPLATES, install_engineering_pack
            if a.action == "list":
                for t in ENGINEERING_TEMPLATES:
                    print(f"{t['name']:20s} {'已装' if lib.exists(t['name']) else '未装'}  {t['description']}")
            else:
                out = install_engineering_pack(lib, overwrite=a.overwrite)
                print("已安装工程技能：", ", ".join(out["installed"]) or "无",
                      "；跳过已装：", ", ".join(out["skipped"]) or "无")
        elif a.cmd == "pipeline":
            from .packs import build_pipeline, list_pipelines
            if a.action == "list":
                for name, info in list_pipelines().items():
                    print(f"{name:16s} {info['description']}  阶段:{'→'.join(info['stages'])}")
            else:
                text = build_pipeline(lib, a.name, a.topic)
                if a.out:
                    from pathlib import Path as _P
                    _P(a.out).write_text(text, encoding="utf-8")
                    print("流水线提示包已写入", a.out)
                else:
                    print(text)
        elif a.cmd == "quality":
            from .packs import quality_check, quality_report
            lib.seed_builtins()
            if a.name:
                row = quality_check(lib.get(a.name))
                print(json.dumps(row, ensure_ascii=False, indent=2) if a.json else
                      f"{row['name']} {row['score']}分 [{row['grade']}]"
                      + ("\n待改进：" + "；".join(row["issues"]) if row["issues"] else "，无待改进项"))
            else:
                out = quality_report(lib)
                if a.json:
                    print(json.dumps(out, ensure_ascii=False, indent=2))
                else:
                    print(f"全库 {out['total']} 个技能，平均 {out['average']} 分（{out['note']}）")
                    for r in out["skills"]:
                        print(f"{r['score']:3d} [{r['grade']}] {r['name']}"
                              + (f"  待改进:{'；'.join(r['issues'])}" if r["issues"] else ""))
        elif a.cmd == "version": print(f"puppy-skills {__version__}")
        elif a.cmd == "seed": print("已装内置技能：", ", ".join(lib.seed_builtins()) or "（库非空，跳过；补装新模板用 template-install）")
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
            s = lib.save(Skill(a.name, a.description, a.category, _split(a.tags),
                               a.version, a.body, triggers=_split(a.triggers)))
            print("已新建", s.name)
        elif a.cmd == "edit":
            s = lib.get(a.name)
            for k in ("description", "category", "body", "version"):
                if getattr(a, k) is not None: setattr(s, k, getattr(a, k))
            if a.tags is not None: s.tags = _split(a.tags)
            if a.triggers is not None: s.triggers = _split(a.triggers)
            lib.save(s); print("已更新", s.name)
        elif a.cmd == "import": print("已导入：", ", ".join(lib.import_path(a.path, a.overwrite)))
        elif a.cmd == "export": print("已导出", lib.export_zip(a.name, a.dest))
        elif a.cmd == "export-all": print("已导出", lib.export_all_zip(a.dest))
        elif a.cmd == "stats": lib.seed_builtins(); print(json.dumps(lib.stats(), ensure_ascii=False, indent=2))
        elif a.cmd == "validate":
            issues = validate_package(a.path)
            errors = [i for i in issues if i.level == "error"]
            if a.json:
                print(json.dumps({"ok": not errors, "issues": [asdict(i) for i in issues]},
                                 ensure_ascii=False, indent=2))
            else:
                for i in issues: print(i)
                print(f"校验完成：{len(errors)} 个错误，{len(issues)-len(errors)} 个警告"
                      + ("，可安装" if not errors else "，有错误不可安装"))
            return 2 if errors else 0
        elif a.cmd == "install":
            if a.check:
                out = lib.check_update(a.path)
                print(json.dumps(out, ensure_ascii=False, indent=2) if a.json
                      else "\n".join(o["hint"] for o in out))
            else:
                out = lib.install_package(a.path, overwrite=a.overwrite)
                if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
                else:
                    for o in out:
                        print(f"{o['name']}: {o['action']} "
                              f"{('v'+o['from_version']+' → ') if o['from_version'] else ''}v{o['to_version']}"
                              + ("（旧版已备份，可 rollback）" if o["backup"] else ""))
                        for w in o["warnings"]: print(" ", w)
        elif a.cmd == "uninstall":
            if not a.yes and sys.stdin.isatty():
                if input(f"确认卸载 {a.name}？备份与历史保留。[y/N] ").strip().lower() != "y":
                    print("已取消"); return 0
                a.yes = True
            out = lib.uninstall(a.name, confirm=a.yes)
            print(f"已卸载 {out['name']} v{out['version']}（备份与历史保留）")
        elif a.cmd == "rollback":
            out = lib.rollback(a.name)
            print(f"{out['name']} 已回滚 v{out['from_version']} → v{out['to_version']}")
        elif a.cmd == "installed":
            lib.seed_builtins(); out = lib.installed_list()
            if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
            else:
                for o in out:
                    print(f"{o['name']:20s} v{o['version']} [{o['category']}] 来源:{o['source']}"
                          + (f" 上一版:v{o['previous_version']}" if o["previous_version"] else "")
                          + (" 可回滚" if o["can_rollback"] else ""))
        elif a.cmd == "trigger-test":
            lib.seed_builtins(); hits = lib.trigger_test(a.text, min_score=a.min_score)
            if a.json: print(json.dumps(hits, ensure_ascii=False, indent=2))
            elif not hits: print("未命中任何技能（可给技能补 triggers 触发词，或降低 --min-score）")
            else:
                for h in hits:
                    print(f"{h['name']:20s} 分数{h['score']} {h['level']} "
                          f"触发词:{','.join(h['matched_triggers']) or '-'} "
                          f"标签:{','.join(h['matched_tags']) or '-'} "
                          f"关键词:{','.join(h['matched_keywords']) or '-'}")
        elif a.cmd == "templates":
            for t in BUILTIN_TEMPLATES:
                mark = "已装" if lib.exists(t["name"]) else "未装"
                print(f"{t['name']:20s} [{t['category']}] {mark}  {t['description']}")
        elif a.cmd == "template-install":
            out = lib.install_builtin_templates(a.names or None, overwrite=a.overwrite)
            print("已安装模板：", ", ".join(out["installed"]) or "无",
                  "；跳过已装：", ", ".join(out["skipped"]) or "无")
        elif a.cmd == "audit":
            lib.seed_builtins(); out = lib.audit_library()
            if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
            else:
                print(f"审计 {out['skills']} 个技能：high {out['by_level']['high']} · "
                      f"medium {out['by_level']['medium']} · low {out['by_level']['low']}；"
                      f"路由上下文约 {out['routing_tokens_total_est']} tokens/轮（估算）")
                for f in out["findings"]:
                    print(f"  [{f['level']}] {f['skill']} {f['where']} {f['code']}: "
                          f"{f['message']}（证据：{f['evidence']}）")
                if not out["findings"]: print("  无发现（静态预检不是安全证明）")
                print("成本最高（name+description 路由估算）：")
                for c in out["costs"][:5]:
                    print(f"  {c['name']} 约{c['routing_tokens_est']} tokens")
            return 2 if (a.strict and out["by_level"]["high"]) else 0
        elif a.cmd == "collisions":
            lib.seed_builtins(); out = lib.collisions(a.threshold)
            if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
            elif not out: print("未发现触发碰撞（共享触发词或描述高度重叠）。")
            else:
                for c in out:
                    print(f"[{c['level']}] {c['a']} ↔ {c['b']} "
                          f"共享触发词:{','.join(c['shared_triggers']) or '-'} "
                          f"描述重叠:{c['description_jaccard']} "
                          f"共享词:{','.join(c['shared_keywords']) or '-'}")
        elif a.cmd == "eval":
            lib.seed_builtins()
            out = lib.run_evals(load_eval_cases(a.file), min_score=a.min_score)
            if a.json: print(json.dumps(out, ensure_ascii=False, indent=2))
            else:
                for r in out["results"]:
                    mark = "✓" if r["ok"] else "✗"
                    print(f"{mark} 「{r['text']}」命中:{','.join(r['hits']) or '无'}"
                          + ("" if r["ok"] else "；" + "；".join(r["problems"])))
                print(f"通过 {out['passed']}/{out['total']}（{out['pass_rate']:.0%}）"
                      "——本地关键词近似，不等于真实模型路由")
            return 0 if out["passed"] == out["total"] else 1
    except (ValueError, KeyError, OSError) as e:
        print("错误：", e, file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
