---
name: apple-mail
description: 读取、搜索、查看、移动和删除 macOS Apple Mail 里的邮件。用户说查邮件、搜邮件、看看收件箱、读某一封、把邮件归档或移到别的文件夹、删除/清理邮件时使用。只操作本机 Mail.app 已有的账户，不发信。
---

# Apple Mail

脚本：本技能目录下的 `scripts/mail.sh`（下文简称 `mail.sh`，执行时用它的绝对路径）。

- 读：`sqlite3` 只读查询 Mail 的本地 Envelope Index，毫秒级
- 改：`osascript`（JXA）驱动 Mail.app，走系统原生 Apple Events
- 不装任何依赖，不需要网络

## 命令

```
mail.sh accounts
mail.sh mailboxes [--account 账户]
mail.sh list   [--account A] [--mailbox M] [--unread] [--limit N]
mail.sh search [--query 词] [--from 发件人] [--subject 主题]
               [--since YYYY-MM-DD] [--until YYYY-MM-DD]
               [--account A] [--mailbox M] [--unread] [--limit N]
mail.sh read <id>
mail.sh move  <id...> --mailbox 名称 [--account A] [--dry-run | --yes]
mail.sh trash <id...> [--dry-run | --yes]
mail.sh flag  <id...> [--off] [--dry-run | --yes]
mail.sh mkdir <名称> --account A [--dry-run | --yes]
```

`list` 和 `search` 输出 TSV 风格表格：ID、时间、U（未读）/F（旗标）、发件人、主题、所在邮箱。

## 安全规则（必须遵守）

1. **任何 move / trash 之前先用 `list` 或 `search` 把 ID、发件人、主题列给用户，得到明确同意再执行。** 用户没有点名删除/移动时，不得自行执行。
2. 真实修改必须带 `--yes`，脚本在缺少 `--yes` 时会拒绝。先用 `--dry-run` 预览。
3. `trash` 只把邮件移到废纸篓，不永久删除；不要试图清空废纸篓。
4. 一次超过 5 封时，先 `--dry-run`，再分批执行并汇报结果。
5. 不要为了“验证脚本”而移动用户的真实邮件。改动只应由用户明确要求触发。

## 注意事项

- ID 就是 Mail 的 message id。**移动后 Mail 可能重新编号**，后续操作要重新搜索拿新 ID。
- 邮箱名用 Mail 里显示的名字；脚本内置中英文别名（INBOX/收件箱、Archive/存档、已删除邮件/Deleted Messages 等）。
- 搜索基于 Mail 的本地索引，Mail 尚未同步的新邮件可能查不到；提示用户打开 Mail 同步。Gmail 的移动、加旗标由 Mail 执行后，本地索引会延迟更新，以 Mail 内看到的为准。
- 加旗标用的是 Mail 的 `flaggedStatus` 属性，不是 `flagged`。
- 正文读取走 Mail.app，大邮件或 Exchange 账户会稍慢。
- 权限：跑脚本的进程需要「完全磁盘访问」（读索引）和「自动化 → Mail」（改邮件）。首次运行若报权限错误，让用户到「系统设置 → 隐私与安全性」里开启。

## 示例

```bash
# 找某人的邮件
mail.sh search --from amazon.com --limit 20

# 未读、最近 7 天
mail.sh search --since 2026-11-25 --unread

# 预览归档
mail.sh move 1386 1382 --mailbox Archive --dry-run
# 用户确认后
mail.sh move 1386 1382 --mailbox Archive --yes
```
