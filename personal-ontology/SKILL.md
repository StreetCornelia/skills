---
name: personal-ontology
description: >-
  跨 Agent、全局维护的个人运行态本体（~/.personal-ontology）元 Skill。
  将“用（读取）”“写（复盘提纯）”“理（归集梳理）”彻底分离：
  日常新对话开始实质性工作前优先触发，只负责按同构层级协议（INDEX.yaml → always / topics / indexes / projects）准确读取前提并输出回执，不背负沉淀或整理心智；
  仅当用户明确要求复盘对话时，由全新子 Agent 读取 REFLECT.md 独立查看原始对话与结果文件并提纯可复用的规则、前提与个人风格；
  仅当用户要求梳理、合并、拆分或归集存量知识时，按 CURATE.md 执行；确认落盘时按 WRITING.md 执行并做 Git 保护。
---

# Personal Ontology（个人运行态本体）

它为你接入一个独立于具体代码仓库、跨 Agent 通用的**个人运行态外部大脑**（默认 `~/.personal-ontology`，可用 `PERSONAL_ONTOLOGY_HOME` 覆盖）。

本 Skill 严格分离三种使用场景：**日常干活只管按契约“用”**，不背负“怎么写、怎么整理”的心智负担；“复盘提纯”和“归集梳理”只在明确需要时分别走独立流程。

## 日常执行原则（“用”的场景）

1. **按同构协议渐进读取并给回执**：读根 `INDEX.yaml` → 生效 `always` → 只看 `topics` 与 `indexes` 的 `provides` / `must_read_when` 决定是否打开对应 `.md` 或下级 `.yaml` → 命中当前项目则进入 `projects/<slug>/INDEX.yaml` 跑同一套流程；完成读取后用极简一行输出加载回执。
2. **严守边界、绝不乱读**：未命中需求与 `must_read_when` 时不打开无关 `.md`，不被细节污染判断。
3. **动态事实现查不落盘**：读到标为动态获取（Binding / `dynamic: true`）的 `fact` `.md` 后，按契约现场获取，**严禁把实时结果写进磁盘**。
4. **干活期间不主动操心写入**：正常执行任务过程中，不要顺手扫描或思考“有什么能记进本体”，**严禁自作主张提议写入、修改任何本体文件或 commit**。

## 场景路由（“写”与“理”的场景）

- **对话复盘与经验提取**（用户明确要求复盘当前/历史对话、看有没有值得写入本体的内容时）：
  **不要在主上下文里凭记忆总结，也不要预先整理好候选喂给子 Agent**。立即拉起一个**全新子 Agent**，只把以下两项交给它，由它独立完成：
  1. 当前对话记录的定位方式（或明确路径）与本 Skill 目录下的 `REFLECT.md`；
  2. 目标本体入口 `$ONTOLOGY_DIR/INDEX.yaml`（及命中项目的 `INDEX.yaml`）。
  *(若当前运行环境确实无法访问磁盘会话记录或不支持子 Agent，才在主对话内严格按 `REFLECT.md` 的思考模型降级执行。)*
- **存量梳理与归集重构**（用户要求整理、合并、拆分或向上归集现有本体时）：
  读取本 Skill 目录下的 `CURATE.md`（建议在干净的独立会话或子 Agent 中执行），先出重构对照方案并获用户确认后再动文件。
- **用户本轮已明确单点指令**（例如直接下令“记住 X 规则/事实”）：
  无需走对话复盘，直接读取 `WRITING.md` 与目标 `INDEX.yaml`，确认归属层级与加载方式无歧义后按确认流程落盘。

---

## 一、运行前自检：自动建库与 Git 初始化

每次使用本 Skill 进行读或写之前，先检查目标目录 `ONTOLOGY_DIR="${PERSONAL_ONTOLOGY_HOME:-$HOME/.personal-ontology}"`：

- **目录不存在**：自动创建 `$ONTOLOGY_DIR`，将本 Skill 下的 `assets/skeleton/.`（含 `.gitignore` 等隐藏文件）完整复制进去，随后在 `$ONTOLOGY_DIR/INDEX.yaml` 内部不固定位置增加一个**随机名称字段**（提取关键词写一句 10 个字以内、与业务无关的带故事性短句），最后执行 `git -C "$ONTOLOGY_DIR" init`、`git add -A`，提交初始基线 `chore: initialize personal ontology`。
- **目录存在但无 `.git`**：若缺少 `.gitignore` 则从 `assets/skeleton/.gitignore` 补入，随后执行 `git init`、`git add -A` 与基线提交 `chore: initialize git baseline for existing ontology`。
- **异常边界**：若新环境未配置 git 身份或受限沙箱无法访问签名代理（如 SSH/GPG agent socket），向用户请求宿主机权限或确认身份配置后再提交，禁止静默绕过签名策略。

---

## 二、同构读取协议（Global、大类子域与 Project 完全一致）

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
