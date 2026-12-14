"""交付自检：AC 覆盖度、文档与数据同步、仓库卫生。

每个检查都返回可读的「实测值 / 要求值」，CLI 会把这些结果写进 docs/checks/*.log，
测试则对同一批函数做断言，保证「日志里的结论」与「测试的结论」来自同一套规则。
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

from . import __version__, data, render

OFFICIAL_HOSTS = ("notion.com", "feishu.cn", "support.atlassian.com")
VERDICTS = ("明确支持", "支持但有约束", "部分支持")
QA_VALUES = ("是", "部分", "否")
MEMO_SECTIONS = ("研究对象", "做法", "可借鉴点", "不适用点", "公开来源")
GROUP_ORDER = ("AC1", "AC2", "AC3", "AC4", "DOC", "SYNC", "HYG")
GROUP_TITLES = {
    "AC1": "AC1 SOP 标准结构参考稿",
    "AC2": "AC2 三工具 × 五维度权限对比",
    "AC3": "AC3 AI 问答的来源引用与权限遵守",
    "AC4": "AC4 公开来源登记与可借鉴点",
    "DOC": "DOC 备忘录与交付文档完整性",
    "SYNC": "SYNC 生成文档与数据一致",
    "HYG": "HYG 仓库卫生（无本机路径/内网地址/裸 IP）",
}


@dataclass(frozen=True)
class CheckResult:
    group: str
    name: str
    passed: bool
    measured: str
    required: str
    detail: str = ""

    def render_line(self) -> str:
        flag = "PASS" if self.passed else "FAIL"
        head = flag + "  " + self.name
        return head.ljust(52) + "实测=" + self.measured + "  要求=" + self.required + (("  " + self.detail) if self.detail else "")


def _res(group: str, name: str, passed: bool, measured: str, required: str, detail: str = "") -> CheckResult:
    return CheckResult(group, name, bool(passed), measured, required, detail)


def _ratio(hits: int, total: int) -> str:
    return str(hits) + "/" + str(total)


def check_ac1() -> list[CheckResult]:
    group = "AC1"
    payload = data.load("sop_sections.json")
    sections = payload["sections"]
    results: list[CheckResult] = []

    results.append(_res(group, "章节数量", len(sections) >= 7, str(len(sections)) + " 章", ">= 7 章"))
    numbers = [section["no"] for section in sections]
    results.append(_res(group, "序号从 1 连续递增", numbers == list(range(1, len(sections) + 1)), str(numbers), "1..N"))
    titles = [section["title"] for section in sections]
    results.append(_res(group, "章节标题唯一", len(set(titles)) == len(titles), str(len(set(titles))) + " 个", "与章节数一致"))

    purpose_ok = sum(1 for section in sections if len(section["purpose"].strip()) >= 30)
    results.append(_res(group, "每章有用途说明（>=30 字）", purpose_ok == len(sections), _ratio(purpose_ok, len(sections)), "全部"))
    fields_ok = sum(1 for section in sections if len(section["fields"]) >= 2)
    results.append(_res(group, "每章列出应写明内容（>=2 项）", fields_ok == len(sections), _ratio(fields_ok, len(sections)), "全部"))

    example_ok = sum(1 for section in sections if len(section["example"].strip()) >= 50)
    results.append(_res(group, "每章有虚构示例（>=50 字）", example_ok == len(sections), _ratio(example_ok, len(sections)), "全部"))
    marked_ok = sum(1 for section in sections if "虚构" in section["example"])
    results.append(_res(group, "示例显式标注虚构", marked_ok == len(sections), _ratio(marked_ok, len(sections)), "全部"))

    full_ok = sum(1 for section in sections if len(section.get("example_full", "").strip()) >= 40)
    results.append(_res(group, "完整示例每章有正文（>=40 字）", full_ok == len(sections), _ratio(full_ok, len(sections)), "全部"))

    mapping = payload.get("system_mapping", [])
    mapped_ids = {item["section"] for item in mapping}
    missing_map = [section["id"] for section in sections if section["id"] not in mapped_ids]
    results.append(_res(group, "每章映射到系统字段", not missing_map, _ratio(len(mapping), len(sections)), "全部", "缺:" + ",".join(missing_map)))

    structure_doc = data.doc_text("sop-standard-structure.md")
    missing_titles = [section["title"] for section in sections if section["title"] not in structure_doc]
    results.append(_res(group, "参考稿覆盖全部章节", not missing_titles, str(len(sections) - len(missing_titles)) + "/" + str(len(sections)), "全部", "缺:" + "、".join(missing_titles)))

    example_doc = data.doc_text("sop-example.md")
    missing_full = [section["id"] for section in sections if section["example_full"] not in example_doc]
    results.append(_res(group, "示例文档覆盖全部章节正文", not missing_full, _ratio(len(sections) - len(missing_full), len(sections)), "全部", "缺:" + ",".join(missing_full)))
    return results


def check_ac2() -> list[CheckResult]:
    group = "AC2"
    matrix = data.permission_matrix()
    tools = matrix["tools"]
    dims = matrix["dimensions"]
    cells = matrix["cells"]
    known = data.source_map()
    results: list[CheckResult] = []

    results.append(_res(group, "工具数量", len(tools) == 3, str(len(tools)), "3"))
    results.append(_res(group, "维度数量", len(dims) == 5, str(len(dims)), "5"))
    expected = {"空间级", "页面级", "继承与例外", "对外分享", "只读与可编辑"}
    names = {dim["name"] for dim in dims}
    results.append(_res(group, "五个指定维度齐全", expected == names, "、".join(sorted(names)), "、".join(sorted(expected))))

    missing: list[str] = []
    for dim in dims:
        for tool in tools:
            cell = cells.get(dim["key"], {}).get(tool["key"])
            if not cell:
                missing.append(dim["key"] + "/" + tool["key"])
    filled = len(dims) * len(tools) - len(missing)
    results.append(_res(group, "3×5 单元格全部填写", not missing, str(filled) + "/" + str(len(dims) * len(tools)), "15/15", "缺:" + ",".join(missing)))

    bad_verdict = [dim["key"] + "/" + tool["key"] for dim in dims for tool in tools if cells[dim["key"]][tool["key"]]["verdict"] not in VERDICTS]
    results.append(_res(group, "判断取值合法", not bad_verdict, str(len(bad_verdict)) + " 处非法", "0", "、".join(bad_verdict)))

    thin = [dim["key"] + "/" + tool["key"] for dim in dims for tool in tools if len(cells[dim["key"]][tool["key"]]["summary"].strip()) < 40]
    results.append(_res(group, "每格要点 >= 40 字", not thin, _ratio(15 - len(thin), 15), "15/15", "、".join(thin)))

    no_levels = [dim["key"] + "/" + tool["key"] for dim in dims for tool in tools if len(cells[dim["key"]][tool["key"]]["levels"].strip()) < 4]
    results.append(_res(group, "每格给出权限档位", not no_levels, _ratio(15 - len(no_levels), 15), "15/15"))

    unresolved: list[str] = []
    for dim in dims:
        for tool in tools:
            for sid in cells[dim["key"]][tool["key"]]["sources"]:
                if sid not in known:
                    unresolved.append(dim["key"] + "/" + tool["key"] + ":" + sid)
    results.append(_res(group, "每格来源可在登记表解析", not unresolved, _ratio(15 - len({item.split(":")[0] for item in unresolved}), 15), "15/15", "、".join(unresolved)))

    no_caveat = [dim["key"] + "/" + tool["key"] for dim in dims for tool in tools if len(cells[dim["key"]][tool["key"]]["caveat"].strip()) < 10]
    results.append(_res(group, "每格标注限制或坑", not no_caveat, _ratio(15 - len(no_caveat), 15), "15/15"))

    doc = data.doc_text("permission-model.md")
    missing_doc = [name for name in ([tool["name"] for tool in tools] + [dim["name"] for dim in dims]) if name not in doc]
    results.append(_res(group, "对比文档覆盖工具与维度", not missing_doc, str(len(tools) + len(dims) - len(missing_doc)) + "/" + str(len(tools) + len(dims)), "全部", "缺:" + "、".join(missing_doc)))
    results.append(_res(group, "文档声明覆盖数", "15 / 15" in doc, "含 15 / 15", "含 15 / 15"))

    csv_text = data.doc_text("permission-matrix.csv")
    csv_rows = [line for line in csv_text.splitlines() if line.strip()]
    results.append(_res(group, "CSV 覆盖 15 格", len(csv_rows) == 16, str(max(0, len(csv_rows) - 1)) + " 行数据", "15 行数据", "含表头与 15 行"))
    return results


def check_ac3() -> list[CheckResult]:
    group = "AC3"
    payload = data.ai_qa()
    tools = payload["tools"]
    known = data.source_map()
    results: list[CheckResult] = []
    results.append(_res(group, "工具数量", len(tools) == 3, str(len(tools)), "3"))
    axis_names = {axis["key"]: axis["name"] for axis in payload["axes"]}
    for axis in ("cites", "permission"):
        name = axis_names[axis]
        bad = [tool["tool"] for tool in tools if tool[axis]["value"] not in QA_VALUES]
        results.append(_res(group, name + "有明确取值", not bad, str(len(tools) - len(bad)) + "/" + str(len(tools)), "全部", "、".join(bad)))
        thin = [tool["tool"] for tool in tools if len(tool[axis]["detail"].strip()) < 30]
        results.append(_res(group, name + "说明 >= 30 字", not thin, _ratio(len(tools) - len(thin), len(tools)), "全部", "、".join(thin)))
        unresolved = [tool["tool"] for tool in tools if not tool[axis]["sources"] or any(sid not in known for sid in tool[axis]["sources"])]
        results.append(_res(group, name + "来源可解析", not unresolved, _ratio(len(tools) - len(unresolved), len(tools)), "全部", "、".join(unresolved)))
    results.append(_res(group, "每个工具给出机制说明", all(len(tool["mechanism"].strip()) >= 20 for tool in tools), str(len(tools)) + "/" + str(len(tools)), "全部"))
    results.append(_res(group, "每个工具给出能力边界", all(len(tool["limits"].strip()) >= 20 for tool in tools), str(len(tools)) + "/" + str(len(tools)), "全部"))

    doc = data.doc_text("ai-qa-mechanism.md")
    checks = [
        ("文档含来源引用结论表头", "是否引用来源" in doc),
        ("文档含权限遵守结论表头", "是否遵守页面权限" in doc),
        ("文档含三款工具", all(tool["tool"] in doc for tool in tools)),
        ("文档含逐工具机制", all(tool["mechanism"] in doc for tool in tools)),
        ("文档含本项目建设要求", "检索前置过滤" in doc and "无来源拒答" in doc),
    ]
    for name, ok in checks:
        results.append(_res(group, name, ok, "命中" if ok else "未命中", "命中"))
    return results


def check_ac4() -> list[CheckResult]:
    group = "AC4"
    items = data.sources()
    known = data.source_map()
    matrix = data.permission_matrix()
    payload = data.transfer()
    today = date.today()
    results: list[CheckResult] = []

    results.append(_res(group, "公开来源数量", len(items) >= 8, str(len(items)) + " 条", ">= 8 条"))
    ids = [item["id"] for item in items]
    results.append(_res(group, "编号唯一", len(set(ids)) == len(ids), str(len(set(ids))) + " 个", "与条数一致"))

    bad_date: list[str] = []
    future: list[str] = []
    for item in items:
        try:
            day = date.fromisoformat(item["accessed_on"])
        except ValueError:
            bad_date.append(item["id"])
            continue
        if day > today:
            future.append(item["id"])
    results.append(_res(group, "每条有可解析的访问日期", not bad_date, _ratio(len(items) - len(bad_date), len(items)), "ISO 日期", "、".join(bad_date)))
    results.append(_res(group, "访问日期不在未来", not future, _ratio(len(items) - len(future), len(items)), "全部", "、".join(future)))

    bad_url = [item["id"] for item in items if not item["url"].startswith("https://")]
    results.append(_res(group, "全部使用 https 链接", not bad_url, _ratio(len(items) - len(bad_url), len(items)), "全部", "、".join(bad_url)))
    dup = sorted({item["url"] for item in items if [other["url"] for other in items].count(item["url"]) > 1})
    results.append(_res(group, "链接不重复", not dup, str(len(dup)) + " 个重复", "0", "、".join(dup)))
    bad_host = [item["id"] + ":" + item["url"] for item in items if not any(host in item["url"] for host in OFFICIAL_HOSTS)]
    results.append(_res(group, "链接来自官方域名", not bad_host, _ratio(len(items) - len(bad_host), len(items)), "notion.com/feishu.cn/support.atlassian.com", "、".join(bad_host)))

    per_tool: dict[str, int] = {}
    for item in items:
        per_tool[item["tool"]] = per_tool.get(item["tool"], 0) + 1
    thin = [tool for tool in matrix["tools"] if per_tool.get(tool["name"], 0) < 2]
    results.append(_res(group, "每款工具至少 2 条来源", not thin, "、".join(tool + ":" + str(per_tool.get(tool, 0)) for tool in per_tool), "每款 >= 2", "不足:" + "、".join(thin)))

    no_claims = [item["id"] for item in items if not item["claims"] or len(item["claims"]) < 1]
    results.append(_res(group, "每条登记支持的事实点", not no_claims, _ratio(len(items) - len(no_claims), len(items)), "全部"))

    applicable = payload["applicable"]
    results.append(_res(group, "可借鉴点数量", len(applicable) >= 5, str(len(applicable)) + " 条", ">= 5 条"))
    bad_evidence = [item["id"] for item in applicable if not item["evidence"] or any(sid not in known for sid in item["evidence"])]
    results.append(_res(group, "可借鉴点证据可解析", not bad_evidence, _ratio(len(applicable) - len(bad_evidence), len(applicable)), "全部", "、".join(bad_evidence)))
    results.append(_res(group, "不适用点数量", len(payload["not_applicable"]) >= 3, str(len(payload["not_applicable"])) + " 条", ">= 3 条"))

    referenced = {sid for dim in matrix["dimensions"] for tool in matrix["tools"] for sid in matrix["cells"][dim["key"]][tool["key"]]["sources"]}
    missing_ref = sorted(sid for sid in referenced if sid not in known)
    results.append(_res(group, "矩阵引用编号全部可解析", not missing_ref, str(len(referenced) - len(missing_ref)) + "/" + str(len(referenced)), "全部", "、".join(missing_ref)))

    csv_text = data.doc_text("sources.csv")
    rows = [line for line in csv_text.splitlines() if line.strip()]
    results.append(_res(group, "CSV 行数与登记一致", len(rows) == len(items) + 1, str(len(rows) - 1) + " 行数据", str(len(items)) + " 行"))
    results.append(_res(group, "CSV 表头含访问日期", "accessed_on" in rows[0], rows[0].split(",")[0], "含 accessed_on"))
    return results


def check_docs() -> list[CheckResult]:
    group = "DOC"
    results: list[CheckResult] = []
    memo_path = data.DOCS_DIR / "memo.md"
    exists = memo_path.is_file()
    results.append(_res(group, "研究备忘录存在", exists, str(memo_path.name), "docs/memo.md"))
    if exists:
        memo = memo_path.read_text(encoding="utf-8")
        words = data.char_count(memo)
        results.append(_res(group, "备忘录字数", 3000 <= words <= 5000, str(words) + " 字", "3000-5000 字"))
        missing = [name for name in MEMO_SECTIONS if name not in memo]
        results.append(_res(group, "备忘录五段齐全", not missing, _ratio(len(MEMO_SECTIONS) - len(missing), len(MEMO_SECTIONS)), "全部", "缺:" + "、".join(missing)))
        results.append(_res(group, "备忘录声明来源访问日期", "2026-12-14" in memo, "含 2026-12-14" if "2026-12-14" in memo else "未含", "含访问日期"))
    else:
        results.append(_res(group, "备忘录字数", False, "文件缺失", "3000-5000 字"))
        results.append(_res(group, "备忘录五段齐全", False, "文件缺失", "全部"))
        results.append(_res(group, "备忘录声明来源访问日期", False, "文件缺失", "含访问日期"))

    readme_path = data.ROOT / "README.md"
    results.append(_res(group, "README 存在", readme_path.is_file(), str(readme_path.name), "README.md"))
    if readme_path.is_file():
        readme = readme_path.read_text(encoding="utf-8")
        for token, label in (
            ("python -m sopkit render", "README 含渲染命令"),
            ("python -m sopkit check", "README 含自检命令"),
            ("python -m unittest", "README 含测试命令"),
        ):
            results.append(_res(group, label, token in readme, "命中" if token in readme else "未命中", "命中"))
    for name in ("permission-model.md", "permission-matrix.csv", "sop-standard-structure.md", "sop-example.md", "ai-qa-mechanism.md", "sources.md", "sources.csv", "borrowable-points.md"):
        results.append(_res(group, "生成文件存在：" + name, (data.DOCS_DIR / name).is_file(), "存在" if (data.DOCS_DIR / name).is_file() else "缺失", "存在"))
    return results


def check_sync() -> list[CheckResult]:
    group = "SYNC"
    results: list[CheckResult] = []
    for name, text in render.render_all().items():
        path = data.DOCS_DIR / name
        if not path.is_file():
            results.append(_res(group, "与数据一致：" + name, False, "文件缺失", "与渲染结果一致"))
            continue
        current = path.read_text(encoding="utf-8")
        same = current == text
        detail = ""
        if not same:
            current_lines = current.splitlines()
            expected_lines = text.splitlines()
            diff_at = next((index for index, pair in enumerate(zip(current_lines, expected_lines), start=1) if pair[0] != pair[1]), min(len(current_lines), len(expected_lines)) + 1)
            detail = "首个差异行 " + str(diff_at)
        results.append(_res(group, "与数据一致：" + name, same, "一致" if same else "已漂移", "与渲染结果一致", detail))
        results.append(_res(group, "UTF-8 无 BOM：" + name, not current.startswith("\ufeff"), "无 BOM" if not current.startswith("\ufeff") else "含 BOM", "无 BOM"))
    return results


SCAN_SUFFIXES = (".md", ".json", ".csv", ".py", ".toml", ".txt", ".cfg", ".ini", ".yml", ".yaml")
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv"}
PATTERNS = (
    ("本机绝对路径", re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]")),
    ("Unix 家目录路径", re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+")),
    ("本机回环地址", re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0)")),
    ("带端口回环地址", re.compile(r"localhost:\d{2,5}")),
    ("裸 IP 地址", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("40 位 commit sha", re.compile(r"\b[0-9a-f]{40}\b")),
)


def iter_repo_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.suffix.lower() not in SCAN_SUFFIXES:
            continue
        yield path


def check_hygiene() -> list[CheckResult]:
    group = "HYG"
    results: list[CheckResult] = []
    scanned = 0
    hits: list[str] = []
    for path in iter_repo_files(data.ROOT):
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            hits.append(path.name + ":非 UTF-8")
            continue
        for label, pattern in PATTERNS:
            for match in pattern.finditer(text):
                hits.append(path.name + ":" + label + ":" + match.group(0))
    results.append(_res(group, "扫描文件数", scanned > 0, str(scanned) + " 个", "> 0"))
    results.append(_res(group, "未出现本机路径/内网地址/裸 IP", not hits, str(len(hits)) + " 处", "0 处", "；".join(sorted(set(hits))[:5])))
    return results


CHECKERS = (check_ac1, check_ac2, check_ac3, check_ac4, check_docs, check_sync, check_hygiene)


def run_all(only: str | None = None) -> list[CheckResult]:
    results: list[CheckResult] = []
    for checker in CHECKERS:
        group = checker.__name__.replace("check_", "").upper()
        if only and group != only.upper():
            continue
        results.extend(checker())
    return results


def write_logs(results: list[CheckResult], log_dir: Path, command: str) -> list[Path]:
    log_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    groups = [group for group in GROUP_ORDER if any(result.group == group for result in results)]
    digest = hashlib.sha256()
    for name in data.DATA_FILES:
        digest.update(name.encode("utf-8"))
        digest.update((data.DATA_DIR / name).read_bytes())

    header = [
        "command: " + command,
        "sopkit: " + __version__,
        "python: " + platform.python_version() + " (" + platform.platform() + ")",
        "data-sha256: " + digest.hexdigest()[:16],
    ]
    for group in groups:
        subset = [result for result in results if result.group == group]
        lines = list(header)
        lines.append(GROUP_TITLES[group])
        lines.append("")
        lines.extend(result.render_line() for result in subset)
        passed = sum(1 for result in subset if result.passed)
        lines.append("")
        lines.append("RESULT: " + ("PASS" if passed == len(subset) else "FAIL") + " (" + str(passed) + "/" + str(len(subset)) + ")")
        path = log_dir / (group.lower() + ".log")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        written.append(path)
    summary = {
        "command": command,
        "sopkit": __version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "total": len(results),
        "passed": sum(1 for result in results if result.passed),
        "failed": sum(1 for result in results if not result.passed),
        "results": [asdict(result) for result in results],
    }
    summary_path = log_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    written.append(summary_path)
    return written
