"""数据加载与文本小工具。

data/ 下的 JSON 是唯一事实源；文档由渲染器生成，测试与校验器只读数据。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
CHECKS_DIR = DOCS_DIR / "checks"

DATA_FILES = (
    "sources.json",
    "permission_matrix.json",
    "sop_sections.json",
    "ai_qa.json",
    "transfer.json",
)

_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_URL = re.compile(r"https?://\S+")


def load(name: str) -> dict[str, Any]:
    """读取 data/ 下的一个 JSON 文件。"""
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def sources() -> list[dict[str, Any]]:
    return load("sources.json")["items"]


def source_map() -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in sources()}


def permission_matrix() -> dict[str, Any]:
    return load("permission_matrix.json")


def sop_sections() -> list[dict[str, Any]]:
    return load("sop_sections.json")["sections"]


def ai_qa() -> dict[str, Any]:
    return load("ai_qa.json")


def transfer() -> dict[str, Any]:
    return load("transfer.json")


def doc_text(name: str) -> str:
    return (DOCS_DIR / name).read_text(encoding="utf-8")


def char_count(text: str) -> int:
    """中文字数统计：CJK 字符数 + 拉丁词数，先剔除 URL。"""
    stripped = _URL.sub("", text)
    return len(_CJK.findall(stripped)) + len(_WORD.findall(stripped))


def md_cell(value: Any) -> str:
    """把任意值压成一行，避免破坏 Markdown 表格。"""
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()
