# 归属与索引

先问“下次哪一个判断会改变，证据是什么，谁负责维护？”只记录可复用、难以从现有来源直接获得的内容。用户明确的长期要求可以跨场景使用。单次选择默认留在原情境。观察出的倾向先标为候选，确认后再当偏好。模型自己的最佳实践不代表用户要求。

## 归属与表达

- 跨领域偏好放 personal，特定领域的选择放相应领域。按用途确定适用范围，不看最早在哪个项目遇到。
- 现实对象放 resources。事实写来源、失效条件或核验方式。动态部分写查询入口、权限（`read_only` 或 `mutating`）和解读方法，不保存实时结果。
- 项目特有的动机、特殊约束、外部依赖放 projects。仓库已有的规范和实现保留入口即可。全局规则不硬编码某项目实例。
- 偏好写目标和例外，约束写前置动作和允许范围，概念写定义与区别，决策写依据和重审条件。相关段落可共存，按需要分节。可以独立执行、验收的流程见 [私有能力](private-skills.md)。

## v2 索引约定

每份 INDEX.yaml 用整数 `version: 2`。以下列表均可省略。除资源引用外，每项都需要本索引内唯一的字符串 `id`。所有 file 为当前索引下的相对路径，不使用符号链接或向上跳转。项目匹配路径只作标识，不能当作库内写入目标。

| 列表 | 必填信息 | 可选信息 |
|---|---|---|
| always | content | kind |
| topics | file（.md）、provides | must_read_when、kind、dynamic（布尔值，表示含动态核验） |
| indexes | file（子目录的 INDEX.yaml）、provides | must_read_when、discover（布尔值） |
| projects | file（项目 INDEX.yaml）、match | name |
| skills | file（目录名与 id 相同的 SKILL.md）、description、use_when | must_use_when |
| resources | ref、role | ref 对应 resources/INDEX.yaml 中的 topic id |

可选 kind 取 fact、concept、preference、principle、constraint、decision 或 mixed。项目 match 至少含 git_remotes、local_paths、aliases 之一，值为非空字符串列表。远端按仓库完整标识匹配（去掉协议、主机前缀与 .git 后缀时注意不同主机的同名仓库），路径按目录边界匹配。根可设 receipt 为 normal 或 audit。各索引可用 marker 保存可选验读短句，正文可用 HTML 注释。短句只辅助核验，不作为执行成功的凭据。

根登记每个实际使用的领域。把全局私有能力清单标为 discover，项目清单在涉及仓库或项目时进入。上级触发范围必须覆盖下级的强制场景。一个主题只登记一次，其他项目引用资源时使用 ref。举例，根 indexes 登记资源和项目清单后，可在项目 INDEX.yaml 中写：

```yaml
version: 2
resources:
  - ref: build-host
    role: 构建或发布前核实目标机器
topics:
  - id: release
    provides: 发布前的人工验收要求
    must_read_when: 准备发布或推送发布分支前
    file: release.md
```

## 旧库读取

v1 的 always 可以是字符串、含 content 的对象或含 file 的必读项。项目按 slug、match 和 index 查找。topics 与 indexes 兼容 triggers、provides 及 must_read_when。保留旧库的随机短句回执，只报告实际见到的内容。旧的 concept 可能同时表示流程与规则，按正文理解。旧路径和项目现状冲突时核实现状。v2 校验器不改写 v1。
