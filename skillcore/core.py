"""小狗技能库核心：技能即文件夹 + SKILL.md（兼容 Agent Skills 格式）。

存储：$PUPPY_SKILLS_HOME 或 ~/.puppy-skills/
  skills/<name>/SKILL.md   frontmatter(name/description/category/tags/version) + 正文
  skills/<name>/meta.json  收藏/使用次数/时间（本机数据，不随导出走也可）
  history/<name>/<版本>-<时间>.md  每次编辑前的快照
"""
import hashlib, json, os, re, shutil, time, zipfile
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
    triggers: list = field(default_factory=list)
    favorite: bool = False
    uses: int = 0
    created: float = 0.0
    updated: float = 0.0
    last_used: float = 0.0

    def to_skill_md(self) -> str:
        tags = ", ".join(self.tags)
        trig = f"triggers: {', '.join(self.triggers)}\n" if self.triggers else ""
        return (f"---\nname: {self.name}\ndescription: {self.description}\n"
                f"category: {self.category}\ntags: {tags}\nversion: {self.version}\n{trig}---\n\n{self.body.strip()}\n")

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
    triggers = [t.strip() for t in re.split(r"[,，;；]", meta.get("triggers", "")) if t.strip()]
    return Skill(name=meta.get("name", fallback_name), description=meta.get("description", ""),
                 category=meta.get("category", "其他") or "其他", tags=tags,
                 version=meta.get("version", "1.0.0") or "1.0.0", body=body, triggers=triggers)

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
        names = [self.save(Skill(**t), snapshot=False).name for t in BUILTIN_TEMPLATES]
        for t in BUILTIN_TEMPLATES:
            self._register(t["name"], t.get("version", "1.0.0"), "内置模板")
        return names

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


# ================= v1.1.0：校验 / 模板扩充 / 安装卸载版本 / 触发词测试 =================
# 思路出处（只学格式与机制，模板内容全部自写）：Agent Skills 规范 agentskills.io
# （name/description 约束、目录结构）、anthropics/skills（模板与分类）、
# mattpocock/skills 与 obra/superpowers（小而可组合、触发描述）、
# vercel-labs/skills（install/list/remove/update 与锁文件记录）、
# addyosmani/agent-skills（结构校验 + 触发路由评测）。详见 RESEARCH.md。

@dataclass
class Issue:
    level: str          # "error" | "warning"
    code: str
    message: str
    skill: str = ""
    def __str__(self):
        return f"[{'错误' if self.level=='error' else '警告'}] {self.skill+': ' if self.skill else ''}{self.message} ({self.code})"

KNOWN_FIELDS = {"name", "description", "category", "tags", "version", "triggers",
                "license", "compatibility", "metadata", "allowed-tools",
                "disable-model-invocation"}
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+([-.+].*)?$")
MAX_PACKAGE_BYTES = 20 * 1024 * 1024
MAX_FILE_BYTES = 5 * 1024 * 1024

def parse_version(v):
    parts = []
    for x in re.split(r"[.\-+]", str(v or "0")):
        if x.isdigit(): parts.append(int(x))
        else: break
    return tuple((parts + [0, 0, 0])[:3])

def _raw_frontmatter(text):
    """返回 (meta dict, body, has_frontmatter)。只解析顶层 key: value。"""
    if not text.startswith("---"):
        return {}, text, False
    parts = text.split("---", 2)
    if len(parts) != 3:
        return {}, text, False
    meta = {}
    for line in parts[1].splitlines():
        if line[:1] in (" ", "\t") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip().strip("\"'")
    return meta, parts[2].strip(), True

def _read_package(src):
    """读技能包（文件夹/zip/SKILL.md 文件）。
    返回 (packages, issues)；package = {folder, text, files:{相对路径:bytes}}。"""
    src = Path(src); issues = []; packages = []
    def add_pkg(folder, files):
        text = None
        for rel, data in files.items():
            if rel == "SKILL.md":
                try: text = data.decode("utf-8")
                except UnicodeDecodeError:
                    issues.append(Issue("error", "encoding", "SKILL.md 不是 UTF-8 编码", folder))
        if text is None:
            issues.append(Issue("error", "missing-skill-md", "缺少 SKILL.md", folder or str(src)))
            return
        packages.append({"folder": folder, "text": text, "files": files})
    if src.is_file() and src.name == "SKILL.md":
        add_pkg(src.parent.name, {"SKILL.md": src.read_bytes()})
    elif src.is_dir():
        roots = [src] if (src / "SKILL.md").exists() else \
            sorted({p.parent for p in src.rglob("SKILL.md") if ".git" not in p.parts})
        if not roots:
            issues.append(Issue("error", "missing-skill-md", f"{src} 里没找到 SKILL.md"))
        for r in roots:
            files = {}
            for p in sorted(r.rglob("*")):
                if p.is_symlink():
                    issues.append(Issue("error", "symlink", f"含符号链接，拒绝：{p.relative_to(r)}", r.name)); continue
                if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts:
                    files[str(p.relative_to(r))] = p.read_bytes()
            add_pkg(r.name, files)
    elif src.is_file() and src.suffix.lower() == ".zip":
        total = 0; groups = {}
        try:
            zf = zipfile.ZipFile(src)
        except zipfile.BadZipFile:
            return [], [Issue("error", "bad-zip", "不是有效的 zip 文件")]
        with zf:
            seen = set()
            for info in zf.infolist():
                name = info.filename.replace("\\", "/")
                if name in seen:
                    issues.append(Issue("error", "duplicate-entry", f"zip 内重复条目：{name}"))
                seen.add(name)
                parts = [x for x in name.split("/") if x not in ("", ".")]
                if ".." in parts or name.startswith("/") or re.match(r"^[A-Za-z]:", name):
                    issues.append(Issue("error", "zip-slip", f"zip 内含不安全路径（穿越）：{info.filename}")); continue
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    issues.append(Issue("error", "symlink", f"zip 内含符号链接，拒绝：{name}")); continue
                if info.is_dir(): continue
                total += info.file_size
                if info.file_size > MAX_FILE_BYTES:
                    issues.append(Issue("warning", "large-file", f"单文件过大（{info.file_size//1024}KB）：{name}"))
                # 归组：找 SKILL.md 所在目录为技能根，其下文件归该技能
                groups.setdefault(name, zf.read(info))
            if total > MAX_PACKAGE_BYTES:
                issues.append(Issue("error", "package-too-large", f"技能包解压后 {total//1024//1024}MB，超过 20MB 上限"))
            skill_roots = sorted({"/".join(n.split("/")[:-1]) for n in groups if n.endswith("SKILL.md")})
            if not skill_roots and not any(i.level == "error" for i in issues):
                issues.append(Issue("error", "missing-skill-md", "zip 里没找到 SKILL.md"))
            claimed = set()
            for root in skill_roots:
                files = {}
                prefix = (root + "/") if root else ""
                for n, data in groups.items():
                    if n.startswith(prefix) and n not in claimed:
                        # 不吞掉嵌套的另一个技能
                        if any(r != root and n.startswith(r + "/") for r in skill_roots): continue
                        files[n[len(prefix):]] = data; claimed.add(n)
                add_pkg(root.split("/")[-1] if root else "", files)
            stray = [n for n in groups if n not in claimed]
            if stray:
                issues.append(Issue("warning", "stray-files", f"包内有不属于任何技能的文件：{', '.join(stray[:5])}"))
    else:
        issues.append(Issue("error", "unsupported", "只支持技能文件夹、SKILL.md 文件或 .zip 技能包"))
    return packages, issues

def validate_package(src):
    """校验技能包，返回 Issue 列表（error/warning 分级）。合格包可只有警告或为空。"""
    packages, issues = _read_package(src)
    names = {}
    for pkg in packages:
        folder, text = pkg["folder"], pkg["text"]
        meta, body, has_fm = _raw_frontmatter(text)
        name = meta.get("name", "")
        label = name or folder or "?"
        if not has_fm:
            issues.append(Issue("error", "no-frontmatter", "SKILL.md 缺少 YAML frontmatter（--- 包裹的头部）", label)); continue
        # name
        if not name:
            issues.append(Issue("error", "name-missing", "frontmatter 缺少必填 name", label))
        else:
            if len(name) > 64:
                issues.append(Issue("error", "name-too-long", f"name 超过 64 字符（{len(name)}）", label))
            if not NAME_RE.match(name):
                issues.append(Issue("error", "name-format", "name 只能小写字母/数字/单连字符，不以连字符开头结尾、无连续连字符", label))
            if folder and name != folder:
                issues.append(Issue("error", "name-folder-mismatch", f"name（{name}）与文件夹名（{folder}）不一致，规范要求相同", label))
            if name in ("anthropic", "claude") or "anthropic" in name or "claude" in name:
                issues.append(Issue("warning", "name-reserved", "name 含保留词 anthropic/claude，部分平台会拒绝", label))
            if name in names:
                issues.append(Issue("error", "duplicate-skill", f"包内技能重名：{name}", label))
            names[name] = True
        # description
        desc = meta.get("description", "")
        if not desc:
            issues.append(Issue("error", "description-missing", "frontmatter 缺少必填 description", label))
        else:
            if len(desc) > 1024:
                issues.append(Issue("error", "description-too-long", f"description 超过 1024 字符（{len(desc)}）", label))
            if len(desc) < 20:
                issues.append(Issue("warning", "description-short", "description 太短，建议写清做什么+何时用+触发关键词", label))
            if not re.search(r"使用|何时|当|when|use ", desc, re.I):
                issues.append(Issue("warning", "description-no-trigger", "description 没写何时触发（建议含“……时使用”）", label))
            if "<" in desc and ">" in desc:
                issues.append(Issue("warning", "description-xml", "description 含尖括号，部分平台会拒绝 XML 标签", label))
        # 可选字段
        if len(meta.get("compatibility", "")) > 500:
            issues.append(Issue("error", "compatibility-too-long", "compatibility 超过 500 字符", label))
        unknown = set(meta) - KNOWN_FIELDS
        if unknown:
            issues.append(Issue("warning", "unknown-fields", f"未知 frontmatter 字段（部分工具会忽略）：{', '.join(sorted(unknown))}", label))
        if meta.get("version") and not SEMVER_RE.match(meta["version"]):
            issues.append(Issue("warning", "version-format", f"version 不是语义化版本 x.y.z：{meta['version']}", label))
        if meta.get("category") and meta["category"] not in CATEGORIES:
            issues.append(Issue("warning", "category-unknown", f"分类不在常用列表：{meta['category']}", label))
        if not meta.get("tags"):
            issues.append(Issue("warning", "no-tags", "没有 tags，搜索和触发匹配会弱一些", label))
        if not meta.get("triggers"):
            issues.append(Issue("warning", "no-triggers", "没有 triggers 触发词，可用 trigger-test 前先补上", label))
        # 正文与目录结构
        if not body:
            issues.append(Issue("error", "body-empty", "SKILL.md 正文为空", label))
        elif len(body.splitlines()) > 500:
            issues.append(Issue("warning", "body-long", f"正文 {len(body.splitlines())} 行，规范建议 ≤500 行，细节拆到 references/", label))
        for rel in pkg["files"]:
            top = rel.split("/")[0]
            if "/" in rel and top not in ("scripts", "references", "assets", "agents"):
                issues.append(Issue("warning", "odd-layout", f"非常规目录：{rel}（建议放 scripts/references/assets）", label))
        if any(r.startswith("scripts/") for r in pkg["files"]):
            issues.append(Issue("warning", "has-scripts", "含 scripts/ 脚本，安装前请人工审查脚本内容", label))
    return issues

# ---- 安装 / 卸载 / 版本 / 回滚（SkillLibrary 方法补挂）----
def _registry_path(self): return self.root / "installed.json"
def _load_registry(self):
    p = self._registry_path()
    if p.exists():
        try: return json.loads(p.read_text(encoding="utf-8"))
        except Exception: return {}
    return {}
def _save_registry(self, reg):
    self.root.mkdir(parents=True, exist_ok=True)
    self._registry_path().write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
def _register(self, name, version, source, previous=None):
    reg = self._load_registry()
    old = reg.get(name, {})
    hist = old.get("history", [])
    hist.append({"version": version, "source": source, "at": time.time()})
    reg[name] = {"version": version, "source": source, "installed_at": time.time(),
                 "previous_version": previous if previous is not None else old.get("previous_version"),
                 "history": hist[-20:]}
    self._save_registry(reg)

def _backup_current(self, name):
    """把当前已装版本整目录备份（不含 meta.json），返回备份目录或 None。"""
    d = self._dir(name)
    if not (d / "SKILL.md").exists(): return None
    ver = self.get(name).version
    bd = self.root / "backups" / name / f"{ver}-{int(time.time()*1000)}"
    bd.mkdir(parents=True, exist_ok=True)
    for p in d.rglob("*"):
        if p.is_file() and p.name != "meta.json":
            t = bd / p.relative_to(d); t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)
    return bd

def check_update(self, src):
    """不安装，只比对包内版本与已装版本，给升级提示。"""
    issues = validate_package(src)
    errors = [i for i in issues if i.level == "error"]
    if errors: raise ValueError("技能包校验未通过：\n" + "\n".join(str(i) for i in errors))
    packages, _ = _read_package(src); out = []
    for pkg in packages:
        s = parse_skill_md(pkg["text"], pkg["folder"])
        if not self.exists(s.name):
            out.append({"name": s.name, "status": "new", "installed": None, "package": s.version,
                        "hint": f"{s.name} 未安装，可安装 v{s.version}"})
        else:
            cur = self.get(s.name).version
            cmp = (parse_version(s.version) > parse_version(cur)) - (parse_version(s.version) < parse_version(cur))
            status = {1: "upgrade-available", 0: "up-to-date", -1: "downgrade"}[cmp]
            hint = {"upgrade-available": f"{s.name} 可升级 v{cur} → v{s.version}",
                    "up-to-date": f"{s.name} 已是 v{cur}，与包内相同",
                    "downgrade": f"{s.name} 包内 v{s.version} 比已装 v{cur} 旧，安装将降级"}[status]
            out.append({"name": s.name, "status": status, "installed": cur, "package": s.version, "hint": hint})
    return out

def install_package(self, src, overwrite=False):
    """从文件夹/zip 安装到本地库。先校验（有错误拒绝），重名默认拒绝，
    overwrite 时先备份旧版（可回滚），保留收藏/使用统计。返回结果列表。"""
    issues = validate_package(src)
    errors = [i for i in issues if i.level == "error"]
    if errors: raise ValueError("技能包校验未通过，拒绝安装：\n" + "\n".join(str(i) for i in errors))
    packages, _ = _read_package(src)
    parsed = [(pkg, parse_skill_md(pkg["text"], pkg["folder"])) for pkg in packages]
    conflicts = [s.name for _, s in parsed if self.exists(s.name)]
    if conflicts and not overwrite:
        raise ValueError(f"技能已存在（加 --overwrite 覆盖升级，旧版会自动备份可回滚）：{', '.join(conflicts)}")
    results = []
    for pkg, s in parsed:
        old = self.get(s.name) if self.exists(s.name) else None
        backup = self._backup_current(s.name) if old else None
        if old: shutil.rmtree(self._dir(s.name))
        d = self._dir(s.name); d.mkdir(parents=True, exist_ok=True)
        for rel, data in pkg["files"].items():
            if rel == "meta.json": continue
            t = d / rel; t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(data)
        if old:  # 保留本机数据
            s.favorite, s.uses, s.created, s.last_used = old.favorite, old.uses, old.created, old.last_used
        s.updated = time.time()
        if not s.created: s.created = s.updated
        self._save_meta(s)
        if old is None: action = "installed"
        elif parse_version(s.version) > parse_version(old.version): action = "upgraded"
        elif parse_version(s.version) < parse_version(old.version): action = "downgraded"
        else: action = "reinstalled"
        self._register(s.name, s.version, str(src), previous=old.version if old else None)
        results.append({"name": s.name, "action": action,
                        "from_version": old.version if old else None, "to_version": s.version,
                        "backup": str(backup) if backup else None,
                        "warnings": [str(i) for i in issues if i.level == "warning" and i.skill == s.name]})
    return results

def uninstall(self, name, confirm=False):
    """卸载已装技能。必须 confirm=True（CLI --yes / GUI 确认框）。备份与历史保留。"""
    if not self.exists(name): raise KeyError(f"技能不存在：{name}")
    if not confirm:
        raise ValueError(f"卸载 {name} 需要确认（CLI 加 --yes）")
    ver = self.get(name).version
    shutil.rmtree(self._dir(name))
    reg = self._load_registry(); reg.pop(name, None); self._save_registry(reg)
    return {"name": name, "version": ver, "uninstalled": True}

def installed_list(self):
    reg = self._load_registry(); out = []
    for s in self.list():
        r = reg.get(s.name, {})
        backups = sorted((self.root / "backups" / s.name).glob("*")) if (self.root / "backups" / s.name).exists() else []
        out.append({"name": s.name, "version": s.version, "category": s.category,
                    "source": r.get("source", "本地创建/导入（无安装记录）"),
                    "installed_at": r.get("installed_at"),
                    "previous_version": r.get("previous_version"),
                    "backups": len(backups), "can_rollback": bool(backups),
                    "history": r.get("history", [])})
    return out

def rollback(self, name):
    """回滚到上一版（最近备份）。当前版先备份，再次回滚可切回（相当于撤销回滚）。"""
    bd_root = self.root / "backups" / name
    backups = sorted([p for p in bd_root.glob("*") if (p / "SKILL.md").exists()],
                     key=lambda p: p.stat().st_mtime) if bd_root.exists() else []
    if not backups: raise ValueError(f"{name} 没有可回滚的备份版本")
    latest = backups[-1]
    cur = self.get(name) if self.exists(name) else None
    self._backup_current(name)
    if self.exists(name): shutil.rmtree(self._dir(name))
    d = self._dir(name); d.mkdir(parents=True, exist_ok=True)
    for p in latest.rglob("*"):
        if p.is_file():
            t = d / p.relative_to(latest); t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)
    shutil.rmtree(latest)
    s = self.get(name)
    if cur:
        s.favorite, s.uses, s.created, s.last_used = cur.favorite, cur.uses, cur.created, cur.last_used
        s.updated = time.time(); self._save_meta(s)
    self._register(name, s.version, "回滚", previous=cur.version if cur else None)
    return {"name": name, "from_version": cur.version if cur else None, "to_version": s.version}

def install_builtin_templates(self, names=None, overwrite=False):
    """装内置模板（全部或指定）。已存在默认跳过，overwrite 覆盖（走安装备份逻辑）。"""
    wanted = [t for t in BUILTIN_TEMPLATES if names is None or t["name"] in names]
    if names:
        missing = set(names) - {t["name"] for t in BUILTIN_TEMPLATES}
        if missing: raise ValueError(f"没有这些内置模板：{', '.join(sorted(missing))}")
    installed, skipped = [], []
    for t in wanted:
        if self.exists(t["name"]) and not overwrite:
            skipped.append(t["name"]); continue
        if self.exists(t["name"]): self._backup_current(t["name"])
        old = self.get(t["name"]) if self.exists(t["name"]) else None
        self.save(Skill(**t), snapshot=False)
        self._register(t["name"], t.get("version", "1.0.0"), "内置模板",
                       previous=old.version if old else None)
        installed.append(t["name"])
    return {"installed": installed, "skipped": skipped}

# ---- 触发词测试 ----
_STOP_BIGRAMS = {"使用", "何时", "时使", "的时", "时候", "需要", "进行", "一个", "可以", "用户"}
def _tokens(text):
    text = text.lower()
    toks = set(w for w in re.findall(r"[a-z0-9]+", text) if len(w) >= 3)
    for run in re.findall(r"[一-鿿]+", text):
        for i in range(len(run) - 1):
            bg = run[i:i+2]
            if bg not in _STOP_BIGRAMS: toks.add(bg)
    return toks

def trigger_test(self, utterance, min_score=4):
    """给一段用户话术，测命中哪些技能。显式 triggers 权重最高，其次标签/名称，
    再 description 关键词重叠（中文二元组+英文词）。返回按分排序的命中列表。"""
    text = (utterance or "").strip().lower()
    if not text: return []
    utoks = _tokens(text); hits = []
    for s in self.list():
        score, matched_trig, matched_tags = 0, [], []
        for tr in s.triggers:
            if tr.lower() in text:
                score += 10; matched_trig.append(tr)
        for tag in s.tags:
            if tag.lower() in text:
                score += 3; matched_tags.append(tag)
        for w in s.name.split("-"):
            if len(w) >= 3 and w in text: score += 4
        overlap = sorted(utoks & _tokens(s.description))
        score += min(len(overlap), 6)
        if score >= min_score:
            hits.append({"name": s.name, "score": score,
                         "level": "强命中" if matched_trig else "可能命中",
                         "matched_triggers": matched_trig, "matched_tags": matched_tags,
                         "matched_keywords": overlap[:8], "description": s.description})
    return sorted(hits, key=lambda h: (-h["score"], h["name"]))

for _n, _f in [("_registry_path", _registry_path), ("_load_registry", _load_registry),
               ("_save_registry", _save_registry), ("_register", _register),
               ("_backup_current", _backup_current), ("check_update", check_update),
               ("install_package", install_package), ("uninstall", uninstall),
               ("installed_list", installed_list), ("rollback", rollback),
               ("install_builtin_templates", install_builtin_templates),
               ("trigger_test", trigger_test)]:
    setattr(SkillLibrary, _n, _f)

# ---- v1.1 新增自写模板（10 个）+ 旧模板补触发词 ----
NEW_TEMPLATES_V11 = [
 dict(name="test-first", category="编程", tags=["测试", "TDD"], triggers=["先写测试", "补测试", "写单元测试"],
      description="写新功能或修 bug 前使用：先写会失败的测试，再写最小实现让它通过，最后重构。",
      body="# 先测试后实现\n1. 把需求拆成可验证的小行为，一次只测一个。\n2. 先写测试并亲眼看它失败（红），确认失败原因对。\n3. 写最小代码让测试通过（绿），不顺手加功能。\n4. 在测试保护下重构命名与结构（重构）。\n5. 修 bug 时先写能复现 bug 的测试，再修。"),
 dict(name="git-commit-helper", category="编程", tags=["git", "提交"], triggers=["写提交信息", "commit message", "提交代码"],
      description="准备 git 提交时使用：按改动内容写清提交信息，拆分无关改动。",
      body="# 提交助手\n1. 先看 diff，把无关改动拆成多个提交。\n2. 标题一行说清做了什么（动词开头，≤50 字）。\n3. 正文写为什么改、影响范围、如何验证。\n4. 不提交密钥、生成文件与本地配置。"),
 dict(name="regex-helper", category="编程", tags=["正则", "匹配"], triggers=["写正则", "正则表达式", "匹配规则"],
      description="需要写或解释正则表达式时使用：给表达式、逐段解释与正反例测试。",
      body="# 正则助手\n1. 先确认要匹配与不要匹配的样例各至少 3 个。\n2. 给表达式并逐段解释每部分含义。\n3. 用样例逐个验证，特别查贪婪匹配与边界。\n4. 能用简单字符串处理就不用复杂正则，并说明性能风险。"),
 dict(name="sql-helper", category="数据", tags=["SQL", "查询"], triggers=["写SQL", "查数据库", "写查询"],
      description="写 SQL 查询或排查慢查询时使用：先确认表结构，再写可读、安全的查询。",
      body="# SQL 助手\n1. 先确认表名、字段、数据量与索引，不凭空猜字段。\n2. 查询写明列名不用 SELECT *，条件用参数绑定防注入。\n3. JOIN/聚合前先估行数，避免笛卡尔积。\n4. 慢查询看执行计划，先加索引或改写法再谈分库分表。"),
 dict(name="email-reply", category="办公", tags=["邮件", "回复"], triggers=["回邮件", "写邮件", "回复客户"],
      description="回复工作邮件时使用：先回应对方问题，再给结论、行动与时间点。",
      body="# 邮件回复\n1. 开头一句回应对方的核心问题。\n2. 结论先行：能/不能/需要什么信息。\n3. 行动项写清谁做、什么时候完成。\n4. 语气礼貌简洁，不抄送无关的人，不在邮件里放敏感信息。"),
 dict(name="ppt-outline", category="办公", tags=["PPT", "汇报"], triggers=["做PPT大纲", "汇报提纲", "演示结构"],
      description="做汇报演示前使用：先定一句话结论，再排页面大纲与每页要点。",
      body="# 演示大纲\n1. 先写一句话结论：听众听完要记住/决定什么。\n2. 按背景→问题→方案→证据→下一步排页。\n3. 每页一个观点，标题写结论不写主题词。\n4. 数据页注明来源，最后一页给明确请求。"),
 dict(name="resume-polish", category="写作", tags=["简历", "求职"], triggers=["改简历", "优化简历", "简历润色"],
      description="优化简历时使用：把经历改成动作+结果+数字，不编造经历。",
      body="# 简历优化\n1. 每条经历改成：做了什么+用什么方法+结果数字。\n2. 按目标岗位关键词排序，弱相关经历压缩。\n3. 删空话形容词，用事实代替自夸。\n4. 绝不编造公司、学历、项目与数字。"),
 dict(name="summarize-article", category="写作", tags=["总结", "摘要"], triggers=["总结文章", "概括一下", "提炼要点"],
      description="总结长文/报告时使用：给一句话结论、三到五条要点与原文依据。",
      body="# 文章总结\n1. 一句话说清作者结论。\n2. 提炼 3-5 条要点，每条标注原文依据位置。\n3. 区分作者观点与引用数据。\n4. 不加入原文没有的信息，不确定处明说。"),
 dict(name="travel-plan", category="生活", tags=["旅行", "行程"], triggers=["规划旅行", "做行程", "旅游攻略"],
      description="规划旅行行程时使用：按天排路线、交通、预算与备选方案。",
      body="# 旅行规划\n1. 先定天数、预算、同行人体力与必去清单。\n2. 按地理位置聚类排每天路线，少走回头路。\n3. 每段写交通方式与预估时间，留吃饭休息缓冲。\n4. 给雨天/闭馆备选，重要门票提前订并注明。"),
 dict(name="budget-plan", category="生活", tags=["预算", "记账"], triggers=["做预算", "规划开支", "存钱计划"],
      description="做月度预算或存钱计划时使用：先算固定支出，再分配可变开支与储蓄。",
      body="# 预算规划\n1. 列收入与固定支出（房租/还款/订阅），先扣掉。\n2. 剩余按必需/想要/储蓄分配，储蓄先转走再花。\n3. 给每类设上限与提醒阈值。\n4. 月末复盘超支类别，下月只调整一两项。"),
]
BUILTIN_TEMPLATES.extend(NEW_TEMPLATES_V11)
_TRIGGERS_V11 = {
 "code-review": ["审查代码", "看下这段代码", "code review"], "bug-hunt": ["报错了", "程序崩了", "帮我排错"],
 "weekly-report": ["写周报", "工作汇报"], "meeting-notes": ["整理会议记录", "会议纪要"],
 "deep-search": ["调研一下", "对比选型"], "fact-check": ["是真的吗", "核查真伪"],
 "polish-writing": ["润色一下", "改通顺"], "title-maker": ["起个标题", "想标题"],
 "data-cleanup": ["清洗数据", "整理表格"], "chart-picker": ["用什么图表", "选图表"],
 "puppy-release": ["发布新版", "同步GitHub"], "daily-plan": ["安排今天", "今日计划"],
}
for _t in BUILTIN_TEMPLATES:
    _t.setdefault("triggers", _TRIGGERS_V11.get(_t["name"], []))
    _t.setdefault("version", "1.0.0")

# ================= v1.2.0：安全审计 / 触发碰撞 / 路由评测 / 上下文成本 =================
# 思路出处（只学机制、代码自写）：skills.sh 的三方安全审计、skill-gate 的
# 上下文 token 成本与触发碰撞扫描、agent-skill-audit-lite 的只读静态预检
# （curl|sh、eval、凭据路径、字节码）、cloud-platform-skills 的
# should/should-not-trigger 评测门。详见 RESEARCH.md v1.2 追加节。
_AUDIT_RULES = [
    ("high", "pipe-to-shell", re.compile(r"(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba)?sh\b", re.I),
     "下载后直接管道执行 shell（curl|sh），安装前必须人工审查来源"),
    ("high", "credential-path", re.compile(
        r"(\.ssh[/\\]|id_rsa|id_ed25519|\.aws[/\\]credentials|browser.{0,12}cookie|"
        r"Login Data|keychain|\.gnupg)", re.I),
     "涉及凭据/密钥/浏览器 Cookie 路径"),
    ("high", "destructive", re.compile(r"\brm\s+-[a-z]*r[a-z]*f\b|mkfs\b|dd\s+if=", re.I),
     "含破坏性删除/写盘命令"),
    ("medium", "dynamic-exec", re.compile(r"\b(eval|exec)\s*\(|os\.system\s*\(|shell\s*=\s*True"),
     "含动态执行（eval/exec/os.system/shell=True）"),
    ("medium", "chmod-777", re.compile(r"chmod\s+(-R\s+)?777"),
     "chmod 777 过宽权限"),
    ("medium", "env-secret", re.compile(r"(os\.environ|getenv)\b[^\n]{0,40}(KEY|TOKEN|SECRET|PASSWORD)", re.I),
     "读取疑似密钥环境变量"),
    ("medium", "unpinned-npx", re.compile(r"\bnpx\s+(?!-y\s+[\w@./-]+@)[\w@./-]+"),
     "npx 未固定版本，执行内容可能被上游悄悄更换"),
    ("low", "network-call", re.compile(r"\b(curl|wget|requests\.(get|post)|urllib\.request)\b"),
     "含联网调用，确认去向与数据内容"),
]
_ZERO_WIDTH = ["​", "‌", "‍", "﻿"]
_LONG_B64 = re.compile(r"[A-Za-z0-9+/]{200,}={0,2}")

def estimate_tokens(text):
    """上下文成本粗估（诚实标注：启发式，非某模型分词器）。
    中文约 1 字 1 token，英文约 4 字符 1 token。"""
    text = text or ""
    cjk = sum(1 for ch in text if "一" <= ch <= "鿿")
    rest = len(text) - cjk
    return int(round(cjk + rest / 4))

def _audit_text(name, where, text, findings):
    for level, code, pat, msg in _AUDIT_RULES:
        m = pat.search(text)
        if m:
            findings.append({"skill": name, "level": level, "code": code,
                             "where": where, "evidence": m.group(0)[:80],
                             "message": msg})
    if any(z in text for z in _ZERO_WIDTH):
        findings.append({"skill": name, "level": "medium", "code": "zero-width",
                         "where": where, "evidence": "零宽字符",
                         "message": "含零宽 Unicode，可能藏隐藏指令"})
    if _LONG_B64.search(text):
        findings.append({"skill": name, "level": "low", "code": "long-base64",
                         "where": where, "evidence": "≥200 字符 base64 串",
                         "message": "含长 base64 串，确认不是藏起来的载荷"})

def audit_library(self):
    """只读静态审计全库：危险模式 + scripts + 上下文成本。绝不执行被扫代码。"""
    findings, costs = [], []
    for s in self.list():
        _audit_text(s.name, "SKILL.md", s.to_skill_md(), findings)
        d = self._dir(s.name)
        for sub in ("scripts", "references", "assets"):
            folder = d / sub
            if not folder.is_dir():
                continue
            for f in sorted(folder.rglob("*")):
                if not f.is_file():
                    continue
                if f.suffix in (".pyc", ".pyo", ".so", ".dll", ".exe"):
                    findings.append({"skill": s.name, "level": "medium",
                                     "code": "bytecode", "where": f"{sub}/{f.name}",
                                     "evidence": f.suffix,
                                     "message": "含不可审的字节码/二进制，优先要源码"})
                    continue
                try:
                    if f.stat().st_size <= 512 * 1024:
                        _audit_text(s.name, f"{sub}/{f.relative_to(folder)}",
                                    f.read_text(encoding="utf-8", errors="ignore"),
                                    findings)
                except OSError:
                    pass
        if (d / "scripts").is_dir() and any((d / "scripts").iterdir()):
            findings.append({"skill": s.name, "level": "low", "code": "has-scripts",
                             "where": "scripts/", "evidence": "含可执行脚本",
                             "message": "含 scripts，启用前逐个看过再用"})
        costs.append({"name": s.name,
                      "routing_tokens_est": estimate_tokens(
                          f"{s.name} {s.description}"),
                      "body_tokens_est": estimate_tokens(s.body)})
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda x: (order[x["level"]], x["skill"], x["code"]))
    return {"skills": len(costs), "findings": findings,
            "by_level": {lv: sum(1 for f in findings if f["level"] == lv)
                         for lv in ("high", "medium", "low")},
            "routing_tokens_total_est": sum(c["routing_tokens_est"] for c in costs),
            "costs": sorted(costs, key=lambda c: -c["routing_tokens_est"]),
            "note": "静态预检不是安全证明；token 为启发式估算"}

def collisions(self, threshold=0.35):
    """触发碰撞：共享触发词 / description 关键词高度重叠的技能对。"""
    skills = self.list()
    out = []
    for i, a in enumerate(skills):
        for b in skills[i + 1:]:
            shared_trig = sorted({t.lower() for t in a.triggers}
                                 & {t.lower() for t in b.triggers})
            ta, tb = _tokens(a.description), _tokens(b.description)
            jaccard = len(ta & tb) / len(ta | tb) if (ta | tb) else 0.0
            shared_kw = sorted(ta & tb)
            if shared_trig or jaccard >= threshold:
                out.append({"a": a.name, "b": b.name,
                            "shared_triggers": shared_trig,
                            "description_jaccard": round(jaccard, 3),
                            "shared_keywords": shared_kw[:10],
                            "level": "强碰撞" if shared_trig else "可能碰撞"})
    return sorted(out, key=lambda x: (0 if x["shared_triggers"] else 1,
                                      -x["description_jaccard"], x["a"], x["b"]))

def load_eval_cases(path):
    """评测用例：JSON 数组或 JSONL，每条 {text, expect?, not_expect?}。"""
    raw = Path(path).read_text(encoding="utf-8").strip()
    if not raw:
        raise ValueError("评测文件为空")
    if raw.startswith("["):
        cases = json.loads(raw)
    else:
        cases = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if not isinstance(cases, list) or not cases:
        raise ValueError("评测文件需是非空 JSON 数组或 JSONL")
    for i, c in enumerate(cases):
        if not isinstance(c, dict) or not str(c.get("text", "")).strip():
            raise ValueError(f"第 {i + 1} 条用例缺 text")
        if not c.get("expect") and not c.get("not_expect"):
            raise ValueError(f"第 {i + 1} 条用例需 expect 或 not_expect")
    return cases

def run_evals(self, cases, min_score=4):
    """路由评测：expect 应为最高命中，not_expect 不应出现在命中里。
    本地关键词近似，不等于真实模型路由（诚实标注）。"""
    results = []
    for c in cases:
        hits = self.trigger_test(c["text"], min_score=min_score)
        names = [h["name"] for h in hits]
        problems = []
        if c.get("expect") and (not names or names[0] != c["expect"]):
            problems.append(f"期望最高命中 {c['expect']}，实际 {names[0] if names else '无命中'}")
        if c.get("not_expect") and c["not_expect"] in names:
            problems.append(f"不应命中 {c['not_expect']}，却命中了")
        results.append({"text": c["text"], "expect": c.get("expect", ""),
                        "not_expect": c.get("not_expect", ""),
                        "hits": names, "ok": not problems,
                        "problems": problems})
    passed = sum(1 for r in results if r["ok"])
    return {"total": len(results), "passed": passed,
            "pass_rate": round(passed / len(results), 3) if results else 0,
            "results": results,
            "note": "本地关键词路由近似，不等于真实模型选择"}

for _n, _f in [("audit_library", audit_library), ("collisions", collisions),
               ("run_evals", run_evals)]:
    setattr(SkillLibrary, _n, _f)
