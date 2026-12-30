# Skills

个人 Agent Skills 集合,适用于 Claude Code 及其他支持 [Agent Skills](https://skills.sh) 规范的 AI 编码工具。

## 安装

```bash
npx skills add StreetCornelia/skills
```

## Skills 列表

### [spotify](spotify/SKILL.md) — Spotify 控制

在 macOS 上用 [spcli](https://github.com/StreetCornelia/spotify-cli) 控制 Spotify 播放、搜索音乐、切换设备和管理歌单。请先安装 Spotify 桌面版并登录。Skill 会检查 `spcli` 是否已安装，缺少时通过 Homebrew 安装 `StreetCornelia/tap/spcli`。

### [project-development](project-development/SKILL.md) — 项目工程实施

用于工程实施、编码、协议接入、排障和交付验证。自由讨论和方案探索无需预先加载。

### [project-review](project-review/SKILL.md) — 独立项目审核

主会话按需要选择视角，委托独立审核者显式加载 `$project-review`。各自只读核对并回报，允许零发现。分歧可以交流，主会话负责最终判断。触发与委托由宿主协作规则管理。参见[验证说明](tests/project-development/README.md)。

### steelman — 双向钢人论证

面临选择、决策,或想深度检验一个想法时,不直接给答案,而是分两轮走完一个结构化的论证流程:

1. **问题重述**:用最完整、最有力的方式重述你真正想解决的问题(字面问题往往不是真正的问题)
2. **双向钢人**:分别为支持和反对你当前想法的一方,给出各自最强的论证——强到持该立场的人会觉得被公正代表
3. **分歧与关键变量**:点破双方真正的分歧(通常在价值排序、风险偏好或假设,而非事实),列出最可能翻转结论的关键变量
4. **唯一的关键问题**:只问一个信息增益最大的问题,等你回答后,才给出明确判断、理由和可执行的下一步行动

适合"要不要 / 该不该 / A 还是 B / 这个想法靠谱吗"这类带倾向的决策场景。涉及不可逆决策时,会在行动步骤里强制加入低成本的可逆验证。

### speak-human — 说人话

调用它等于说"上一条重写"。一套工具无关的输出规则:先结论后理由,每个判断句要能指向可核对的来源(命令输出、某文件某行、对方原话),指不出来就标"推测",比喻不许出现在论证位置。默认动作是按规则重写刚才那段并输出可直接用的版本,不输出"我改了哪几处"。

自己手写的"说人话"提示词通常是一张禁词表,而禁词表同义替换就能绕过:封了"咬出"换成"逼出",封了"税"换成"成本代价",规则没被违反,毛病还在。[speak-human/assets/rules.md](speak-human/assets/rules.md) 在禁令之外加了三样禁词表给不了的东西:

- **正面规格**:判断句必须指向可核对的来源。这条没法用换词满足
- **结构约束**:段末总结升华句、三项并列排比、"总之/综上"收尾段——全是普通词汇,禁词表拦不住
- **反向约束**:只封文学一侧会滑向公文体,所以同时禁止名词化("进行优化")和被动语态当默认

说要安装时,`scripts/install.sh` 无参数就探测当前环境并写入:运行时环境变量命中(`CLAUDECODE`、`CURSOR_TRACE_ID`)就装,项目里已有 `AGENTS.md` / `.cursor/` / `.github/copilot-instructions.md` / `GEMINI.md` / `CLAUDE.md` 也装,只有 home 目录痕迹(`~/.codex`、`~/.gemini`)只报告不装——那是全局配置。支持 `print`(粘到任何网页版对话框)、`claude-style`、`claude-md`、`agents-md`、`codex-global`、`cursor`、`copilot`、`gemini`。Markdown 类目标用标记块包住,重复运行只替换块内内容。哪些位置经过本机核对、哪些是按公开约定写的,SKILL.md 里逐条标了。

### [personal-ontology](personal-ontology/SKILL.md) — 跨 Agent 的个人知识库与私有 Skills

让不同 Agent 沿用你的偏好、项目约定和工作方法。知识库独立于代码仓库，默认放在 `~/.personal-ontology`，也可以用 `PERSONAL_ONTOLOGY_HOME` 指定其他目录。用 Markdown 写正文，用 `INDEX.yaml` 说明何时读取知识、何时调用能力。

- **日常使用**。加载此版 Skill 后，Agent 在收到新消息、恢复对话和执行受约束的操作前用 [fingerprint.py](personal-ontology/scripts/fingerprint.py) 检查本地内容。发现变化就从根索引按当前任务重读。保存后即可生效，Git 提交仅用于备份和追溯。每条对话独立记住指纹，空闲时不轮询。仅加载过旧版 Skill 的对话需先加载新版。
- **维护知识**。明确要求记录时按[写入流程](personal-ontology/references/writing.md)处理。[复盘](personal-ontology/references/reflect.md)会检查已有知识为何没能指导正确行动，[整理](personal-ontology/references/curate.md)用于合并重复内容、核实旧记录和修正触发条件。
- **备份知识库**。获准提交时，[整库备份](personal-ontology/references/writing.md#知识库备份)包含此前积累的所有变更和未跟踪文件。推送按授权执行。Skill 源码仓库单独处理。
- **确定归属**。知识、资源和[私有 Skill](personal-ontology/references/private-skills.md)只分全局与已确认的项目。全局内容放在 `global/`。根索引发现 `projects/INDEX.yaml` 里的项目名单，匹配后才进入 `projects/<id>/`。仅用确认过的别名也能匹配，无需工作目录或仓库。[归属与索引](personal-ontology/references/knowledge.md)给出了完整例子。
- **安排入口**。在所属范围内按任务决定阅读和调用时机。共享正文由全局维护，项目可以按需引用。新版校验默认检查两级结构，`--legacy` 只检查旧布局的引用，不改动现有库。
- **迁移**。提供旧资料和目标即可。Agent 按[迁移说明](personal-ontology/references/migrate.md)只读盘点，说明全局和项目归属及每条规则的触发时机。确认后直接升级原库、建立新库或合并到指定库，就地验证结构和使用效果。需要演练时再单独做副本。

首次使用可请 Agent「帮我在默认目录初始化个人知识库」。已有库可以直接说「把当前知识库原地迁到新版」。只有旧资料时可以说「把这份归档迁到指定目录，直接生成能用的库」。

### apple-mail — 本机 Apple Mail 读写

用 macOS 自带的 `sqlite3` 和 `osascript` 直接操作 Mail.app,不装依赖、不联网。读走 Mail 的本地索引,移动、删除、旗标走 JXA。

- **读**:列账户和邮箱,按发件人、主题、日期、未读状态搜索,读取全文
- **改**:移动、移到废纸篓、加/去旗标;批量操作按文件夹一次性取 ID,再逐条执行
- **安全**:真实修改必须带 `--yes`,否则脚本拒绝;支持 `--dry-run` 预览;删除只进废纸篓
- **限制**:不发信;Exchange 账户新建文件夹需要先在 Outlook 里手动创建

需要 macOS 上的 Mail.app 已配置账户,并给运行脚本的程序开启「完全磁盘访问」和「自动化 → Mail」。
