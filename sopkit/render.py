"""把 data/ 下的研究数据渲染为 docs/ 下的 Markdown 与 CSV。

所有面向读者的文档都由这里生成，测试会比对「渲染结果」与「已提交文件」是否一致，
以此保证文档内容可以随时从数据复现。
"""

from __future__ import annotations

import csv
import io
from typing import Any

from . import data

GENERATED = "> 本文件由 python -m sopkit render 依据 {source} 生成，请勿手工修改；内容变更请先改数据文件再重新渲染。"


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(data.md_cell(h) for h in headers) + " |"]
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")
    for row in rows:
        lines.append("| " + " | ".join(data.md_cell(c) for c in row) + " |")
    return "\n".join(lines)


def render_permission_model() -> str:
    matrix = data.permission_matrix()
    tools = matrix["tools"]
    dims = matrix["dimensions"]
    cells = matrix["cells"]
    out: list[str] = []
    out.append("# 三款知识库工具的权限模型对比（3 工具 × 5 维度）")
    out.append("")
    out.append(GENERATED.format(source="data/permission_matrix.json"))
    out.append("")
    out.append("研究范围：Notion、飞书知识库、Confluence Cloud 的公开帮助中心描述。下表只回答两个问题：谁能做什么、默认继承什么。每条判断都附来源编号，可在 docs/sources.csv 中按 id 检索原页面。")
    out.append("")
    out.append("## 1. 判断矩阵")
    out.append("")
    rows = [[dim["name"]] + [cells[dim["key"]][tool["key"]]["verdict"] for tool in tools] for dim in dims]
    out.append(_table(["维度"] + [tool["name"] for tool in tools], rows))
    out.append("")
    out.append("判断口径：明确支持＝官方文档有直接说明；支持但有约束＝能力存在，但受上层设置、继承规则或管理员开关限制；部分支持＝需要组合多个能力才能达到同等效果。")
    out.append("")
    out.append("## 2. 对比总表")
    out.append("")
    rows = []
    for dim in dims:
        row = [dim["name"]]
        for tool in tools:
            cell = cells[dim["key"]][tool["key"]]
            row.append("**" + cell["verdict"] + "**：" + cell["summary"])
        rows.append(row)
    out.append(_table(["维度"] + [tool["name"] for tool in tools], rows))
    out.append("")
    out.append("## 3. 逐维度拆解")
    out.append("")
    for index, dim in enumerate(dims, start=1):
        out.append("### 3." + str(index) + " " + dim["name"])
        out.append("")
        out.append("研究问题：" + dim["question"] + "。")
        out.append("")
        out.append("本项目取舍：" + dim["project_decision"])
        out.append("")
        rows = []
        for tool in tools:
            cell = cells[dim["key"]][tool["key"]]
            rows.append([
                tool["name"],
                cell["verdict"],
                cell["levels"],
                cell["summary"],
                cell["caveat"],
                "、".join(cell["sources"]),
            ])
        out.append(_table(["工具", "判断", "权限档位", "要点", "限制与坑", "来源"], rows))
        out.append("")
    out.append("## 4. 覆盖核对")
    out.append("")
    total = len(dims) * len(tools)
    filled = sum(1 for dim in dims for tool in tools if cells[dim["key"]][tool["key"]]["summary"].strip())
    used = sorted({sid for dim in dims for tool in tools for sid in cells[dim["key"]][tool["key"]]["sources"]})
    out.append("- 工具数：" + str(len(tools)) + "（" + "、".join(tool["name"] for tool in tools) + "）")
    out.append("- 维度数：" + str(len(dims)) + "（" + "、".join(dim["name"] for dim in dims) + "）")
    out.append("- 已填充单元格：" + str(filled) + " / " + str(total))
    out.append("- 引用来源：" + str(len(used)) + " 条（" + "、".join(used) + "）")
    return "\n".join(out) + "\n"


def render_sop_structure() -> str:
    payload = data.load("sop_sections.json")
    sections = payload["sections"]
    out: list[str] = []
    out.append("# SOP 标准结构参考稿（" + str(len(sections)) + " 章）")
    out.append("")
    out.append(GENERATED.format(source="data/sop_sections.json"))
    out.append("")
    out.append(payload["note"])
    out.append("")
    out.append("## 1. 章节总览")
    out.append("")
    rows = []
    for section in sections:
        rows.append([section["no"], section["title"], "、".join(section["fields"])])
    out.append(_table(["序号", "章节", "应写明"], rows))
    out.append("")
    out.append("## 2. 逐章说明")
    out.append("")
    for section in sections:
        out.append("### 2." + str(section["no"]) + " " + section["title"])
        out.append("")
        out.append("用途：" + section["purpose"])
        out.append("")
        out.append("应写明：" + "、".join(section["fields"]))
        out.append("")
        example = section["example"]
        if example.startswith("虚构示例："):
            example = example[len("虚构示例："):]
        out.append("虚构示例：" + example)
        out.append("")
    out.append("## 3. 章节到系统字段的映射")
    out.append("")
    by_id = {section["id"]: section for section in sections}
    rows = []
    for item in payload["system_mapping"]:
        rows.append([by_id[item["section"]]["title"], item["system_field"]])
    out.append(_table(["章节", "SOP 工作台中的字段"], rows))
    out.append("")
    out.append("说明：章节编号即排序；模板升级时只改模板与映射表，不回溯改动已发布实例，实例保留创建时的模板版本号。")
    return "\n".join(out) + "\n"


def render_sop_example() -> str:
    payload = data.load("sop_sections.json")
    meta = payload["example_meta"]
    out: list[str] = []
    out.append("# " + meta["title"] + "（虚构示例）")
    out.append("")
    out.append(GENERATED.format(source="data/sop_sections.json"))
    out.append("")
    out.append("本示例用于演示「参考稿 + 模板」如何落成一篇可执行的 SOP。文中机构、人员、日期、系统均为虚构，不对应任何真实客户；数字仅用于说明写法，不代表行业基准。")
    out.append("")
    meta_rows = [
        ["文档编号", meta["doc_no"]],
        ["版本", meta["version"]],
        ["状态", meta["status"]],
        ["生效日期", meta["effective_on"]],
        ["内容负责人", meta["owner"]],
        ["复审周期", meta["review_cycle"]],
    ]
    out.append(_table(["项目", "内容"], meta_rows))
    out.append("")
    for section in payload["sections"]:
        out.append("## " + str(section["no"]) + ". " + section["title"])
        out.append("")
        out.append(section["example_full"])
        out.append("")
    out.append("---")
    out.append("")
    out.append("完整示例到此结束。真实使用时，第 7 章的版本记录由系统生成，第 8 章的到期提醒由任务调度触发，两者都不应依赖人工维护。")
    return "\n".join(out) + "\n"


def render_ai_qa() -> str:
    payload = data.ai_qa()
    out: list[str] = []
    out.append("# 三款工具的 AI 问答机制：是否引用来源、是否遵守页面权限")
    out.append("")
    out.append(GENERATED.format(source="data/ai_qa.json"))
    out.append("")
    out.append(payload["note"])
    out.append("")
    out.append("## 1. 结论")
    out.append("")
    rows = []
    for tool in payload["tools"]:
        rows.append([tool["tool"], tool["cites"]["value"], tool["permission"]["value"], "、".join(tool["cites"]["sources"] + tool["permission"]["sources"])])
    out.append(_table(["工具", "是否引用来源", "是否遵守页面权限", "来源"], rows))
    out.append("")
    out.append("## 2. 逐工具说明")
    out.append("")
    for tool in payload["tools"]:
        out.append("### 2." + str(payload["tools"].index(tool) + 1) + " " + tool["tool"])
        out.append("")
        out.append("- 是否引用来源：" + tool["cites"]["value"] + "。" + tool["cites"]["detail"])
        out.append("- 是否遵守页面权限：" + tool["permission"]["value"] + "。" + tool["permission"]["detail"])
        out.append("- 作答机制：" + tool["mechanism"])
        out.append("- 能力边界：" + tool["limits"])
        out.append("- 本项目判断：" + tool["decision"])
        out.append("")
    out.append("## 3. 对本项目员工 AI 助手的要求")
    out.append("")
    out.append("1. 检索前置过滤：按提问者的空间角色与 org_id 过滤候选文档，再交给模型，不能依赖模型自觉。")
    out.append("2. 强制引用：每个结论必须绑定被引用的片段与文档版本号，界面可一键回跳原文。")
    out.append("3. 无来源拒答：候选片段不足时直接回复「知识库中没有找到依据」，并给出可提单的入口。")
    out.append("4. 引用失效回收：文档删除、降权或版本更新后，历史答案标注「依据已变更」，不做静默保留。")
    return "\n".join(out) + "\n"


def render_permission_csv() -> str:
    matrix = data.permission_matrix()
    tools = matrix["tools"]
    dims = matrix["dimensions"]
    cells = matrix["cells"]
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["dimension_key", "dimension", "tool_key", "tool", "verdict", "levels", "mechanism", "caveat", "sources"])
    for dim in dims:
        for tool in tools:
            cell = cells[dim["key"]][tool["key"]]
            writer.writerow([
                dim["key"],
                dim["name"],
                tool["key"],
                tool["name"],
                cell["verdict"],
                cell["levels"],
                cell["summary"],
                cell["caveat"],
                "|".join(cell["sources"]),
            ])
    return buffer.getvalue()


def render_sources_md() -> str:
    items = data.sources()
    out: list[str] = []
    out.append("# 公开来源登记")
    out.append("")
    out.append(GENERATED.format(source="data/sources.json"))
    out.append("")
    out.append("共 " + str(len(items)) + " 条，全部为官方帮助中心、官方模板库或官方产品文章；访问日期为人工核对日期，登记内容与访问日期一致。")
    out.append("")
    rows = []
    for item in items:
        rows.append([
            item["id"],
            item["tool"],
            "[" + item["title"] + "](" + item["url"] + ")",
            item["publisher"],
            item["accessed_on"],
            item["used_for"],
        ])
    out.append(_table(["编号", "工具", "标题", "机构", "访问日期", "用于"], rows))
    out.append("")
    out.append("## 核对说明")
    out.append("")
    out.append("- 不采信第三方博客作为事实依据；搜索只用于定位官方页面。")
    out.append("- 飞书帮助中心为单页应用，正文由浏览器渲染，登记内容取自官方页面可见文本与其结构化摘要。")
    out.append("- 同一事实若有多条官方来源，矩阵单元格会同时列出，便于交叉核对。")
    return "\n".join(out) + "\n"


def render_sources_csv() -> str:
    items = data.sources()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["id", "tool", "publisher", "title", "kind", "url", "accessed_on", "used_for", "claims"])
    for item in items:
        writer.writerow([
            item["id"],
            item["tool"],
            item["publisher"],
            item["title"],
            item["kind"],
            item["url"],
            item["accessed_on"],
            item["used_for"],
            "；".join(item["claims"]),
        ])
    return buffer.getvalue()


def render_transfer() -> str:
    payload = data.transfer()
    out: list[str] = []
    out.append("# 可借鉴点与不适用点")
    out.append("")
    out.append(GENERATED.format(source="data/transfer.json"))
    out.append("")
    out.append(payload["note"])
    out.append("")
    out.append("## 1. 可借鉴点（" + str(len(payload["applicable"])) + " 条）")
    out.append("")
    rows = []
    for item in payload["applicable"]:
        rows.append([item["id"], item["title"], item["maps_to"], item["phase"], "、".join(item["evidence"])])
    out.append(_table(["编号", "可借鉴点", "落到哪个模块", "阶段", "证据"], rows))
    out.append("")
    for item in payload["applicable"]:
        out.append("### " + item["id"] + " " + item["title"])
        out.append("")
        out.append("做法：" + item["borrow"])
        out.append("")
        out.append("落点：" + item["maps_to"] + "；来源：" + "、".join(item["evidence"]) + "。")
        out.append("")
    out.append("## 2. 不适用点（" + str(len(payload["not_applicable"])) + " 条）")
    out.append("")
    for item in payload["not_applicable"]:
        out.append("### " + item["id"] + " " + item["title"])
        out.append("")
        out.append(item["reason"])
        out.append("")
    return "\n".join(out) + "\n"


RENDERERS = (
    ("permission-model.md", render_permission_model),
    ("permission-matrix.csv", render_permission_csv),
    ("sop-standard-structure.md", render_sop_structure),
    ("sop-example.md", render_sop_example),
    ("ai-qa-mechanism.md", render_ai_qa),
    ("sources.md", render_sources_md),
    ("sources.csv", render_sources_csv),
    ("borrowable-points.md", render_transfer),
)


def render_all() -> dict[str, str]:
    return {name: renderer() for name, renderer in RENDERERS}


def write_all() -> list[str]:
    written: list[str] = []
    for name, text in render_all().items():
        path = data.DOCS_DIR / name
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(name)
    return written
