# 灵感剪藏

一个本地智能剪贴板历史与分析面板，帮助你把复制过的链接、命令、代码和临时灵感整理成可搜索、可统计、可回看的工作台。

## 功能

- 监听 macOS 剪贴板变化并保存历史
- 自动分类 `url`、`shell_command`、`code`、`json`、`markdown`、`file_path`、`text`
- 支持历史查看、关键词搜索、按时间窗口过滤
- 支持统计面板、高频关键词和每日活跃趋势
- 提供本地桌面风格 UI，可直接在浏览器打开

## 运行前提

- macOS
- Python 3.13 或兼容版本
- 系统可用 `pbpaste`

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 使用

抓取一次当前剪贴板：

```bash
PYTHONPATH=src python3 -m linggan_clipboard capture
```

开始持续监听：

```bash
PYTHONPATH=src python3 -m linggan_clipboard watch
```

查看最近历史：

```bash
PYTHONPATH=src python3 -m linggan_clipboard list
```

查看最近 7 天：

```bash
PYTHONPATH=src python3 -m linggan_clipboard list --days 7
```

查看统计：

```bash
PYTHONPATH=src python3 -m linggan_clipboard stats --days 7
```

查看高频关键词：

```bash
PYTHONPATH=src python3 -m linggan_clipboard keywords --days 30 --limit 15
```

启动桌面风格 UI：

```bash
PYTHONPATH=src python3 -m linggan_clipboard ui
```

也可以直接双击启动脚本：

[`launch_linggan_jianzang.command`](/Users/liushiyang/Desktop/linggan-jianzang/launch_linggan_jianzang.command)

## 说明

当前监听实现面向 macOS，历史文件默认保存在 `config/clipboard_history.json`。
