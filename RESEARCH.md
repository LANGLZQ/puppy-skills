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
