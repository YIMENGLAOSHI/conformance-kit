#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 reports/ 下的表体（禁止手改）。

生成物：

* ``reports/standards_index.md``    标准条目索引（来自 standards/catalog.yaml）
* ``reports/clause_coverage.md``    条款 → 检查项 → 样例状态覆盖表
* ``reports/sample_results.md``     样例复算结果汇总（来自 kits/*/expected/*.receipt.json）
* ``reports/not_verified.json``     未验证项清单（未核条款 + 人工核查条款 + 样例里的 NOT_VERIFIED）
* ``reports/coverage_summary.json`` 覆盖计数

用法::

    python tools/build_tables.py           # 写盘
    python tools/build_tables.py --check   # 只比对，漂移则退出码 1

退出码：0 一致；1 漂移；2 用法或 I/O 错误。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from conformance import catalog as catalog_mod  # noqa: E402
from conformance import result as R  # noqa: E402
from conformance.kits import kit_ids  # noqa: E402

REPORTS_DIR = os.path.join(REPO_ROOT, "reports")
KITS_DIR = os.path.join(REPO_ROOT, "kits")

HEADER_NOTE = (
    "<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；"
    "改目录或检查项后请重跑生成器。 -->"
)


def _write_text(path: str, text: str) -> None:
    """写生成物一律固定 LF。

    不加 ``newline="\\n"`` 的话，Windows 上 open(..., "w") 会把每个 \\n 变成 \\r\\n，
    工作树里的字节就和仓库 blob 不一样了（同一个月里在 drug-line 和 TOE-SYLVA 各修过一次，
    这是第三处）。抽成函数是为了让测试能直接钉它。
    """
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _load_expected(kit_id: str) -> List[Tuple[str, Dict[str, Any]]]:
    expected_dir = os.path.join(KITS_DIR, kit_id, "expected")
    out: List[Tuple[str, Dict[str, Any]]] = []
    if not os.path.isdir(expected_dir):
        return out
    for name in sorted(os.listdir(expected_dir)):
        if not name.endswith(".receipt.json"):
            continue
        path = os.path.join(expected_dir, name)
        with open(path, "r", encoding="utf-8") as fh:
            receipt = json.load(fh)
        out.append((name[: -len(".receipt.json")], receipt))
    return out


def _md_table(header: List[str], rows: List[List[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "\\|").replace("\n", " ") for cell in row) + " |")
    return "\n".join(lines)


def build(catalog: catalog_mod.Catalog) -> Dict[str, str]:
    outputs: Dict[str, str] = {}

    # ------------------------------------------------------------ 标准索引
    rows: List[List[str]] = []
    for domain in sorted(catalog.domains.values(), key=lambda d: d.id):
        for standard in catalog.standards_of_domain(domain.id):
            machine = [c for c in catalog.clauses.values() if c.standard_id == standard.id and c.kind == "machine"]
            manual = [c for c in catalog.clauses.values() if c.standard_id == standard.id and c.kind == "manual"]
            rows.append(
                [
                    domain.id,
                    standard.id,
                    standard.name,
                    standard.version,
                    standard.publisher,
                    standard.status,
                    standard.verification,
                    str(len(machine)),
                    str(sum(1 for c in machine if c.is_verified)),
                    str(len(manual)),
                ]
            )
    outputs["standards_index.md"] = (
        HEADER_NOTE
        + "\n\n# 标准条目索引\n\n"
        + "来源：`standards/catalog.yaml`。`核验` 取标准条目自身的核验级别；条款级核验见 `clause_coverage.md`。\n\n"
        + _md_table(
            ["域", "标准 id", "名称", "版本", "发布机构", "状态", "核验", "机器条款", "其中已核", "人工条款"],
            rows,
        )
        + "\n"
    )

    # ------------------------------------------------------------ 条款覆盖
    checks_by_clause: Dict[str, List[str]] = {}
    for kit_id in kit_ids():
        for spec in R.registered_checks(kit_id):
            checks_by_clause.setdefault(spec.clause_id, []).append(spec.check_id)

    sample_status: Dict[str, Dict[str, int]] = {}
    sample_receipts: Dict[str, List[Tuple[str, Dict[str, Any]]]] = {}
    for kit_id in kit_ids():
        sample_receipts[kit_id] = _load_expected(kit_id)
        for _sample, receipt in sample_receipts[kit_id]:
            for entry in receipt["core"]["checks"]:
                bucket = sample_status.setdefault(entry["clause_id"], {"PASS": 0, "FAIL": 0, "NOT_VERIFIED": 0})
                bucket[entry["status"]] += 1

    coverage_rows: List[List[str]] = []
    for domain in sorted(catalog.domains.values(), key=lambda d: d.id):
        for clause in catalog.clauses_of_domain(domain.id):
            checks = sorted(checks_by_clause.get(clause.id, []))
            counts = sample_status.get(clause.id, {"PASS": 0, "FAIL": 0, "NOT_VERIFIED": 0})
            status_text = "PASS×%d FAIL×%d NOT_VERIFIED×%d" % (counts["PASS"], counts["FAIL"], counts["NOT_VERIFIED"])
            coverage_rows.append(
                [
                    domain.id,
                    clause.id,
                    clause.kind,
                    clause.verification,
                    clause.standard_id,
                    clause.locator,
                    ", ".join(checks) if checks else "（人工核查，无机器检查项）",
                    status_text,
                ]
            )
    outputs["clause_coverage.md"] = (
        HEADER_NOTE
        + "\n\n# 条款 → 检查项 → 样例状态\n\n"
        + "来源：`standards/catalog.yaml` + 各 kit 的检查项登记 + `kits/*/expected/*.receipt.json`。\n"
        + "「样例状态」是本仓夹具上的复算计数，**不是**对任何真实项目的评价。\n\n"
        + _md_table(
            ["域", "条款 id", "类型", "核验", "标准", "条款定位", "检查项", "样例状态"],
            coverage_rows,
        )
        + "\n"
    )

    # ------------------------------------------------------------ 样例结果
    sample_rows: List[List[str]] = []
    for kit_id in kit_ids():
        for sample, receipt in sample_receipts[kit_id]:
            core = receipt["core"]
            summary = core["summary"]
            exit_code = 1 if summary["fail"] else 0
            sample_rows.append(
                [
                    kit_id,
                    sample,
                    "是" if core["input"]["synthetic"] else "否",
                    core["input"]["sha256"][:16],
                    str(summary["pass"]),
                    str(summary["fail"]),
                    str(summary["not_verified"]),
                    core["evidence"]["level"],
                    str(exit_code),
                    receipt["core_sha256"][:16],
                ]
            )
    outputs["sample_results.md"] = (
        HEADER_NOTE
        + "\n\n# 样例复算结果\n\n"
        + "来源：`kits/*/expected/*.receipt.json`（由 `python tools/verify_samples.py --write` 生成）。\n\n"
        + _md_table(
            ["kit", "样例", "合成夹具", "输入 sha256", "PASS", "FAIL", "NOT_VERIFIED", "证据等级", "退出码", "core_sha256"],
            sample_rows,
        )
        + "\n"
    )

    # ------------------------------------------------------------ 未验证项
    unverified_clauses = [
        {
            "clause_id": clause.id,
            "domain_id": clause.domain_id,
            "standard_id": clause.standard_id,
            "kind": clause.kind,
            "verification": clause.verification,
            "locator": clause.locator,
            "source_url": clause.source_url,
        }
        for clause in sorted(catalog.clauses.values(), key=lambda c: c.id)
        if not clause.is_verified
    ]
    manual_clauses = [
        {
            "clause_id": clause.id,
            "domain_id": clause.domain_id,
            "standard_id": clause.standard_id,
            "locator": clause.locator,
            "checklist": clause.checklist,
        }
        for clause in sorted(catalog.clauses.values(), key=lambda c: c.id)
        if clause.kind == "manual"
    ]
    sample_findings: List[Dict[str, Any]] = []
    for kit_id in kit_ids():
        for sample, receipt in sample_receipts[kit_id]:
            for entry in receipt["core"]["checks"]:
                if entry["status"] == "NOT_VERIFIED":
                    sample_findings.append(
                        {
                            "kit": kit_id,
                            "sample": sample,
                            "check_id": entry["check_id"],
                            "clause_id": entry["clause_id"],
                            "reason": entry.get("reason"),
                        }
                    )
    not_verified = {
        "note": "由 tools/build_tables.py 生成；未验证项不等于通过，也不等于不通过。",
        "unverified_clauses": unverified_clauses,
        "manual_clauses": manual_clauses,
        "sample_not_verified_findings": sample_findings,
        "counts": {
            "unverified_clauses": len(unverified_clauses),
            "manual_clauses": len(manual_clauses),
            "sample_not_verified_findings": len(sample_findings),
        },
    }
    outputs["not_verified.json"] = json.dumps(not_verified, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    # ------------------------------------------------------------ 覆盖计数
    counts = catalog.counts()
    per_kit: Dict[str, Any] = {}
    for kit_id in kit_ids():
        specs = R.registered_checks(kit_id)
        per_kit[kit_id] = {
            "machine_checks": len(specs),
            "checks_on_verified_clauses": sum(1 for s in specs if catalog.clause(s.clause_id).is_verified),
            "checks_on_unverified_clauses": sum(1 for s in specs if not catalog.clause(s.clause_id).is_verified),
            "manual_clauses": len(catalog.clauses_of_domain(catalog.domain_for_kit(kit_id).id, kind="manual")),
            "samples": len(sample_receipts[kit_id]),
        }
    summary = {
        "note": "由 tools/build_tables.py 生成。",
        "catalog": {
            "catalog_version": catalog.catalog_version,
            "sha256": catalog.sha256,
        },
        "counts": counts,
        "kits": per_kit,
    }
    outputs["coverage_summary.json"] = json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return outputs


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="生成 reports/ 表体")
    parser.add_argument("--check", action="store_true", help="只比对已提交文件，漂移则退出码 1")
    args = parser.parse_args(argv)

    catalog = catalog_mod.load_catalog()
    outputs = build(catalog)

    if args.check:
        problems: List[str] = []
        for name, text in sorted(outputs.items()):
            path = os.path.join(REPORTS_DIR, name)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    current = fh.read()
            except OSError:
                problems.append("缺少生成物 %s" % name)
                continue
            if current != text:
                problems.append("生成物与脚本输出不一致：%s（请重跑 python tools/build_tables.py）" % name)
        for problem in problems:
            print("[build_tables] FAIL %s" % problem)
        if problems:
            return 1
        print("[build_tables] OK reports 与脚本输出一致（%d 个文件）" % len(outputs))
        return 0

    os.makedirs(REPORTS_DIR, exist_ok=True)
    for name, text in sorted(outputs.items()):
        _write_text(os.path.join(REPORTS_DIR, name), text)
        print("wrote reports/%s" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
