# 小狗技能库 puppy-skills

管理你的 AI 技能（Agent Skills）：新建/编辑/分类/标签/全文搜索/收藏/使用统计，
导入导出兼容标准 `SKILL.md` 格式（技能即文件夹），可直接给 Claude Code、Codex、
Cursor 等读 SKILL.md 的工具用，也可一键复制粘贴给任意 AI。无广告、无账号、数据全在本机。

## 用法
```bash
python puppy_skills.py            # 图形界面（首次自动装 12 个内置技能）
python puppy_skills.py list
python puppy_skills.py search 代码 审查
python puppy_skills.py use code-review        # 记录使用并打印技能全文
python puppy_skills.py new my-skill --description "做什么+何时用" --category 编程 --tags a,b --body "..."
python puppy_skills.py export code-review ./     # 导出 zip
python puppy_skills.py import ./some-skill.zip   # 导入文件夹或 zip
python puppy_skills.py stats
```
数据目录：`~/.puppy-skills/`（可用环境变量 `PUPPY_SKILLS_HOME` 改）。
每个技能是 `skills/<name>/SKILL.md`，编辑自动存历史快照到 `history/`。

## 内置技能（自己写的模板，可改可删）
编程：code-review、bug-hunt；办公：weekly-report、meeting-notes；
搜索：deep-search、fact-check；写作：polish-writing、title-maker；
数据：data-cleanup、chart-picker；小狗系列：puppy-release；生活：daily-plan。

## 与小狗系列联动
- 小狗工作台：可把本软件加入模块入口；技能里的 puppy-release 是系列发布流程。
- 小狗 AI：复制技能全文作系统提示词/角色预设；知识库可索引技能文件夹。
- 小狗搜索/浏览器：deep-search、fact-check 技能配合调研。
- 导出 zip 即标准技能包，可放进 `.agents/skills/` 或 `~/.claude/skills/` 被对应工具加载。

## 短板
v1 本地单机：无在线市场/云同步（v1.1 计划技能包订阅源）、无语义搜索（v1.2 向量）、
GUI 未真机验证。路线见 CHANGELOG。
