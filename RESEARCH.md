# 调研记录（2026-12-22）
来源：网络横评与 GitHub 项目页（Agent Skills 规范教程、Skill-Hub、skillctl、
MCP 注册表/市场盘点、prompts.chat 与提示词管理工具横评）。
## 逐家抽的优点 → 落地
- Agent Skills 开放标准：技能=文件夹+SKILL.md、name 小写连字符、description 写清
  做什么+何时触发、渐进式披露 → 本软件存储与校验直接按此格式，导出即可被
  Claude Code/Codex/Cursor 等加载。
- Skill-Hub（367 技能/12 分类/可视化管理/zip 导入）：分类体系、索引搜索、zip 包
  → 分类+标签+全文搜索、zip 导入导出。
- skillctl：同步/安装到各工具技能目录、只动自己装的 → 导出目录可放
  .agents/skills 或 ~/.claude/skills（README 说明）；不自动改用户其他目录。
- MCP 注册表/市场（官方 Registry、Glama 质量分级、PulseMCP 人工审核）：
  发现与信任分级重要 → v1 只做本地库不冒充市场，路线图加订阅源并标注来源。
- prompts.chat（分类/标签/搜索/版本/自托管私有库）与 Open Prompt Manager
  （本地存储、JSON 导入导出）：私有本地优先、版本记录 → 数据全本机、
  编辑历史快照、收藏与使用统计。
不学：付费上架、广告、账号绑定、云端强制同步。

## v1.1.0 追加调研（2026-12-22，网络+GitHub，逐家列）
只学优点与格式思路，模板全部自写不抄他人技能内容；出处保留如下，许可证：所查仓库多为
MIT/Apache-2.0，本软件未复制其技能文本，仅借鉴机制与规范约束。
- mattpocock/skills（GitHub，MIT）：小而可组合的工程技能、user-invoked 与 model-invoked
  区分、description 即触发条件、按 engineering/productivity 分组 → 落地：模板按分类分组、
  每个模板 description 写清何时用并配 triggers。没做：插件市场分发、setup 配置流程。
- obra/superpowers（GitHub，MIT）：可组合技能框架、技能自动触发、流程纪律
  （先设计/计划/测试再实现）→ 落地：新增 test-first 等流程型自写模板、触发词测试验证命中。
  没做：SessionStart hook 强制注入、多 harness 插件安装。
- Agent Skills 规范 agentskills.io（开放标准）：name 1-64 小写连字符且须与文件夹同名、
  description 1-1024 写做什么+何时用、compatibility ≤500、正文建议 ≤500 行、
  scripts/references/assets 目录约定、渐进式披露 → 落地：validate 校验规则逐条对应。
  没做：allowed-tools 的实际权限执行（仅识别字段不警告）。
- anthropics/skills（GitHub，示例多 Apache-2.0）：官方示例库、template 模板、按
  创意/开发/企业/文档分类 → 落地：内置模板库 templates/template-install 与分类扩充。
  没做：复制其文档技能（docx/pdf 等）内容、plugin marketplace 上架。
- vercel-labs/skills + skills.sh（GitHub，MIT）：npx skills add/list/remove/update/init、
  skills-lock.json 记录版本与哈希、本地路径安装 → 落地：install/installed/uninstall/
  rollback 与 installed.json 版本记录、install --check 升级提示。
  没做：在线目录搜索、遥测、多 agent 目标目录自动分发、哈希锁文件校验。
- addyosmani/agent-skills（GitHub，MIT）：结构校验（frontmatter/命名/章节）+
  触发路由评测（正例应命中、负例不应误命中、描述碰撞检查）→ 落地：validate 分级清单 +
  trigger-test 话术命中打分。没做：行为级 eval（需真模型）、描述碰撞自动检测。
不学：付费上架、广告、账号绑定、云端强制同步、遥测。

## v1.2.0 追加调研（2026-12-22 晚上轮：审计/碰撞/评测，网络+GitHub 逐家列）
只学机制、代码自写，不抄技能内容；出处如下。
- skills.sh / vercel-labs/skills（MIT）：目录+CLI、每技能三方自动安全审计
  （Gen/Socket/Snyk）、check/update/remove → 本地 audit 静态预检分级。
  没做：在线目录、第三方审计服务、遥测。
- skill-gate 扫描报告（ClawdBytes 2026-12-21）：装满技能每轮多耗约 14600
  tokens、触发碰撞成对出现（30 对共享触发词）→ 上下文成本估算 +
  collisions 碰撞检测。没做：真实分词器精确计数（启发式估算并标注）。
- agent-skill-audit-lite（MIT，dev.to）：只读不执行、查 curl|sh、eval/exec、
  未固定 npx、凭据路径、.pyc 字节码 → audit 规则集逐类对应自写。
  没做：付费人工审计、沙箱动态分析。
- mchittineni/cloud-platform-skills（GitHub）：每技能 ≥3 should-trigger +
  ≥2 should-not-trigger 评测门 CI、8 点合规检查 → eval 用例格式与通过率。
  没做：模型打分评测、CI 集成（本地命令可自行接 CI）。
- Agensi 技能安全检查器：零宽字符、长 base64、提示注入短语、脚本大小
  → 零宽/长 base64 规则。没做：上架审核、付费市场。
- ai-agent-skills / Skild（包管理器）：shelves 分类、sync 多平台
  → 本轮不做多平台同步（避免擅自改用户其他工具目录），路线再议。
不学：付费上架、广告、账号绑定、云端强制同步、遥测。

## v1.3.0 追加调研（2026-12-23 B组：工程技能包/流水线/质量检查，browser.search 网络+GitHub 公开资料）
只学思路、模板文字全部自写并署名灵感来源，未复制任何技能原文（两项目均为 MIT，仍不取原文）。
| 软件 | 抽什么优点 → 实现了什么 |
|---|---|
| mattpocock/skills（MIT） | 小而可组合的工程技能治四大失败模式：需求不对齐→grill 拷问对齐、代码不工作→tdd 红绿重构+diagnose 诊断循环（复现→缩小→假设→验证→回归）、代码变泥球→架构/审查、user-invoked 与 model-invoked 区分、description 即触发条件 → 自写 req-grill/tdd-loop/diagnose-loop/review-two-axis/retro-notes 等模板，description 写何时用+触发词。没做：插件市场分发、setup 配置流程、issue tracker 联动 |
| obra/superpowers（MIT） | 流程纪律技能链：brainstorm→plan（小步任务）→TDD→code review→verification-before-completion，技能按阶段自动串联、产出物（设计文档/计划）传递、没验证不许宣称完成 → 组合流水线 feature/bugfix/quick 三条、阶段产出物注入、verify-done 模板。没做：SessionStart hook 强制注入、多 harness 插件安装、subagent 调度（本软件只生成/串联提示，接执行器才真跑） |
落地：skillcore/packs.py（ENGINEERING_TEMPLATES 8 条/PIPELINES/run_pipeline/quality_check）+ CLI/GUI。
质量检查对应两家共同点「description 即触发条件、步骤可执行」：触发词/描述/步骤/产出/验收 8 项评分。
诚实短板：流水线无内置大模型（无执行器时只是提示包）；质量分启发式非真实路由评测；
模板是通用工程流程，不含各语言/框架专项技能。
