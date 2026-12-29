---
name: spotify
description: 用 spcli 控制 macOS 上的 Spotify 桌面端。用户要在 Spotify 播放、暂停、切歌、调音量、查看当前歌曲、搜索音乐或管理设备、队列、收藏和歌单时使用。
---

# Spotify 控制

先检查安装情况，缺少时通过 Homebrew 安装。命令成功后直接使用 `spcli`。

```sh
brew list --versions StreetCornelia/tap/spcli >/dev/null || brew install StreetCornelia/tap/spcli
```

按用户意图选择一级命令。需要参数或子命令时查 `spcli <命令> --help`。帮助中的 `spotify_cli` 用 `spcli` 调用。需要结构化结果时加 `--format json`。

## 一级命令

| 命令 | 用途 |
| --- | --- |
| `play` | 播放指定的 Spotify URI 或继续播放 |
| `pause` | 暂停播放 |
| `resume` | 恢复播放 |
| `next` | 下一首 |
| `previous` | 上一首 |
| `seek` | 跳到指定播放位置 |
| `shuffle` | 设置随机播放 |
| `repeat` | 设置循环模式 |
| `speed` | 调整播放速度 |
| `volume` | 调整音量 |
| `now-playing` | 查看当前播放内容 |
| `devices` | 管理播放设备 |
| `queue` | 查看和管理播放队列 |
| `jam` | 管理 Jam 一起听会话 |
| `search` | 搜索歌曲、艺人、专辑等 |
| `lookup` | 根据 Spotify URI 查询详情 |
| `taste` | 查看音乐偏好 |
| `history` | 查看收听历史 |
| `sts` | 使用 Save to Spotify 上传内容、管理节目和单集 |
| `library` | 管理音乐库和收藏 |
| `playlist` | 管理歌单 |
| `folder` | 管理歌单文件夹 |
| `me` | 查看当前用户信息 |
| `status` | 检查客户端连接和登录状态 |
| `open` | 启动 Spotify 客户端 |
| `navigate` | 在客户端打开指定的 Spotify URI |
| `version` | 查看 Spotify CLI 和内置工具版本 |
| `image` | 查看本地图片信息、转换格式或调整尺寸 |
