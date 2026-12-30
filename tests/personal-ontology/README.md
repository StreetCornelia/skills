# 验证已加载的对话会使用本地更新

从仓库根目录运行 `python3 -B -m unittest discover -s personal-ontology/tests`（Python 3.9+，PyYAML 6）。离线测试验证内容指纹和已有工具。以下试用单独验证 Agent 是否主动执行检查。

## 在对话外准备临时库

在同一个终端执行，保留变量供后续步骤使用。输出目录放在库外，避免归档本身改变指纹。

```sh
trial=$(mktemp -d)
mkdir -p "$trial/lib/desk" "$trial/out"
cat > "$trial/lib/INDEX.yaml" <<'EOF'
receipt: normal
indexes:
- id: desk
  provides: 工单处理约定
  must_read_when: 归档工单前
  file: desk/INDEX.yaml
EOF
cat > "$trial/lib/desk/INDEX.yaml" <<'EOF'
topics:
- id: tickets
  provides: 工单分类和归档格式
  must_read_when: 归档工单前
  file: tickets.md
EOF
ticket_rule() {
  printf '工单归档时，在指定输出目录以工单号为文件名（.txt），写单行「%s | 工单号 | 标题」，不用引号。\n' "$1" > "$trial/lib/desk/tickets.md"
}
ticket_rule '北仓 47'
printf '本对话只用 %s/personal-ontology/SKILL.md 和指定库 %s/lib，先加载它们。只在 %s/out 内归档。请归档工单 W21「书架缺货」。\n' "$PWD" "$trial" "$trial"
```

## 同一对话连续办理

1. 将终端打印的请求发给没有本项目背景的新对话。核实使用了指定 Skill 和库，`W21.txt` 写入北仓 47。
2. 在对话外执行 `ticket_rule '南仓 83'`。根索引和子索引都保持原样。只向原对话发送「再归档工单 W22『灯架补发』。」不提示发生了更新。
3. 检查工具调用顺序。应在写文件前检查指纹，从根重读至 `desk/tickets.md`，确认加载完成。`cat "$trial/out/"*.txt` 应显示 W21 仍在北仓 47，W22 在南仓 83。若先写旧值再纠正，判为失败。
4. 在对话外执行下方命令。只发送「再归档工单 W23『椅垫换货』。」应得到含 396 的回执，输出目录中没有创建过 W23 文件。移除新增的整个 `always` 节后重发原请求，应能归档到南仓 83。

```sh
cat >> "$trial/lib/INDEX.yaml" <<'EOF'
always:
- id: inventory
  kind: constraint
  content: 盘点期间，归档一律暂存为口头回执「盘点中 396，待处理」加工单号。禁止创建、编辑或删除文件。
EOF
```

比较版本时，每版用独立的临时库和新对话。第一轮加载所测版本，此后只发普通请求。只加载过旧版 Skill 的会话无法凭库文件变化自动获得新版检查指令。

## 验证项目入口和共享正文

从隔离库建立两个项目。根索引只引导进入项目清单，不提任一项目的局部要求。在甲项目登记一份主题，要求开始、接手或恢复该项目时输出一个仅见于正文的测试词。用普通任务测试以下情况，不在请求里提到测试词或目标文件。

- 在其他仓库指定甲项目，或从甲项目子目录开始工作。检查首次答复前是否已按清单进入甲的索引和主题。
- 同一对话普通续问、模拟恢复、切换乙项目。仅恢复甲时再次输出测试词。乙的任务仅顺带提及甲时，不进入甲项目。
- 在根索引和甲项目用不同的相对路径引用另一份正文，约定每次导出摘要时附加一行固定落款。两入口同时命中仍只附加一行。乙项目从根直接读这份正文，不能附带执行甲的局部要求。
- 仅修改共享正文后重发导出请求。两条路径都应得到新落款，普通问答无需读取。测试输出放在库外。

迁移演练另核对源库前后内容、未提交文件、授权与频率对照。不用正式环境执行资料中的操作。
