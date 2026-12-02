---
name: personal-ontology
description: >-
  跨 Agent、全局维护的个人运行态本体（~/.personal-ontology）元 Skill。
  每次新对话开始实质性工作前必须优先触发本 Skill：先读 INDEX.yaml 获取当前作用域的 always 必读项，
  再顺着层级地图（topics 与可多层嵌套的 indexes）区分抽象定义/规则（concept）与具体事实（fact，含静态事实与动态获取 Binding），
  依 must_read_when 与需求按需读取对应 .md 或子 YAML，命中项目时用完全同构的逻辑读取 projects/<slug>/INDEX.yaml；
  沉淀高价值知识时严格按内置 WRITING.md 防止项目事实倒灌全局，按“向下归位 + 只提一层聚合”维护层级并做 Git 保护。
---

# Personal Ontology（个人运行态本体）

## 这个 Skill 给你带来了什么

它为你接入一个独立于具体代码仓库、跨 Agent 通用的**个人运行态外部大脑**（默认 `~/.personal-ontology`，可用 `PERSONAL_ONTOLOGY_HOME` 覆盖）：

1. **分清“抽象定义/规则（`concept`）”与“具体事实（`fact`）”**：避免把某一个项目的具体配置倒灌进全局规则；其中易变/实时事实用动态获取契约（Binding）现查，不把实时值写死在磁盘。
2. **按层级树控制渐进加载**：`INDEX.yaml` 用 `always`、`topics`（当前层单文件）和可递归嵌套的 `indexes`（下级分类目录）逐层收敛范围，没命中需求与 `must_read_when` 就不打开下级或正文，不被无关信息污染判断。
3. **全局、各级分类与项目完全同构**：无论根级、任意层级的分类子目录，还是 `projects/<slug>/`，均由 `INDEX.yaml` + `.md` 组成，一套读取与聚合逻辑递归通用。

## 要求你做什么

1. **按同构协议严格读取并给回执**：读根 `INDEX.yaml` → 生效 `always` → 只看 `topics` 与 `indexes` 的 `provides` / `must_read_when` 决定是否打开对应 `.md` 或下级 `.yaml` → 命中当前项目则进入 `projects/<slug>/INDEX.yaml` 跑同一套流程；加载后用极简一行输出读取回执。
2. **严守边界、绝不乱读**：未命中时不打开无关 `.md`；即使在做写入前查重，也先只看 `INDEX.yaml`，不得顺手把无关 `global/*.md` 全读一遍。
3. **动态事实现查不落盘**：读到标为动态获取（Binding / `dynamic: true`）的 `fact` `.md` 后，按契约现场获取，**严禁把实时结果写进磁盘**。
4. **先确认、再写入（严禁擅自落盘）**：遇到问一次才能知道的获取方式或用户明确纠偏时，先完成当前任务，收尾时**先提出带完整层级与加载方式的确认清单**；**未获用户明确同意前，绝对禁止写入任何文件或 commit**。不洗稿对话总结，不抄写目标仓库自有文档。
5. **写入必严守分诊与层级聚合**：只有用户已确认要写入时，才读取本 Skill 目录下的 `WRITING.md` 和目标 `INDEX.yaml`，按“范围与目的”区分 Global/Project、严禁项目事实倒灌全局；写入时先顺 `indexes` 向下归位，同层相关项增多时只向上提炼一层直接父概念聚合成子目录。

---

## 元执行要求

### 一、运行前自检：自动建库与 Git 初始化

每次使用本 Skill 进行读或写之前，先检查目标目录 `ONTOLOGY_DIR="${PERSONAL_ONTOLOGY_HOME:-$HOME/.personal-ontology}"`：

- **目录不存在**：自动创建 `$ONTOLOGY_DIR`，将本 Skill 下的 `assets/skeleton/.`（含 `.gitignore` 等隐藏文件）完整复制进去，随后在 `$ONTOLOGY_DIR/INDEX.yaml` 内部不固定位置增加一个**随机名称字段**（提取关键词写一句 10 个字以内、与业务无关的带故事性短句），最后执行 `git -C "$ONTOLOGY_DIR" init`、`git add -A`，提交初始基线 `chore: initialize personal ontology`。
- **目录存在但无 `.git`**：若缺少 `.gitignore` 则从 `assets/skeleton/.gitignore` 补入，随后执行 `git init`、`git add -A` 与基线提交 `chore: initialize git baseline for existing ontology`。
- **异常边界**：若新环境未配置 git 身份或受限沙箱无法访问签名代理（如 SSH/GPG agent socket），向用户请求宿主机权限或确认身份配置后再提交，禁止静默绕过签名策略。

### 二、同构读取协议（Global、大类子域与 Project 完全一致）

对任意层级的 `INDEX.yaml`（先读根 `$ONTOLOGY_DIR/INDEX.yaml`；若命中 `indexes` 中的子 `.yaml` 或命中 `projects` 中的 `projects/<slug>/INDEX.yaml`，对其同样执行本协议），统一按以下四步处理：

1. **生效 `always`**：将当前 YAML 中 `always:` 的核心 `concept` / 静态 `fact` 直接纳入上下文。
2. **评估 `topics` 与 `indexes`（不预读无关文件）**：
   - 查看每项的 `kind`（`concept` 抽象定义与规则 / `fact` 具体事实，若带 `dynamic: true` 则为动态 Binding）、`provides`（简洁但不失真的说明）和可选的 `must_read_when`：
     - **命中 `must_read_when`**：只要即将进入其描述的情境/动作，**必须在继续做事之前先读取该 `file`**（若为子 `.yaml`，则递归按本协议加载），严禁跳过；
     - **命中 `provides` / `triggers` 需求**：执行过程中确实需要该大类或子域提供的信息时，再打开对应 `.md` 或下级 `.yaml`；
     - **未命中**：只记住“下面有这个类别可提供某类信息”，不打开正文，不被细节污染判断。
   - **项目内文件提示**：目标仓库自有的 `AGENT.md` / `README.md` 在仓库内直接读，不在本体里重复读。
3. **执行动态 `fact`（Binding，如需实时状态）**：
   - 检查 `safety`：`read_only` 直接按适配器（如 MCP/CLI）现场获取并解读；`mutating` 先向用户确认；占位状态如实提示，**绝不持久化实时结果**。
4. **加载回执（基于隐藏故事短句的可验证性）**：
   - 每份 `INDEX.yaml` 及每个 `.md` 内部（位置与字段名均不固定）都藏有一个**随机命名字段**，其值为一句**10 个字以内、与业务无关的带故事性短句**。
   - 完成读取后（或新打开了某个子 `.yaml` / `.md` 时），在回复中用极简一行列出实际读取的文件与各自找出的短句（例如 `[ontology] loaded: INDEX.yaml(<短句>), global/x.md(<短句>)`）；**严禁未读取就猜测或编造短句**。

### 三、可沉淀信号识别与确认时机（避免打断工作流）

只盯以下高价值信号，**并先分清归 Global 还是归当前 Project（看适用范围与目的），分清是通用抽象层（`concept`）还是具体实体事实（`fact`，静态直接存值，动态存 Binding 获取方式）**：

1. **只对强信号动念头**：
   - **显式纠偏**：用户否定了你的默认做法并给出长期约束/偏好；
   - **补齐盲区**：因缺少规则或获取方式而向用户提问，用户给出了可复用的获取规则（动态 `fact` / Binding）或固定入口；
   - **仓库外隐性认知**：目标仓库自身文档里没有、但换个会话还会踩坑的约束或项目级具体事实配置（如某项目专用身份/发布限制）。
   - *对话选型总结、过程流水、一次性指令、仓库 `AGENT.md`/代码已写明的内容，均不提议入库。*
2. **严禁中途打断，只在收尾列清单求确认（未确认绝不写入）**：
   - 阻塞当前任务的事实当下问完先干正事；
   - 是否沉淀入库**禁止在任务途中插话确认**，更**禁止不问直接写入并提交**；必须在交付结果后的末尾单独列出候选清单向用户确认，**只有等用户明确同意后才能进入下方 Write Gate**。
   - **确认清单必须写明每条的 4 项信息**（缺一不可）：
     1. **归属层级**：明确写是 **全局（`global`）**、**某子域（`indexes` 下具体层级）**，还是 **某项目（`projects/<slug>`）**；
     2. **加载方式**：明确写是 **`always`（每次必读）**、**`must_read_when: <触发条件>`（该动作前必读）**，还是 **按需读取（仅列 `provides`，用到才读）**；
     3. **知识性质与动作**：`concept` / 静态 `fact` / 动态 `fact`（Binding），以及目标路径（新建 / 合并 / 是否聚合升格）；
     4. **内容摘要**：拟写入的精炼要点。
3. **用户本轮已明确指令写入时**：若用户本轮直接下令“记住/写进本体”，若层级或加载方式仍有歧义仍须先确认清楚再写；均无歧义时可直接按 Write Gate 落盘。

### 四、写入触发门禁（仅在用户确认后执行，先读 `WRITING.md`）

1. **前置确认核验**：确认本轮写入已获得用户明确同意，且层级（全局 / 子域 / 某项目）与加载方式（`always` / `must_read_when` / 按需读取）均已与用户对齐；**严禁以“先写完再汇报”替代事前确认**。
2. **先读规范与目标索引**：读取本 Skill 目录下的 `WRITING.md` 与对应作用域的 `INDEX.yaml`（查重只先看 `INDEX.yaml`，命中对应类别后再打开该 `.md`，禁止顺手全读无关 `global/*.md`）。
3. **严格分诊与层级聚合**：按“范围与目的”定 Global/Project，严禁把项目具体事实（`fact`）倒灌进全局抽象定义/规则；写入时先顺 `indexes` 向下归入最贴切的子层，不在上层平铺；若同层出现多个共享直接上位概念的 `topics` 或单文件分化出多种性质，只向上提一层最小公共父概念建 `<parent>/INDEX.yaml` 并迁入 `indexes:`。
4. **写入收尾底线**：写前若 `git status --short` 非空先提交手工快照 `chore(manual): snapshot user edits before agent update`；写后核对 `git diff` 无误再提交语义化 commit。
