from __future__ import annotations

import argparse
from pathlib import Path

from .clipboard import (
    DEFAULT_CLIPBOARD_HISTORY_PATH,
    add_clipboard_item,
    extract_keywords,
    filter_items_by_days,
    get_item,
    list_items,
    load_history,
    read_macos_clipboard,
    render_items_table,
    render_keyword_report,
    render_stats_report,
    summarize_history,
    watch_clipboard,
)
from .clipboard_ui import launch_clipboard_ui


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="灵感剪藏：本地智能剪贴板历史与分析面板")
    subparsers = parser.add_subparsers(dest="command")

    watch_parser = subparsers.add_parser("watch", help="持续监听 macOS 剪贴板")
    watch_parser.add_argument("--interval", type=float, default=1.0, help="轮询间隔秒数，默认 1.0")
    watch_parser.add_argument("--limit", type=int, default=200, help="最多保留多少条历史，默认 200")
    watch_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    capture_parser = subparsers.add_parser("capture", help="立即抓取当前剪贴板内容")
    capture_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    list_parser = subparsers.add_parser("list", help="查看剪贴板历史")
    list_parser.add_argument("--limit", type=int, default=20, help="显示条数，默认 20")
    list_parser.add_argument("--category", help="按分类过滤")
    list_parser.add_argument("--keyword", help="按关键词搜索")
    list_parser.add_argument("--days", type=int, help="只查看最近 N 天")
    list_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    show_parser = subparsers.add_parser("show", help="查看某条历史的完整内容")
    show_parser.add_argument("--id", required=True, help="历史记录 ID")
    show_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    stats_parser = subparsers.add_parser("stats", help="查看剪贴板统计")
    stats_parser.add_argument("--days", type=int, default=7, help="统计最近 N 天，默认 7")
    stats_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    keywords_parser = subparsers.add_parser("keywords", help="查看高频关键词")
    keywords_parser.add_argument("--days", type=int, default=7, help="统计最近 N 天，默认 7")
    keywords_parser.add_argument("--limit", type=int, default=12, help="显示关键词数量，默认 12")
    keywords_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )

    ui_parser = subparsers.add_parser("ui", help="启动本地桌面风格面板")
    ui_parser.add_argument("--days", type=int, default=7, help="UI 默认展示最近 N 天，默认 7")
    ui_parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    ui_parser.add_argument("--port", type=int, default=8765, help="监听端口，默认 8765")
    ui_parser.add_argument("--no-open", action="store_true", help="启动后不自动打开浏览器")
    ui_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_CLIPBOARD_HISTORY_PATH),
        help="历史文件路径，默认 config/clipboard_history.json",
    )
    return parser


def cli() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "watch":
        watch_clipboard(
            path=Path(args.history_file),
            interval=args.interval,
            limit=args.limit,
        )
        return

    if args.command == "capture":
        result = add_clipboard_item(read_macos_clipboard(), path=Path(args.history_file))
        if result.saved:
            print(f"已保存: {result.item_id}")
            print(f"分类: {result.category}")
        else:
            print(result.reason or "未保存")
        return

    if args.command == "list":
        items = list_items(
            path=Path(args.history_file),
            category=args.category,
            keyword=args.keyword,
            limit=args.limit,
            days=args.days,
        )
        print(render_items_table(items))
        return

    if args.command == "show":
        item = get_item(args.id, path=Path(args.history_file))
        if item is None:
            raise SystemExit(f"未找到 ID 为 {args.id} 的记录")
        print(f"分类: {item['category']}")
        print(f"时间: {item['captured_at']}")
        print(f"长度: {item['length']}")
        print("")
        print(item["content"])
        return

    if args.command == "stats":
        summary = summarize_history(path=Path(args.history_file), days=args.days)
        print(render_stats_report(summary))
        return

    if args.command == "keywords":
        history = load_history(Path(args.history_file))
        items = filter_items_by_days(history.get("items", []), days=args.days)
        keywords = extract_keywords(items, limit=args.limit)
        print(render_keyword_report(keywords, days=args.days))
        return

    if args.command == "ui":
        launch_clipboard_ui(
            history_file=Path(args.history_file),
            host=args.host,
            port=args.port,
            open_browser=not args.no_open,
            initial_days=args.days,
        )
        return

    parser.print_help()


if __name__ == "__main__":
    cli()
