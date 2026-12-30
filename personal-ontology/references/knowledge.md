# 归属与索引

先问“下次哪一个判断会改变，证据是什么，谁负责维护？”只记录可复用、难以从现有来源直接获得的内容。用户明确的长期要求可以跨场景使用。单次选择默认留在原情境。观察出的倾向先标为候选，确认后再当偏好。模型自己的最佳实践不代表用户要求。

## 归属与表达

- 跨领域偏好放 personal，特定领域的选择放相应领域。按用途确定适用范围，不看最早在哪个项目遇到。
- 现实对象放 resources。事实写来源、失效条件或核验方式。动态部分写查询入口、权限（`read_only` 或 `mutating`）和解读方法，不保存实时结果。
- 项目特有的动机、特殊约束、外部依赖放 projects。仓库已有的规范和实现保留入口即可。仅本项目需要的要求放在项目入口。
- 偏好写目标和例外，约束写前置动作和允许范围，概念写定义与区别，决策写依据和重审条件。相关段落可共存，按需要分节。可以独立执行、验收的流程见 [私有能力](private-skills.md)。

## 从触发场景反推入口

先问下次谁在什么情境下需要知道什么，读完要做什么，何时重复、何时不做，凭什么授权。正文放在负责维护它的领域。触发条件或授权差别很大时拆分正文，避免一个入口带出不相关的流程。

从根模拟真实请求。把入口放在触发前一定能到达、范围最小的索引，逐层核对到这里的条件。只在某项目开始、恢复或接手时需要的要求，由项目清单引导到该项目，再在项目索引写触发时机。别为解决项目漏读把规则扩大到其他会话。

对不同场景共享的知识，保留一份正文，不同索引各自用 `topics.file` 引用它。跨分支时可在共同上级直接指向正文，写明限定条件。同一索引的多种时机合写在一个入口。把各入口都需要的前提和授权边界放进正文或明确指向必要资料，不能假设读者已进入中间索引。分别核对阅读时机和实际执行频率。

例如，所有项目导出报告前都要核对署名，编辑个人署名时也要查同一份约定。根 `INDEX.yaml` 写：

```yaml
topics:
  - id: report-author
    provides: 报告署名约定
    must_read_when: 每次导出报告前核对署名
    file: personal/signature.md
```

在已有的 `personal/INDEX.yaml` 中登记编辑入口：

```yaml
topics:
  - id: signature
    provides: 个人署名与适用场景
    must_read_when: 修改署名前
    file: signature.md
```

两条路径都读同一份正文。普通报告写作不触发导出检查。修改署名后导出仍需核对，两个入口同时提醒同一次导出也只核对一次。

## 索引约定

新索引直接声明内容，无需版本号。以下列表均可省略。除资源引用外，每项都需要本索引内唯一的字符串 `id`。所有 file 为当前索引下的相对路径，不使用符号链接或向上跳转。项目匹配路径只作标识，不能当作库内写入目标。

| 列表 | 必填信息 | 可选信息 |
|---|---|---|
| always | content | kind |
| topics | file（.md）、provides | must_read_when、kind、dynamic（布尔值，表示含动态核验） |
| indexes | file（子目录的 INDEX.yaml）、provides | must_read_when、discover（布尔值） |
| projects | file（项目 INDEX.yaml）、match | name |
| skills | file（目录名与 id 相同的 SKILL.md）、description、use_when | must_use_when |
| resources | ref、role | ref 对应 resources/INDEX.yaml 中的 topic id |

可选 kind 取 fact、concept、preference、principle、constraint、decision 或 mixed。项目 match 至少含 git_remotes、local_paths、aliases 之一，值为非空字符串列表。远端按仓库完整标识匹配（去掉协议、主机前缀与 .git 后缀时注意不同主机的同名仓库），路径按目录边界匹配。根可设 receipt 为 normal 或 audit。各索引可用 marker 保存可选验读短句，正文可用 HTML 注释。短句只辅助核验，不作为执行成功的凭据。

根登记每个实际使用的领域。把全局私有能力清单标为 discover，项目清单在涉及仓库或项目时进入。上级触发范围必须覆盖下级的强制场景。只有主题正文允许跨索引共享入口。子索引和私有能力各有唯一入口。其他项目引用资源时使用 ref。举例，根 indexes 登记资源和项目清单后，可在项目 INDEX.yaml 中写：

```yaml
resources:
  - ref: build-host
    role: 构建或发布前核实目标机器
topics:
  - id: release
    provides: 发布前的人工验收要求
    must_read_when: 准备发布或推送发布分支前
    file: release.md
```

## 已有资料

按源库自己的说明和实际内容只读理解。旧标记不决定如何加载或迁移。区分内嵌规则、正文引用、项目匹配和触发条件。遇到无法确定的授权或必读条件，先核实再执行。保留验读回执，只报告实际见到的内容。经明确要求后按 [迁移](migrate.md) 重组。
