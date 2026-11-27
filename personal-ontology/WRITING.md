# 写入规范（Skill 内置，统一结构契约）

> **致准备向 `~/.personal-ontology` 写入内容的 Agent**：本库采用**同构分层的 `INDEX.yaml` + 分类 `.md` 结构**（Global 与每个 Project 目录完全一致）。  
> **严禁自创目录布局或把具体分类内容/Binding 塞进 `INDEX.yaml`。**

---

## 一、准入门禁：只存有价值信息，不存消息记录

落盘前必须过这三条筛子，**任一不满足就不要写**：

1. **只存可复用约束/获取契约，不存对话回顾**：只写未来不记住就会猜错或再问的规则、SOP、Binding、隐性约束；**严禁**把一次会话的讨论过程或方案总结洗稿写入。
2. **目标仓库已有文档绝不抄录**：若项目仓库已有 `AGENT.md` / `CLAUDE.md` / `README.md` 或配置清单，严禁抄进个人本体。
3. **作用域隔离**：全局 `INDEX.yaml` 与 `global/*.md` 禁止反指具体 `projects/<slug>`。

---

## 二、同构落点规则（Global、子域 YAML 与 Project 完全一致）

无论在根目录（全局级）、下级业务子域 YAML，还是 `projects/<slug>/`（项目级），结构都是 `always` + `topics` + `indexes`：

| 内容性质 | 写到哪里 | 严格要求 |
| :--- | :--- | :--- |
| **在该作用域下“做任何事都要遵守/知道”的硬规则或基础信息** | 写入当前 `INDEX.yaml` 的 `always:` | 只放真正无条件全局（或全域）适用的核心条文；特定领域、条件性的内容**绝不放进 `always`** |
| **某个方向/分类下的规则、SOP、专项知识或动态 Binding** | 写入该作用域的 `<topic>.md`，并在当前 YAML 的 `topics:` 登记 | **YAML 里绝对不写内容本身**（哪怕很小，比如某条 Binding），只写 `provides`（简洁但不丢失含义的描述）+ `file`；若属于某动作前必须先读完才能继续的规范，额外加 `must_read_when` 字段 |
| **体量较大的业务知识 / 独立子域** | 新建子 YAML（如 `global/<domain>.yaml` 或 `.../INDEX.yaml`），并在上级 YAML 的 `indexes:` 说明它是做什么的 | 子 YAML 采用完全相同的 `always` / `topics` / `indexes` 结构，避免把大量业务知识全塞进一个 `.md`（若达百条以上结构化/动态数据，则改为在 `.md` 中写检索 Binding） |
| **新项目建档** | 新建 `projects/<slug>/INDEX.yaml`（结构相同），并在根 `INDEX.yaml` 的 `projects:` 登记路由 | 仅记目标仓库文档外才需要知道的项目认知/Binding |

### 子域 / 项目级 YAML 模板

```yaml
version: "1.0"

always: []
topics: []
indexes: []
```

---

## 三、`.md` 分类文件的固定内部格式

无论位于 `global/<topic>.md` 还是 `projects/<slug>/<topic>.md`，统一采用：

```markdown
# <分类标题>

- **提供内容**：<本文件能提供什么信息/规则/Binding>
- **前置必读条件**：<对应 must_read_when，无则写 按需读取>
- **失效条件**：<什么变化会让本文件过时>

## 内容
- <可执行规则 / SOP 步骤 / 隐性认知；不写背景散文与仓库已有文档>
```

若该分类（或其中部分条目）为**动态信息 Binding**，在 `## 内容` 中必须写明：
- `volatility: ephemeral`（实时状态只现场读取，**严禁把某次探测结果写回磁盘**）
- `safety: read_only | mutating`
- `读取方式`（及适配器优先级，如 MCP / CLI）与 `结果解读`

---

## 四、通用写入纪律与防伪短句

1. **合并演进**：先查对应作用域的 `INDEX.yaml` 与已有 `.md`；同类修订直接合并，过期内容直接替换或删除，不无脑 `append`。
2. **客户端无关 & 尊重本地存储**：规则不绑死单一客户端专有工具；凭证与敏感配置按用户本地规则处理（仅在配置远端推送时提醒检查 `.gitignore`）。
3. **非固定位置的随机防伪短句**：
   - 每一份 `INDEX.yaml` 及每一个 `.md` 内部嵌入一个**随机命名字段**，值为从关键词造出的 **10 字以内、与本库业务无关的带故事性短句**；
   - 在 `INDEX.yaml` 中放在任意顶层位置，在 `.md` 中作为随机一行自然插入正文列表或段间——**严禁统一贴在第一行或最后一行**，也**严禁将 `.md` 的短句抄进 `INDEX.yaml`**。
4. **确认边界**：仅在用户明示记录或任务收尾确认后落盘；修改 `always`、Binding 或 `must_read_when` 条件时先确认口径。

---

## 五、Git 版本保护（防误改机制）

1. **改前检查手工快照**：执行 `git status --short`。若存在用户先前未提交的手工改动，先单独提交 `chore(manual): snapshot user edits before agent update`。
2. **改后自检**：查看 `git diff`，确认无误删、无消息记录灌水、无仓库文档抄录、未把分类细节/Binding 塞进 YAML、且 `INDEX.yaml` 已同步。
3. **按逻辑单元提交**：完成一轮更新后提交一条语义清晰的 `git commit`。
