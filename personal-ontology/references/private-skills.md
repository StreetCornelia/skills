# 私有能力

当用户需要反复完成某类工作，且能说清独立目标、必要输入、执行方法和验收结果时，可将该方法组织成私有 Skill。只有一项授权条件、事实或选择时留在知识正文。与既有能力相同时优先修订。创建和修改走 [写入](writing.md)。

在库内的 skills/<id>/SKILL.md 使用标准的 YAML 头，name 与目录 id 一致，description 说明适用请求。正文规定如何执行、何时暂停、如何核验结果。需要时再增加 references、scripts 或 assets。用根 indexes 的 discover 项登记 skills/INDEX.yaml。示例清单：

```yaml
version: 2
skills:
  - id: review
    description: 核对方案的使用条件与实际证据
    use_when: 用户要求检查方案
    must_use_when: 呈报需要独立核验的最终方案前
    file: review/SKILL.md
```

索引只负责发现与触发，流程只维护在能力正文。用户长期授权边界由相应知识主题维护，调用前一并检查。能否调用子 Agent、访问记录或执行脚本取决于宿主能力与当前授权，缺少条件时说明影响，不能用文字宣称已经执行。

显式指定本地版本时使用其完整路径。否则按索引使用当前库中的版本，不按同名猜测安装位置。引用其他能力时传递选定的库根与当前任务边界，检查当前调用栈，避免重复进入或相互递归。测试副本不得回写默认库、已安装版本或外部仓库。

私有 Skill 可以长期保存在个人库中，由 personal-ontology 通过索引直接加载。
