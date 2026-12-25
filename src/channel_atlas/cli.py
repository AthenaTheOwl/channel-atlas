from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .graph import build_graph
from .loader import load_records
from .report import render_report, write_json, write_jsonl
from .show import render_show
from .validation import validate_citations

ROOT = Path(__file__).resolve().parents[2]


def load_filing_review() -> dict:
    # Reviews are dated by file name; the newest is shown and older ones stay on disk.
    path = max((ROOT / "data" / "filing-reviews").glob("*.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def build(quarter: str) -> dict[str, Path]:
    spvs, edges = load_records(ROOT / "data" / "fixtures" / f"{quarter}-spv-ledger.csv")
    spv_path = ROOT / "data" / "spv_records" / f"{quarter}.jsonl"
    edge_path = ROOT / "data" / "counterparty_edges" / f"{quarter}.jsonl"
    graph_path = ROOT / "reports" / f"{quarter}-spv-counterparty.graph.json"
    report_path = ROOT / "reports" / f"{quarter}-spv-counterparty.md"
    write_jsonl(spv_path, [item.to_dict() for item in spvs])
    write_jsonl(edge_path, [item.to_dict() for item in edges])
    write_json(graph_path, build_graph(spvs, edges))
    render_report(report_path, quarter, spvs, edges)
    validate_citations([spv_path, edge_path])
    return {"spv_path": spv_path, "edge_path": edge_path, "graph_path": graph_path, "report_path": report_path}


def validate_all() -> None:
    paths = list((ROOT / "data" / "spv_records").glob("*.jsonl")) + list(
        (ROOT / "data" / "counterparty_edges").glob("*.jsonl")
    )
    validate_citations(paths)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="channel-atlas")
    sub = parser.add_subparsers(dest="command", required=True)
    build_cmd = sub.add_parser("build")
    build_cmd.add_argument("--quarter", default="2026q2")
    sub.add_parser("validate")
    show_cmd = sub.add_parser("show")
    show_cmd.add_argument("--quarter", help="show a quarterly financing graph only")
    args = parser.parse_args(argv)
    if args.command == "build":
        ledger = ROOT / "data" / "fixtures" / f"{args.quarter}-spv-ledger.csv"
        if not ledger.is_file():
            # A mistyped --quarter is the common case; name it and the path we looked for
            # instead of letting the loader surface a raw FileNotFoundError traceback.
            rel = ledger.relative_to(ROOT).as_posix()
            print(f"no ledger fixture for quarter {args.quarter} (expected {rel})", file=sys.stderr)
            return 1
        paths = build(args.quarter)
        print(json.dumps({key: value.relative_to(ROOT).as_posix() for key, value in paths.items()}, sort_keys=True))
        return 0
    if args.command == "show":
        if args.quarter is None:
            review = load_filing_review()
            print(f"Public financing disclosures | reviewed {review['reviewed_on']}")
            for deal in review["deals"]:
                print(f"\n{deal['name']} | {deal['stage']}\n{deal['terms']}")
                for amount in deal["amounts"]:
                    print(f"  ${amount['usd_billions']:.2f}B  {amount['meaning']}")
                print(f"{deal['limit']}\nFiling: {deal['source']}")
            print()
        quarter = args.quarter or "2026q2"
        graph = ROOT / "reports" / f"{quarter}-spv-counterparty.graph.json"
        if not graph.is_file():
            rel = graph.relative_to(ROOT).as_posix()
            print(f"no graph for quarter {quarter} (expected {rel})", file=sys.stderr)
            return 1
        print(render_show(path=graph, quarter=quarter))
        return 0
    validate_all()
    print("valid: graph")
    return 0

