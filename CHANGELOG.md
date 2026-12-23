# 更新记录
## v1.2.0（2026-12-22 晚上轮）
- 安全审计 audit：全库只读静态预检（绝不执行被扫代码）——curl|sh 管道执行、
  凭据/Cookie 路径、破坏性命令、eval/exec/shell=True、chmod 777、密钥环境
  变量、未固定版本 npx、联网调用、零宽字符、长 base64、字节码/二进制、
  scripts 提示；high/medium/low 分级，--json，--strict 有 high 退出码 2。
- 上下文成本：估算每个技能 name+description 的路由 token 与全库每轮总成本
  （启发式估算，诚实标注非分词器精确值），audit 一并报告。
- 触发碰撞 collisions：共享触发词（强碰撞）与 description 关键词
  Jaccard 重叠（可能碰撞）成对列出，--threshold 可调。
- 路由评测 eval：JSON/JSONL 用例 {text, expect, not_expect} 批量跑
  should/should-not-trigger，通过率与失败原因逐条列，有失败退出码 1。
- GUI 触发词测试组新增「安全审计」「触发碰撞」按钮，标题升 v1.2.0。
- 测试 18 → 24。路线：v1.3 订阅源更新+语义搜索 → v1.4 工作台内嵌+安卓。
## v1.0.0
- 技能管理：新建/编辑/删除/分类/标签/全文搜索/收藏/使用统计/历史版本快照
- 12 个内置实用技能模板（编程/办公/搜索/写作/数据/小狗系列/生活）
- 导入导出：文件夹/zip，兼容 Agent Skills 的 SKILL.md 格式，防 zip 路径穿越
- tkinter GUI（搜索/分类/编辑/复制使用/导入导出/深浅色）+ CLI 全套
- 路线：v1.1 订阅源更新技能包 → v1.2 语义搜索 → v1.3 工作台内嵌+安卓
## v1.1.0（2026-12-22）
- 技能包格式校验 validate：SKILL.md frontmatter（name/description 必填、命名规范、
  长度、name 与文件夹一致）+ 目录结构 + zip 安全，问题清单错误/警告分级，--json，错误退出码 2
- 模板库扩充：新增 10 个自写模板（test-first/git-commit-helper/regex-helper/sql-helper/
  email-reply/ppt-outline/resume-polish/summarize-article/travel-plan/budget-plan），共 22 个，
  全部带 triggers 触发词；templates/template-install 可补装到老库
- 本地安装/卸载/版本：install（文件夹/zip，先校验、重名拒绝、--overwrite 覆盖升级自动备份、
  保留收藏/使用统计与附带文件、防 zip 穿越/符号链接/超大包）、install --check 升级提示、
  installed 已装列表（版本/来源/上一版/可否回滚，记录 installed.json）、
  rollback 回滚上一版、uninstall 需 --yes 确认
- 触发词测试 trigger-test：话术 → 命中技能与分数（triggers+标签+名称+description 关键词），
  CLI+GUI 均可测；new/edit/GUI 支持编辑 triggers
- GUI 分组工具栏（浏览/技能/技能包/触发词测试），新增校验/安装/已装/卸载/回滚/模板库入口
- 路线：v1.2 订阅源更新+语义搜索 → v1.3 工作台内嵌+安卓
