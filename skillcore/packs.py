"""小狗技能库 v1.3.0 新增：中文工程技能包 + 技能组合流水线 + 质量检查（独立新模块）。

思路出处（只学思路，模板文字全部自写，详见 RESEARCH.md 2026-12-23 节）：
- mattpocock/skills（MIT）：小而可组合的工程技能——先拷问需求对齐、TDD 红绿重构、
  诊断循环（复现→缩小→假设→验证→回归）、双轴审查；
- obra/superpowers（MIT）：流程纪律——头脑风暴→计划→TDD→审查→完成验证，
  技能按阶段串联、产出物传递、没验证不许宣称完成。
本模块不复制上述项目的任何技能原文；每条模板末尾标注灵感来源。
纯标准库，无广告。
"""
import re

from .core import Skill

# ================= 自写中文工程技能模板（8 个） =================
# 每条：description 写清「做什么+何时用」、triggers 触发词、正文含步骤/产出物/验收，
# 这样既能被 trigger-test 命中，也能通过本模块 quality_check 高分。
ENGINEERING_TEMPLATES = [
    dict(name="req-grill", category="编程", tags=["需求", "对齐", "拷问"],
         triggers=["拷问需求", "需求对齐", "先问清楚", "grill"],
         description="准备动手做新功能或改方案时使用：逐个拷问关键决策，把含糊需求问成可验收的共识，避免做错方向。",
         body=("# 需求拷问\n"
               "## 步骤\n"
               "1. 先复述你理解的目标与不做的范围，请对方纠正。\n"
               "2. 沿决策树逐个提问：用户是谁、成功长什么样、边界与异常、数据从哪来、"
               "性能与兼容要求、时间与取舍；一次只问一个，并给出你的推荐答案。\n"
               "3. 能从代码/文档查到的先自己查，不拿来问人。\n"
               "4. 每个决定当场记一句结论与理由，术语统一成一份小词表。\n"
               "## 产出物\n"
               "- 决策清单：问题 → 结论 → 理由；未决项单独列出并标负责人。\n"
               "## 验收\n"
               "- 对方确认「就按这个做」；每个含糊词（快、好用、智能）都换成了可测标准。\n"
               "（灵感来源：mattpocock/skills 的需求拷问思路，文字自写）")),
    dict(name="spec-write", category="编程", tags=["规格", "文档", "需求"],
         triggers=["写规格", "写spec", "需求文档", "规格说明"],
         description="需求拷问对齐后写规格时使用：把共识写成一页规格说明，作为实现与审查的共同依据。",
         body=("# 规格说明\n"
               "## 步骤\n"
               "1. 写清背景与目标（一句话能说清解决谁的什么问题）。\n"
               "2. 列功能需求与明确不做项，逐条编号，方便审查时对照。\n"
               "3. 写接口/数据格式与异常处理约定，举正反例。\n"
               "4. 定验收标准：每条需求对应一个可观察的验证方法。\n"
               "## 产出物\n"
               "- 一页规格：目标/范围/需求编号/接口约定/验收标准。\n"
               "## 验收\n"
               "- 没参与讨论的人读完能说清要做什么、不做什么、怎么算做完。\n"
               "（灵感来源：superpowers 先设计后实现的流程纪律，文字自写）")),
    dict(name="plan-slices", category="编程", tags=["计划", "拆解", "任务"],
         triggers=["拆计划", "写计划", "任务拆解", "实施计划"],
         description="规格定稿、准备实现时使用：把工作拆成小步可验证的纵向切片，每步有文件与验证方法。",
         body=("# 计划拆解\n"
               "## 步骤\n"
               "1. 按纵向切片拆：每片从入口到结果完整走通，而不是先写完所有底层。\n"
               "2. 每步写清：改哪些文件、做什么、怎么验证（命令或观察点）。\n"
               "3. 标依赖顺序；能并行的标出来；风险大的先做。\n"
               "4. 每步控制在一次专注能做完的大小，做不完就再拆。\n"
               "## 产出物\n"
               "- 有序任务清单：步骤/文件/验证/依赖。\n"
               "## 验收\n"
               "- 照着清单一步步做不需要再做设计决策；每步都有明确完成信号。\n"
               "（灵感来源：superpowers 的小步计划思路，文字自写）")),
    dict(name="tdd-loop", category="编程", tags=["测试", "TDD", "红绿重构"],
         triggers=["TDD", "红绿重构", "测试驱动", "先写失败测试"],
         description="实现功能或修 bug 时使用：红（先写失败测试）→绿（最小实现）→重构，一次一个纵向切片。",
         body=("# TDD 循环\n"
               "## 步骤\n"
               "1. 选一个最小行为，写测试并亲眼看它失败，确认失败原因正是功能缺失。\n"
               "2. 写刚好让测试通过的最小实现，不顺手加功能。\n"
               "3. 测试全绿后重构命名与结构，每改一小步就跑测试。\n"
               "4. 修 bug 时先写能复现 bug 的测试，再修到绿。\n"
               "## 产出物\n"
               "- 每个行为一个测试 + 最小实现；测试名写清行为而非实现细节。\n"
               "## 验收\n"
               "- 新测试先红后绿有记录；全套测试通过；没有为凑覆盖率写的空测试。\n"
               "（灵感来源：mattpocock/skills 与 superpowers 的 TDD 纪律，文字自写）")),
    dict(name="diagnose-loop", category="编程", tags=["诊断", "调试", "根因"],
         triggers=["诊断bug", "定位根因", "系统排查", "难查的bug"],
         description="遇到难查的 bug 或性能回退时使用：复现→缩小→假设→验证→修复→回归，不靠乱改碰运气。",
         body=("# 诊断循环\n"
               "## 步骤\n"
               "1. 先建一个能稳定变红的复现：最小输入、固定环境、记录报错原文。\n"
               "2. 二分缩小：输入、代码路径、环境逐个排除，缩小到最小触发条件。\n"
               "3. 列 2-3 个根因假设，按可能性排序，逐个用最小实验验证。\n"
               "4. 修根因不修表象；修完补回归测试，并把复现脚本留档。\n"
               "## 产出物\n"
               "- 复现步骤、根因一句话、修复说明、回归测试。\n"
               "## 验收\n"
               "- 复现用例由红转绿；能说清为什么之前会坏、为什么现在不会。\n"
               "（灵感来源：mattpocock/skills 的诊断循环思路，文字自写）")),
    dict(name="review-two-axis", category="编程", tags=["审查", "代码", "双轴"],
         triggers=["双轴审查", "审查改动", "code review", "评审代码"],
         description="准备提交或合并改动时使用：分「合规格」与「代码质量」两轴审查，问题按严重程度分级。",
         body=("# 双轴审查\n"
               "## 步骤\n"
               "1. 规格轴：逐条对照规格/需求编号，查漏做、多做、做偏。\n"
               "2. 质量轴：查边界与空值、错误处理、安全（注入/权限/密钥）、"
               "并发、性能热点、命名与重复。\n"
               "3. 每条问题给位置、影响、改法；分阻断/重要/建议三级。\n"
               "4. 没问题也要写明查过什么，不只说通过。\n"
               "## 产出物\n"
               "- 分级问题清单（规格轴/质量轴分开列）+ 结论（可合并/改完再看）。\n"
               "## 验收\n"
               "- 阻断项清零或有明确豁免理由；审查结论可被第三人复核。\n"
               "（灵感来源：mattpocock/skills 与 superpowers 的审查思路，文字自写）")),
    dict(name="verify-done", category="编程", tags=["验证", "完成", "自检"],
         triggers=["验证完成", "自检", "确认做完", "完成检查"],
         description="准备宣称做完或交付时使用：真跑一遍功能与测试，用证据而不是感觉确认完成。",
         body=("# 完成验证\n"
               "## 步骤\n"
               "1. 列验收清单：规格每条对应一个验证动作。\n"
               "2. 像真实用户一样真用一遍：正常路径、边界、异常输入各至少一次。\n"
               "3. 跑全套测试并记录结果数字，不只跑改动相关的。\n"
               "4. 发现的问题当场修并重验；修不了的诚实写进不足清单。\n"
               "## 产出物\n"
               "- 验证记录：查了什么、结果如何、测试总数与通过数、已知不足。\n"
               "## 验收\n"
               "- 每条验收都有证据（输出/截图/测试结果）；没有「应该没问题」。\n"
               "（灵感来源：superpowers 的完成前验证纪律，文字自写）")),
    dict(name="retro-notes", category="编程", tags=["复盘", "经验", "沉淀"],
         triggers=["复盘", "经验总结", "事后总结", "retro"],
         description="一轮工作结束或出事故后复盘时使用：沉淀做对了什么、踩了什么坑、下次改哪一条规则。",
         body=("# 复盘沉淀\n"
               "## 步骤\n"
               "1. 还原时间线：目标、实际发生、偏差在哪一步出现。\n"
               "2. 分开写：做对的（保留）、踩坑的（根因）、运气成分（别当能力）。\n"
               "3. 每条教训落成一条可执行规则：下次在什么时机、做什么检查。\n"
               "4. 规则写进技能/清单/记忆，而不是只留在聊天里。\n"
               "## 产出物\n"
               "- 复盘一页：时间线/做对/踩坑/新规则清单。\n"
               "## 验收\n"
               "- 至少一条规则真正改了后续流程；同样的坑有防再发措施。\n"
               "（灵感来源：工程复盘通用实践与上述技能集的沉淀思路，文字自写）")),
]

TEMPLATE_BY_NAME = {t["name"]: t for t in ENGINEERING_TEMPLATES}


def install_engineering_pack(lib, overwrite=False):
    """把工程技能包装进技能库；已存在默认跳过，overwrite 覆盖（保留收藏/统计）。"""
    installed, skipped = [], []
    for t in ENGINEERING_TEMPLATES:
        if lib.exists(t["name"]) and not overwrite:
            skipped.append(t["name"])
            continue
        lib.save(Skill(**t), snapshot=False)
        register = getattr(lib, "_register", None)
        if register is not None:
            register(t["name"], t.get("version", "1.0.0"), "工程技能包v1.3")
        installed.append(t["name"])
    return {"installed": installed, "skipped": skipped}


# ================= 技能组合流水线（superpowers 阶段串联思路） =================
# 每阶段：stage 阶段名 / skill 技能名 / output 本阶段产出物 / input_from 取哪阶段产出
PIPELINES = {
    "feature-flow": {
        "description": "新功能全流程：拷问→规格→计划→TDD→审查→验证→复盘",
        "stages": [
            {"stage": "需求拷问", "skill": "req-grill", "output": "决策清单", "input_from": ""},
            {"stage": "规格说明", "skill": "spec-write", "output": "一页规格", "input_from": "需求拷问"},
            {"stage": "计划拆解", "skill": "plan-slices", "output": "任务清单", "input_from": "规格说明"},
            {"stage": "TDD实现", "skill": "tdd-loop", "output": "代码与测试", "input_from": "计划拆解"},
            {"stage": "双轴审查", "skill": "review-two-axis", "output": "分级问题清单", "input_from": "TDD实现"},
            {"stage": "完成验证", "skill": "verify-done", "output": "验证记录", "input_from": "双轴审查"},
            {"stage": "复盘沉淀", "skill": "retro-notes", "output": "复盘一页", "input_from": "完成验证"},
        ],
    },
    "bugfix-flow": {
        "description": "修 bug 流程：诊断→TDD→审查→验证",
        "stages": [
            {"stage": "诊断定位", "skill": "diagnose-loop", "output": "根因与复现", "input_from": ""},
            {"stage": "TDD修复", "skill": "tdd-loop", "output": "回归测试与修复", "input_from": "诊断定位"},
            {"stage": "双轴审查", "skill": "review-two-axis", "output": "分级问题清单", "input_from": "TDD修复"},
            {"stage": "完成验证", "skill": "verify-done", "output": "验证记录", "input_from": "双轴审查"},
        ],
    },
    "quick-flow": {
        "description": "小改动快流程：计划→TDD→验证",
        "stages": [
            {"stage": "计划拆解", "skill": "plan-slices", "output": "任务清单", "input_from": ""},
            {"stage": "TDD实现", "skill": "tdd-loop", "output": "代码与测试", "input_from": "计划拆解"},
            {"stage": "完成验证", "skill": "verify-done", "output": "验证记录", "input_from": "TDD实现"},
        ],
    },
}


def list_pipelines():
    return {name: {"description": p["description"],
                   "stages": [s["stage"] for s in p["stages"]]}
            for name, p in PIPELINES.items()}


def _skill_body(lib, name):
    """优先用库里已装版本（用户可能改过），没装则用内置模板原文。"""
    if lib is not None and lib.exists(name):
        return lib.get(name).body, "技能库"
    t = TEMPLATE_BY_NAME.get(name)
    if t:
        return t["body"], "内置模板（未安装）"
    return "", "缺失"


def build_stage_prompt(lib, pipeline_name, stage, topic, artifacts=None):
    """拼单个阶段的执行提示：技能正文 + 主题 + 上一阶段产出物（传递）。"""
    artifacts = artifacts or {}
    body, source = _skill_body(lib, stage["skill"])
    lines = [f"# 流水线 {pipeline_name} · 阶段「{stage['stage']}」",
             f"主题：{topic}", f"使用技能：{stage['skill']}（{source}）", ""]
    if stage.get("input_from"):
        prev = artifacts.get(stage["input_from"], "")
        lines.append(f"## 上一阶段产出物（{stage['input_from']}）")
        lines.append(prev.strip() if prev.strip()
                     else "（尚未提供——先完成上一阶段，或把产出物贴在这里）")
        lines.append("")
    lines.append("## 技能说明")
    lines.append(body or f"（技能 {stage['skill']} 缺失：先装工程技能包）")
    lines.append("")
    lines.append(f"## 本阶段要交的产出物：{stage['output']}")
    return "\n".join(lines)


def build_pipeline(lib, pipeline_name, topic, artifacts=None):
    """生成整条流水线的阶段提示包（Markdown），产出物按阶段传递。"""
    if pipeline_name not in PIPELINES:
        raise ValueError(f"没有这条流水线：{pipeline_name}"
                         f"（可选：{', '.join(PIPELINES)}）")
    topic = str(topic or "").strip()
    if not topic:
        raise ValueError("主题不能为空")
    p = PIPELINES[pipeline_name]
    parts = [f"# 流水线 {pipeline_name}：{p['description']}",
             f"主题：{topic}",
             "用法：按阶段顺序把每段提示交给 AI 执行，把产出物填回下一阶段；"
             "或用 run_pipeline 接执行器自动串。", ""]
    for i, stage in enumerate(p["stages"], 1):
        parts.append(f"---\n\n## 第 {i}/{len(p['stages'])} 阶段：{stage['stage']}\n")
        parts.append(build_stage_prompt(lib, pipeline_name, stage, topic, artifacts))
        parts.append("")
    return "\n".join(parts)


def run_pipeline(lib, pipeline_name, topic, executor=None, artifacts=None):
    """串行跑流水线：每阶段产出物自动传给下一阶段。

    executor(stage_dict, prompt) -> str：接真模型/外部工具时传入；
    不传则只生成提示包、产出物标「待执行」（诚实标注：本软件不内置大模型）。
    返回 {pipeline, topic, stages:[{stage, skill, status, prompt, artifact}]}。
    """
    if pipeline_name not in PIPELINES:
        raise ValueError(f"没有这条流水线：{pipeline_name}"
                         f"（可选：{', '.join(PIPELINES)}）")
    topic = str(topic or "").strip()
    if not topic:
        raise ValueError("主题不能为空")
    artifacts = dict(artifacts or {})
    results = []
    for stage in PIPELINES[pipeline_name]["stages"]:
        prompt = build_stage_prompt(lib, pipeline_name, stage, topic, artifacts)
        if executor is None:
            results.append({"stage": stage["stage"], "skill": stage["skill"],
                            "status": "待执行", "prompt": prompt, "artifact": ""})
            continue
        try:
            artifact = str(executor(stage, prompt) or "")
            if not artifact.strip():
                raise RuntimeError("执行器返回空产出物")
            artifacts[stage["stage"]] = artifact
            results.append({"stage": stage["stage"], "skill": stage["skill"],
                            "status": "done", "prompt": prompt,
                            "artifact": artifact})
        except Exception as e:
            results.append({"stage": stage["stage"], "skill": stage["skill"],
                            "status": "failed", "prompt": prompt,
                            "artifact": "", "error": str(e)})
            break  # 前一阶段失败不硬闯下一阶段
    return {"pipeline": pipeline_name, "topic": topic, "stages": results,
            "artifacts": artifacts}


# ================= 技能质量检查 =================
def quality_check(skill):
    """给一个技能打分（0-100）：触发词/描述/步骤完整性等确定性规则。

    skill 可为 Skill 对象或 dict。返回 {name, score, grade, checks, issues}。
    这是启发式自检，不等于真实模型路由效果（诚实标注）。
    """
    get = (lambda k: getattr(skill, k, "")) if not isinstance(skill, dict) \
        else (lambda k: skill.get(k, ""))
    name = str(get("name") or "")
    desc = str(get("description") or "")
    body = str(get("body") or "")
    triggers = list(get("triggers") or [])
    tags = list(get("tags") or [])
    checks, issues = [], []

    def add(label, ok, points, hint):
        checks.append({"check": label, "ok": bool(ok),
                       "points": points if ok else 0, "max": points})
        if not ok:
            issues.append(hint)

    add("名称合规", bool(re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", name)), 10,
        "名称应为小写字母/数字/单连字符")
    add("描述够长", len(desc) >= 20, 15,
        "description 太短，写清做什么（≥20 字）")
    add("描述写何时用", any(w in desc for w in ("时使用", "时用", "之前", "之后", "遇到")), 15,
        "description 没写何时触发（如「…时使用」），模型难路由")
    add("有触发词", len(triggers) >= 2, 15,
        "触发词少于 2 个，补用户真会说的话术")
    add("有标签", len(tags) >= 1, 5, "补 1-3 个标签方便分类检索")
    steps = len(re.findall(r"(?m)^\s*\d+[.、)]", body))
    add("步骤完整", steps >= 3, 20,
        f"正文编号步骤只有 {steps} 步，建议 ≥3 步可执行步骤")
    add("有产出物", "产出" in body, 10, "正文没写产出物，做完交什么不清楚")
    add("有验收", any(w in body for w in ("验收", "验证", "检查")), 10,
        "正文没写验收/验证标准")
    score = sum(c["points"] for c in checks)
    grade = "优" if score >= 85 else "良" if score >= 65 else "待改进"
    return {"name": name, "score": score, "grade": grade,
            "checks": checks, "issues": issues}


def quality_report(lib):
    """全库质量报告：按分数升序（最差在前，先改它们）。"""
    rows = [quality_check(s) for s in lib.list()]
    rows.sort(key=lambda r: (r["score"], r["name"]))
    avg = round(sum(r["score"] for r in rows) / len(rows), 1) if rows else 0
    return {"total": len(rows), "average": avg, "skills": rows,
            "note": "启发式规则评分，不等于真实模型路由效果"}
