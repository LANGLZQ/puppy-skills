"""小狗技能库核心：技能即文件夹 + SKILL.md（兼容 Agent Skills 格式）。

存储：$PUPPY_SKILLS_HOME 或 ~/.puppy-skills/
  skills/<name>/SKILL.md   frontmatter(name/description/category/tags/version) + 正文
  skills/<name>/meta.json  收藏/使用次数/时间（本机数据，不随导出走也可）
  history/<name>/<版本>-<时间>.md  每次编辑前的快照
"""
import json, os, re, shutil, time, zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CATEGORIES = ["编程", "办公", "搜索", "写作", "数据", "设计", "生活", "小狗系列", "其他"]

def home() -> Path:
    return Path(os.environ.get("PUPPY_SKILLS_HOME", Path.home() / ".puppy-skills"))

@dataclass
class Skill:
    name: str
    description: str = ""
    category: str = "其他"
    tags: list = field(default_factory=list)
    version: str = "1.0.0"
    body: str = ""
    favorite: bool = False
    uses: int = 0
    created: float = 0.0
    updated: float = 0.0
    last_used: float = 0.0

    def to_skill_md(self) -> str:
        tags = ", ".join(self.tags)
        return (f"---\nname: {self.name}\ndescription: {self.description}\n"
                f"category: {self.category}\ntags: {tags}\nversion: {self.version}\n---\n\n{self.body.strip()}\n")

def parse_skill_md(text: str, fallback_name: str = "") -> Skill:
    meta, body = {}, text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = parts[2].strip()
    tags = [t.strip() for t in re.split(r"[,，]", meta.get("tags", "")) if t.strip()]
    return Skill(name=meta.get("name", fallback_name), description=meta.get("description", ""),
                 category=meta.get("category", "其他") or "其他", tags=tags,
                 version=meta.get("version", "1.0.0") or "1.0.0", body=body)

def validate(s: Skill):
    if not NAME_RE.match(s.name or "") or len(s.name) > 64:
        raise ValueError("技能名只能小写字母/数字/单连字符，如 code-review")
    if not s.description.strip():
        raise ValueError("description 不能为空（写清做什么+何时用）")
    if len(s.description) > 1024:
        raise ValueError("description 不能超过 1024 字")

class SkillLibrary:
    def __init__(self, root=None):
        self.root = Path(root) if root else home()
        self.skills_dir = self.root / "skills"
        self.history_dir = self.root / "history"
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    # ---- 读写 ----
    def _dir(self, name): return self.skills_dir / name
    def exists(self, name): return (self._dir(name) / "SKILL.md").exists()

    def get(self, name) -> Skill:
        p = self._dir(name) / "SKILL.md"
        if not p.exists(): raise KeyError(f"技能不存在：{name}")
        s = parse_skill_md(p.read_text(encoding="utf-8"), name)
        mp = self._dir(name) / "meta.json"
        if mp.exists():
            m = json.loads(mp.read_text(encoding="utf-8"))
            for k in ("favorite", "uses", "created", "updated", "last_used"):
                if k in m: setattr(s, k, m[k])
        return s

    def list(self):
        out = []
        for d in sorted(self.skills_dir.iterdir()) if self.skills_dir.exists() else []:
            if (d / "SKILL.md").exists():
                try: out.append(self.get(d.name))
                except Exception: pass
        return out

    def save(self, s: Skill, snapshot=True) -> Skill:
        validate(s)
        now = time.time()
        if self.exists(s.name):
            old = self.get(s.name)
            s.created, s.favorite, s.uses, s.last_used = old.created, old.favorite, old.uses, old.last_used
            if snapshot and old.body != s.body:
                hd = self.history_dir / s.name; hd.mkdir(parents=True, exist_ok=True)
                (hd / f"{old.version}-{int(now)}.md").write_text(old.to_skill_md(), encoding="utf-8")
        else:
            s.created = now
        s.updated = now
        d = self._dir(s.name); d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(s.to_skill_md(), encoding="utf-8")
        self._save_meta(s)
        return s

    def _save_meta(self, s):
        (self._dir(s.name) / "meta.json").write_text(json.dumps(
            {k: getattr(s, k) for k in ("favorite", "uses", "created", "updated", "last_used")},
            ensure_ascii=False, indent=2), encoding="utf-8")

    def delete(self, name):
        if not self.exists(name): raise KeyError(name)
        shutil.rmtree(self._dir(name))

    def rename(self, old, new):
        s = self.get(old); s.name = new; validate(s)
        if self.exists(new): raise ValueError(f"已存在：{new}")
        shutil.move(str(self._dir(old)), str(self._dir(new)))
        self.save(s, snapshot=False); return s

    # ---- 搜索/收藏/使用 ----
    def search(self, query="", category=None, tag=None, favorites_only=False):
        q = query.strip().lower()
        out = []
        for s in self.list():
            if category and s.category != category: continue
            if tag and tag not in s.tags: continue
            if favorites_only and not s.favorite: continue
            if q:
                hay = f"{s.name} {s.description} {s.category} {' '.join(s.tags)} {s.body}".lower()
                if not all(w in hay for w in q.split()): continue
            out.append(s)
        return sorted(out, key=lambda s: (not s.favorite, -s.uses, s.name))

    def toggle_favorite(self, name):
        s = self.get(name); s.favorite = not s.favorite; self._save_meta(s); return s

    def use(self, name) -> Skill:
        """记录一次使用，返回技能（正文供复制/交给 AI）。"""
        s = self.get(name); s.uses += 1; s.last_used = time.time(); self._save_meta(s); return s

    def history(self, name):
        hd = self.history_dir / name
        return sorted([p.name for p in hd.glob("*.md")], reverse=True) if hd.exists() else []

    def stats(self):
        skills = self.list()
        by_cat = {}
        for s in skills: by_cat[s.category] = by_cat.get(s.category, 0) + 1
        return {"total": len(skills), "favorites": sum(s.favorite for s in skills),
                "total_uses": sum(s.uses for s in skills), "by_category": by_cat,
                "most_used": [s.name for s in sorted(skills, key=lambda x: -x.uses)[:5] if s.uses]}

    # ---- 导入导出 ----
    def export_zip(self, name, dest):
        s = self.get(name); dest = Path(dest)
        if dest.is_dir(): dest = dest / f"{name}.zip"
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(f"{name}/SKILL.md", s.to_skill_md())
        return dest

    def export_dir(self, name, dest):
        s = self.get(name); d = Path(dest) / name; d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(s.to_skill_md(), encoding="utf-8"); return d

    def export_all_zip(self, dest):
        dest = Path(dest)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for s in self.list(): z.writestr(f"{s.name}/SKILL.md", s.to_skill_md())
        return dest

    def import_path(self, src, overwrite=False):
        """导入技能文件夹或 zip（内含 <name>/SKILL.md，可多个）。返回导入名列表。"""
        src = Path(src); imported = []
        texts = {}  # name -> text
        if src.is_dir():
            for p in src.rglob("SKILL.md"):
                texts[p.parent.name] = p.read_text(encoding="utf-8")
        elif src.suffix.lower() == ".zip":
            with zipfile.ZipFile(src) as z:
                for info in z.infolist():
                    parts = Path(info.filename).parts
                    if ".." in parts or Path(info.filename).is_absolute():
                        raise ValueError(f"zip 内含不安全路径：{info.filename}")
                    if info.filename.endswith("SKILL.md") and len(parts) >= 2:
                        texts[parts[-2]] = z.read(info).decode("utf-8")
        else:
            raise ValueError("只支持技能文件夹或 .zip")
        if not texts: raise ValueError("没找到 SKILL.md")
        for fallback, text in texts.items():
            s = parse_skill_md(text, fallback)
            if not NAME_RE.match(s.name or ""): s.name = fallback
            validate(s)
            if self.exists(s.name) and not overwrite:
                raise ValueError(f"技能已存在（加 --overwrite 覆盖）：{s.name}")
            self.save(s); imported.append(s.name)
        return imported

    def seed_builtins(self):
        if self.list(): return []
        return [self.save(Skill(**t), snapshot=False).name for t in BUILTIN_TEMPLATES]

# 内置模板：自己写的实用技能（非抄袭）
BUILTIN_TEMPLATES = [
 dict(name="code-review", category="编程", tags=["代码", "审查"], description="审查代码改动时使用：查 bug、安全、性能与可读性，给出分级问题清单。",
      body="# 代码审查\n1. 先看改动目的，再逐文件看逻辑。\n2. 重点查：空值/边界、错误处理、注入与权限、并发、性能热点。\n3. 输出按严重/一般/建议分级，每条给文件位置与改法。\n4. 没问题也要说明查过什么，不要只说 LGTM。"),
 dict(name="bug-hunt", category="编程", tags=["调试", "排错"], description="程序报错或行为异常时使用：先复现、缩小范围、找根因再修。",
      body="# 排错\n1. 记录报错原文与复现步骤。\n2. 二分缩小：注释/输入/环境逐个排除。\n3. 提出假设并用最小实验验证，不要乱改。\n4. 修根因不修表象，补一个回归测试。"),
 dict(name="weekly-report", category="办公", tags=["周报", "汇报"], description="写周报/工作汇报时使用：把零散事项整理成成果、进展、问题、下周计划。",
      body="# 周报\n## 本周成果\n- 用结果说话，带数字。\n## 进行中\n- 进度百分比与预计完成时间。\n## 问题与风险\n- 需要谁帮什么，写具体。\n## 下周计划\n- 按优先级列 3-5 件。"),
 dict(name="meeting-notes", category="办公", tags=["会议", "纪要"], description="整理会议记录时使用：提炼决议、待办、负责人和截止时间。",
      body="# 会议纪要\n- 决议：定了什么，不写讨论过程。\n- 待办表：事项 | 负责人 | 截止 | 验收标准。\n- 悬而未决：单独列出，下次会议跟进。"),
 dict(name="deep-search", category="搜索", tags=["调研", "对比"], description="调研选型/对比产品时使用：多来源交叉验证，列优缺点再给结论。",
      body="# 深度调研\n1. 先定评价维度（功能/价格/口碑/风险）。\n2. 至少查 3 个独立来源，标注出处与日期。\n3. 逐家抽优点与短板做对比表。\n4. 给明确推荐与适用人群，不和稀泥。"),
 dict(name="fact-check", category="搜索", tags=["核查", "真伪"], description="核查传闻/数据真伪时使用：找原始出处，区分事实与观点。",
      body="# 事实核查\n1. 找到最早原始出处，不引用转述。\n2. 核对时间、数字、上下文是否被截取。\n3. 结论分：属实/部分属实/不实/无法证实，并说明依据。"),
 dict(name="polish-writing", category="写作", tags=["润色", "文案"], description="润色文章/文案时使用：保留原意，改通顺、去冗余、统一语气。",
      body="# 润色\n1. 不改事实与立场，只改表达。\n2. 长句拆短，删重复与空话。\n3. 语气与场景匹配（正式/口语）。\n4. 给出修改后全文，并简述改了哪几类问题。"),
 dict(name="title-maker", category="写作", tags=["标题", "选题"], description="起标题/选题时使用：给多风格候选并说明适用场景，不标题党。",
      body="# 起标题\n- 给 8-10 个候选，分直白型/悬念型/数字型/提问型。\n- 每个标注适合平台与人群。\n- 不夸大、不与内容不符。"),
 dict(name="data-cleanup", category="数据", tags=["表格", "清洗"], description="处理表格数据时使用：查缺失、重复、格式不一，先报告再清洗。",
      body="# 数据清洗\n1. 先统计行数、缺失、重复、异常值并报告。\n2. 日期/数字/文本格式统一，保留原文件备份。\n3. 清洗规则写明，可复现。\n4. 输出清洗后文件 + 变更说明。"),
 dict(name="chart-picker", category="数据", tags=["图表", "可视化"], description="选图表类型时使用：按数据关系推荐图表并说明理由。",
      body="# 选图表\n- 趋势→折线；对比→柱状；占比→饼/环（类别≤6）；分布→直方/箱线；关系→散点。\n- 标题写结论，轴标签带单位，注明数据来源。"),
 dict(name="puppy-release", category="小狗系列", tags=["发布", "GitHub"], description="发布小狗系列软件新版时使用：搜索同类、加强、自我使用检查、同步 GitHub 打包。",
      body="# 小狗系列发布\n1. 先搜网络热门同类 + GitHub，逐家抽优点。\n2. 真落地功能 + UI 优化，无广告无捆绑。\n3. 自我使用检查全部功能，修细节，测试全过。\n4. 版本号/CHANGELOG/README 更新，同步 GitHub，触发三平台打包并确认产物。"),
 dict(name="daily-plan", category="生活", tags=["计划", "效率"], description="安排一天计划时使用：按重要紧急排序，留缓冲，晚间复盘。",
      body="# 每日计划\n1. 列全部事项，标重要/紧急。\n2. 先排最重要的 1-3 件，预估时长×1.3。\n3. 留 20% 缓冲处理突发。\n4. 晚间复盘：完成率、偏差原因、明天调整。"),
]
