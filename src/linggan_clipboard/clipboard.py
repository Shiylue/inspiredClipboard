from __future__ import annotations

import json
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_CLIPBOARD_HISTORY_PATH = Path("config/clipboard_history.json")

MAX_PREVIEW_LENGTH = 80
DEFAULT_HISTORY_LIMIT = 200
DEFAULT_DASHBOARD_LIMIT = 50

URL_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FILE_PATH_PATTERN = re.compile(r"^(~?/|/).+")
SHELL_COMMAND_PATTERN = re.compile(r"^(git|cd|ls|pwd|mkdir|rm|cp|mv|cat|grep|find|curl|wget|python|pip|npm|pnpm|yarn|docker|kubectl)\b")
TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,}|[a-zA-Z][a-zA-Z0-9_+-]{1,}")
STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "http", "https", "www",
    "com", "net", "org", "html", "json", "true", "false", "null", "none", "python", "bash", "zsh",
    "then", "else", "when", "while", "will", "have", "has", "had", "you", "are", "was", "were",
    "clipboard", "openai", "一个", "一下", "可以", "我们", "然后", "这个", "那个", "什么", "已经", "就是",
}


@dataclass
class ClipboardSaveResult:
    saved: bool
    category: str | None
    item_id: str | None
    reason: str | None = None


def _default_document() -> dict[str, Any]:
    return {
        "updated_at": None,
        "items": [],
    }


def ensure_history_file(path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(json.dumps(_default_document(), ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_history(path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH) -> dict[str, Any]:
    ensure_history_file(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError("clipboard_history.json 缺少 items 数组")
    return data


def save_history(data: dict[str, Any], path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH) -> Path:
    ensure_history_file(path)
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def build_preview(text: str, limit: int = MAX_PREVIEW_LENGTH) -> str:
    normalized = " ".join(text.split())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 1] + "…"


def looks_like_code(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        return False

    code_signals = (
        "def ",
        "class ",
        "import ",
        "from ",
        "const ",
        "let ",
        "function ",
        "return ",
        "{",
        "}",
        "=>",
        "</",
        "SELECT ",
        "INSERT ",
        "UPDATE ",
    )
    matched_lines = sum(1 for line in lines if any(signal in line for signal in code_signals))
    return matched_lines >= 2 or ("```" in text)


def classify_text(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return "empty"
    if URL_PATTERN.match(stripped):
        return "url"
    if EMAIL_PATTERN.match(stripped):
        return "email"
    if FILE_PATH_PATTERN.match(stripped) and "\n" not in stripped:
        return "file_path"
    if SHELL_COMMAND_PATTERN.match(stripped) and "\n" not in stripped:
        return "shell_command"
    if stripped.startswith(("{", "[")):
        try:
            json.loads(stripped)
            return "json"
        except json.JSONDecodeError:
            pass
    if looks_like_code(stripped):
        return "code"
    if stripped.startswith(("#", "-", "*", ">")) and "\n" in stripped:
        return "markdown"
    if "\n" in stripped:
        return "multiline_text"
    return "text"


def read_macos_clipboard() -> str:
    try:
        result = subprocess.run(
            ["pbpaste"],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("当前系统没有 pbpaste，剪贴板监听目前仅支持 macOS。") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"读取剪贴板失败: {exc}") from exc
    return result.stdout


def make_item(text: str) -> dict[str, Any]:
    now = datetime.now().isoformat(timespec="microseconds")
    category = classify_text(text)
    return {
        "id": now,
        "captured_at": now,
        "category": category,
        "preview": build_preview(text),
        "content": text,
        "length": len(text),
    }


def add_clipboard_item(
    text: str,
    path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH,
    limit: int = DEFAULT_HISTORY_LIMIT,
) -> ClipboardSaveResult:
    stripped = text.strip()
    if not stripped:
        return ClipboardSaveResult(saved=False, category=None, item_id=None, reason="空白内容已跳过")

    history = load_history(path)
    items = history.get("items", [])
    if items and items[0].get("content") == text:
        return ClipboardSaveResult(saved=False, category=items[0].get("category"), item_id=items[0].get("id"), reason="与最近一条重复，已跳过")

    item = make_item(text)
    next_items = [item] + items
    history["items"] = next_items[:limit]
    save_history(history, path)
    return ClipboardSaveResult(saved=True, category=item["category"], item_id=item["id"])


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def filter_items_by_days(items: list[dict[str, Any]], days: int | None = None) -> list[dict[str, Any]]:
    if days is None or days <= 0:
        return list(items)

    threshold = datetime.now() - timedelta(days=days)
    results: list[dict[str, Any]] = []
    for item in items:
        captured_at = parse_timestamp(item.get("captured_at"))
        if captured_at is not None and captured_at >= threshold:
            results.append(item)
    return results


def list_items(
    path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH,
    category: str | None = None,
    keyword: str | None = None,
    limit: int = 20,
    days: int | None = None,
) -> list[dict[str, Any]]:
    history = load_history(path)
    items = filter_items_by_days(history.get("items", []), days=days)
    results: list[dict[str, Any]] = []
    keyword_lower = keyword.lower() if keyword else None

    for item in items:
        if category and item.get("category") != category:
            continue
        if keyword_lower and keyword_lower not in item.get("content", "").lower():
            continue
        results.append(item)
        if len(results) >= limit:
            break
    return results


def get_item(item_id: str, path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH) -> dict[str, Any] | None:
    history = load_history(path)
    for item in history.get("items", []):
        if item.get("id") == item_id:
            return item
    return None


def domain_from_url(text: str) -> str | None:
    if not URL_PATTERN.match(text.strip()):
        return None
    parsed = urlparse(text.strip())
    return parsed.netloc or None


def extract_keywords(
    items: list[dict[str, Any]],
    limit: int = 12,
    min_length: int = 2,
) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()

    for item in items:
        content = item.get("content", "")
        domain = domain_from_url(content)
        if domain:
            counter[domain.lower()] += 1
            continue

        for token in TOKEN_PATTERN.findall(content.lower()):
            if len(token) < min_length:
                continue
            if token in STOP_WORDS:
                continue
            counter[token] += 1

    return [
        {"keyword": keyword, "count": count}
        for keyword, count in counter.most_common(limit)
    ]


def summarize_categories(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    category_map: dict[str, dict[str, Any]] = {}
    for item in items:
        category = item.get("category", "unknown")
        current = category_map.setdefault(
            category,
            {
                "category": category,
                "count": 0,
                "total_length": 0,
                "latest_at": None,
            },
        )
        current["count"] += 1
        current["total_length"] += int(item.get("length", 0) or 0)
        latest_at = item.get("captured_at")
        if not current["latest_at"] or (latest_at and latest_at > current["latest_at"]):
            current["latest_at"] = latest_at

    return sorted(category_map.values(), key=lambda item: (-item["count"], item["category"]))


def build_daily_series(items: list[dict[str, Any]], days: int = 7) -> list[dict[str, Any]]:
    today = datetime.now().date()
    counts: dict[str, int] = {}
    for item in items:
        captured_at = parse_timestamp(item.get("captured_at"))
        if captured_at is None:
            continue
        day_key = captured_at.date().isoformat()
        counts[day_key] = counts.get(day_key, 0) + 1

    series: list[dict[str, Any]] = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        day_key = day.isoformat()
        series.append({"date": day_key, "count": counts.get(day_key, 0)})
    return series


def summarize_history(path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH, days: int | None = None) -> dict[str, Any]:
    history = load_history(path)
    filtered_items = filter_items_by_days(history.get("items", []), days=days)
    timestamps = [parse_timestamp(item.get("captured_at")) for item in filtered_items]
    valid_timestamps = [item for item in timestamps if item is not None]
    first_captured = min(valid_timestamps).isoformat(timespec="seconds") if valid_timestamps else None
    last_captured = max(valid_timestamps).isoformat(timespec="seconds") if valid_timestamps else None
    total_length = sum(int(item.get("length", 0) or 0) for item in filtered_items)

    return {
        "window_days": days,
        "total_items": len(filtered_items),
        "total_length": total_length,
        "average_length": round(total_length / len(filtered_items), 2) if filtered_items else 0,
        "category_count": len({item.get("category") for item in filtered_items}),
        "first_captured_at": first_captured,
        "last_captured_at": last_captured,
        "categories": summarize_categories(filtered_items),
        "daily_series": build_daily_series(filtered_items, days=days or 7),
        "top_keywords": extract_keywords(filtered_items, limit=12),
    }


def build_dashboard_payload(
    path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH,
    days: int = 7,
    limit: int = DEFAULT_DASHBOARD_LIMIT,
    keyword_limit: int = 12,
) -> dict[str, Any]:
    history = load_history(path)
    filtered_items = filter_items_by_days(history.get("items", []), days=days)
    summary = summarize_history(path=path, days=days)
    summary["top_keywords"] = extract_keywords(filtered_items, limit=keyword_limit)
    return {
        "summary": summary,
        "items": filtered_items[:limit],
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }


def render_items_table(items: list[dict[str, Any]]) -> str:
    if not items:
        return "暂无记录"

    lines = ["ID | 分类 | 长度 | 时间 | 预览", "--- | --- | --- | --- | ---"]
    for item in items:
        lines.append(
            f"{item.get('id')} | {item.get('category')} | {item.get('length')} | {item.get('captured_at')} | {item.get('preview')}"
        )
    return "\n".join(lines)


def render_stats_report(summary: dict[str, Any]) -> str:
    lines = [
        f"统计窗口: 最近 {summary.get('window_days') or '全部'} 天",
        f"记录总数: {summary.get('total_items')}",
        f"总字符数: {summary.get('total_length')}",
        f"平均长度: {summary.get('average_length')}",
        f"分类数量: {summary.get('category_count')}",
        f"最早记录: {summary.get('first_captured_at') or '无'}",
        f"最近记录: {summary.get('last_captured_at') or '无'}",
        "",
        "分类统计:",
    ]
    categories = summary.get("categories", [])
    if not categories:
        lines.append("暂无记录")
    else:
        for item in categories:
            lines.append(
                f"- {item['category']}: {item['count']} 条，{item['total_length']} 字符，最近 {item['latest_at']}"
            )
    return "\n".join(lines)


def render_keyword_report(keywords: list[dict[str, Any]], days: int | None = None) -> str:
    title = f"最近 {days} 天高频关键词" if days else "全部高频关键词"
    lines = [title]
    if not keywords:
        lines.append("暂无记录")
        return "\n".join(lines)
    for item in keywords:
        lines.append(f"- {item['keyword']}: {item['count']}")
    return "\n".join(lines)


def watch_clipboard(
    path: Path = DEFAULT_CLIPBOARD_HISTORY_PATH,
    interval: float = 1.0,
    limit: int = DEFAULT_HISTORY_LIMIT,
) -> None:
    print(f"开始监听剪贴板，历史文件: {path}")
    print("按 Ctrl+C 停止")
    last_seen: str | None = None

    try:
        while True:
            current = read_macos_clipboard()
            if current != last_seen:
                result = add_clipboard_item(current, path=path, limit=limit)
                if result.saved:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 已保存 {result.category}: {result.item_id}")
                elif result.reason:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {result.reason}")
                last_seen = current
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n已停止监听")
