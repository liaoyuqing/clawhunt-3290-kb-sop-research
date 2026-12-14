"""命令行入口：render / check / sources-probe / stats。"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib import error, request
from urllib.parse import quote

from . import __version__, checks, data, render

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def cmd_render(args: argparse.Namespace) -> int:
    if args.check:
        stale = []
        for name, expected in render.render_all().items():
            path = data.DOCS_DIR / name
            actual = path.read_text(encoding="utf-8") if path.is_file() else ""
            if actual != expected:
                stale.append(name)
        if stale:
            print("文档与数据不一致：" + "、".join(stale))
            print("请运行 python -m sopkit render 后提交生成结果。")
            return 1
        print("文档与数据一致：" + str(len(render.RENDERERS)) + " 个文件")
        return 0

    written = render.write_all()
    for name in written:
        print("渲染 " + name)
    print("完成：" + str(len(written)) + " 个文件")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    results = checks.run_all(args.ac)
    if not results:
        print("没有匹配的检查组：" + str(args.ac))
        return 2

    current = None
    for result in results:
        if result.group != current:
            current = result.group
            print()
            print("[" + checks.GROUP_TITLES[current] + "]")
        print(result.render_line())

    command = "python -m sopkit check" + ((" --ac " + args.ac) if args.ac else "")
    log_dir = Path(args.log_dir) if args.log_dir else data.CHECKS_DIR
    written = checks.write_logs(results, log_dir, command)
    failed = [result for result in results if not result.passed]
    print()
    print("总计 " + str(len(results)) + " 项检查，通过 " + str(len(results) - len(failed)) + " 项，失败 " + str(len(failed)) + " 项。")
    print("日志：" + "、".join(path.name for path in written))
    return 1 if failed else 0


def cmd_probe(args: argparse.Namespace) -> int:
    items = data.sources()
    started_at = datetime.now().astimezone().isoformat(timespec="seconds")
    lines = [
        "command: python -m sopkit sources-probe" + ((" --timeout " + str(args.timeout)) if args.timeout else ""),
        "run_at: " + started_at,
        "note: 逐条请求官方页面，记录 HTTP 状态与耗时；非 200 表示需要人工复核链接是否迁移。",
        "",
        "id\ttool\tstatus\telapsed\turl",
    ]
    reachable = 0
    for item in items:
        begin = time.perf_counter()
        status: object = "-"
        try:
            target = quote(item["url"], safe=":/?#[]@!$&'()*+,;=%")
            req = request.Request(target, headers={"User-Agent": USER_AGENT, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"})
            with request.urlopen(req, timeout=args.timeout) as response:
                response.read(2048)
                status = response.status
        except error.HTTPError as exc:
            status = exc.code
        except Exception as exc:  # noqa: BLE001 - 网络层异常统一记录，便于人工复核
            status = type(exc).__name__
        elapsed = time.perf_counter() - begin
        if status == 200:
            reachable += 1
        line = str(item["id"]) + "\t" + item["tool"] + "\t" + str(status) + "\t" + format(elapsed, ".2f") + "s\t" + item["url"]
        lines.append(line)
        print(str(item["id"]).ljust(4) + str(status).ljust(6) + format(elapsed, ".2f") + "s  " + item["tool"])

    lines.append("")
    lines.append("reachable: " + str(reachable) + "/" + str(len(items)))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("可达 " + str(reachable) + "/" + str(len(items)) + "，明细写入 " + str(out.as_posix()))
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    sections = data.sop_sections()
    matrix = data.permission_matrix()
    items = data.sources()
    ai = data.ai_qa()
    transfer = data.transfer()
    memo_path = data.DOCS_DIR / "memo.md"
    memo_words = data.char_count(memo_path.read_text(encoding="utf-8")) if memo_path.is_file() else 0
    print("sopkit " + __version__)
    print("SOP 章节：" + str(len(sections)))
    print("权限矩阵：" + str(len(matrix["tools"])) + " 工具 × " + str(len(matrix["dimensions"])) + " 维度")
    print("公开来源：" + str(len(items)) + " 条，访问日期：" + "、".join(sorted({item["accessed_on"] for item in items})))
    print("AI 问答工具：" + str(len(ai["tools"])))
    print("可借鉴点：" + str(len(transfer["applicable"])) + " 条，不适用点：" + str(len(transfer["not_applicable"])) + " 条")
    print("备忘录字数：" + str(memo_words))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sopkit", description="SOP 知识库研究交付：渲染、自检与来源探活")
    parser.add_argument("--version", action="version", version="sopkit " + __version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    render_parser = subparsers.add_parser("render", help="从 data/ 渲染 docs/ 下的文档与 CSV")
    render_parser.add_argument("--check", action="store_true", help="只比对，不写文件；不一致时退出码为 1")
    render_parser.set_defaults(func=cmd_render)

    check_parser = subparsers.add_parser("check", help="运行 AC 覆盖度、文档同步与仓库卫生检查")
    check_parser.add_argument("--ac", choices=["AC1", "AC2", "AC3", "AC4"], help="只跑某一组 AC 检查")
    check_parser.add_argument("--log-dir", help="日志目录，默认为 docs/checks")
    check_parser.set_defaults(func=cmd_check)

    probe_parser = subparsers.add_parser("sources-probe", help="逐条探活登记的公开来源")
    probe_parser.add_argument("--out", default="docs/checks/source-reachability.log", help="探活日志路径")
    probe_parser.add_argument("--timeout", type=float, default=20.0, help="单条请求超时秒数")
    probe_parser.set_defaults(func=cmd_probe)

    stats_parser = subparsers.add_parser("stats", help="打印数据规模与备忘录字数")
    stats_parser.set_defaults(func=cmd_stats)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
