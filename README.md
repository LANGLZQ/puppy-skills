# 小狗技能库 puppy-skills v1.3.0

管理你的 AI 技能（Agent Skills）：新建/编辑/分类/标签/全文搜索/收藏/使用统计，
导入导出兼容标准 `SKILL.md` 格式（技能即文件夹），可直接给 Claude Code、Codex、
Cursor 等读 SKILL.md 的工具用，也可一键复制粘贴给任意 AI。无广告、无账号、数据全在本机。

v1.2.0 新增：全库安全审计（只读静态预检+上下文成本估算）、触发碰撞检测、
路由评测（expect/not_expect 用例批量跑）。
v1.1.0：技能包格式校验、22 个自写模板、本地安装/卸载/版本/回滚、触发词测试。

## 用法
```bash
python puppy_skills.py            # 图形界面（首次自动装 22 个内置技能）
python puppy_skills.py list
python puppy_skills.py search 代码 审查
python puppy_skills.py use code-review        # 记录使用并打印技能全文
python puppy_skills.py new my-skill --description "做什么+何时用" --category 编程 --tags a,b --triggers "触发词1,触发词2" --body "..."
python puppy_skills.py export code-review ./     # 导出 zip
python puppy_skills.py import ./some-skill.zip   # 导入文件夹或 zip
python puppy_skills.py stats
# v1.1 技能包管理
python puppy_skills.py validate ./some-skill        # 校验格式（文件夹/zip/SKILL.md，--json 输出，有错误退出码2）
python puppy_skills.py install ./some-skill.zip     # 安装到本地库（先校验；重名拒绝，--overwrite 覆盖升级）
python puppy_skills.py install --check ./some-skill # 只比对版本，给升级/降级提示不安装
python puppy_skills.py installed                    # 已装列表：版本/来源/上一版/可否回滚
python puppy_skills.py rollback my-skill            # 回滚到上一版（覆盖安装时自动备份）
python puppy_skills.py uninstall my-skill --yes     # 卸载（必须确认；备份与历史保留）
python puppy_skills.py templates                    # 列出内置模板及已装状态
python puppy_skills.py template-install             # 补装未装的内置模板（老库升级用）
python puppy_skills.py trigger-test "帮我审查代码"   # 测这句话命中哪些技能（分数/触发词/关键词）
# v1.2 审计/碰撞/评测
python puppy_skills.py audit            # 全库安全审计+路由上下文成本（--strict 有high退出2）
python puppy_skills.py collisions       # 触发碰撞：共享触发词/描述重叠成对列出
python puppy_skills.py eval evals.json  # 路由评测 [{"text":"…","expect":"code-review"}]
```
数据目录：`~/.puppy-skills/`（可用环境变量 `PUPPY_SKILLS_HOME` 改）。
每个技能是 `skills/<name>/SKILL.md`，编辑自动存历史快照到 `history/`；
安装记录在 `installed.json`，覆盖安装前的旧版备份在 `backups/<name>/`。
安装保留包内 `references/`、`scripts/` 等附带文件；zip 路径穿越/符号链接/超大包会被拒绝。
含 `scripts/` 的包校验会警告，安装前请人工审查脚本。

## 校验规则（按 Agent Skills 规范）
错误：缺 SKILL.md/frontmatter、name 或 description 缺失、name 不合规（小写/数字/单连字符、
≤64 字符、须与文件夹名一致）、description >1024 字符、正文为空、zip 穿越、包内重名。
警告：description 太短/没写何时触发、没 tags/triggers、正文 >500 行、未知字段、
版本非 x.y.z、非常规目录、含 scripts 需审查等。

## 触发词测试
技能可在 frontmatter 写 `triggers: 审查代码, code review`（GUI/CLI 均可编辑）。
测试按显式触发词（权重最高）+ 标签 + 名称 + description 关键词重叠打分，
分强命中/可能命中；这是本地关键词近似，不等于真实模型路由。

## 内置技能（自己写的模板，可改可删，共 22 个）
编程：code-review、bug-hunt、test-first、git-commit-helper、regex-helper；
办公：weekly-report、meeting-notes、email-reply、ppt-outline；
搜索：deep-search、fact-check；写作：polish-writing、title-maker、resume-polish、summarize-article；
数据：data-cleanup、chart-picker、sql-helper；小狗系列：puppy-release；
生活：daily-plan、travel-plan、budget-plan。

## 与小狗系列联动
- 小狗工作台：可把本软件加入模块入口；技能里的 puppy-release 是系列发布流程。
- 小狗 AI：复制技能全文作系统提示词/角色预设；知识库可索引技能文件夹。
- 小狗搜索/浏览器：deep-search、fact-check 技能配合调研。
- 导出 zip 即标准技能包，可放进 `.agents/skills/` 或 `~/.claude/skills/` 被对应工具加载。

## 短板
本地单机：无在线市场/云同步/订阅源自动更新（升级靠手动拿新包 install --check）、
无语义搜索与真实模型路由评测（触发词/评测只是关键词打分）、安全审计是静态预检
不是安全证明、token 成本为启发式估算、frontmatter 只解析顶层 key: value
（嵌套 metadata 不完整解析）、GUI 仅 Xvfb 冒烟未真机验证。路线见 CHANGELOG。

## 工程技能包 / 流水线 / 质量检查（v1.3）
```bash
python puppy_skills.py pack list                 # 8 个自写中文工程技能（需求拷问/规格/计划/TDD/诊断/双轴审查/验证/复盘）
python puppy_skills.py pack install              # 装进技能库（已装跳过，--overwrite 覆盖）
python puppy_skills.py pipeline list             # feature-flow / bugfix-flow / quick-flow
python puppy_skills.py pipeline show feature-flow --topic "加导出功能" --out flow.md
python puppy_skills.py quality                   # 全库质量评分（最差在前）
python puppy_skills.py quality req-grill         # 单个技能评分与待改进项
```
流水线按阶段串联技能、产出物传递：拷问→规格→计划→TDD→审查→验证→复盘，
生成提示包逐段交给任意 AI 执行；代码里 `run_pipeline(lib, name, topic, executor=...)`
可接真模型自动串。模板文字全部自写，灵感来源署名在每条模板末尾
（mattpocock/skills、obra/superpowers 的流程思路）。GUI 底部有对应按钮组。
质量分是启发式规则（触发词/描述/步骤/产出/验收），不等于真实模型路由效果。
