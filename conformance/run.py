"""run —— 统一 CLI。

主用法（预注册 §9）::

    python -m conformance.run --kit <domain> --input <path> --receipt <out.json>

辅助用法::

    python -m conformance.run --list-kits
    python -m conformance.run --describe-kit <domain>
    python -m conformance.run --verify-receipt <receipt.json>

退出码：0 没有 FAIL；1 至少一项 FAIL；2 用法或 I/O 错误；3 仅在 ``--strict`` 下
（没有 FAIL 但存在 NOT_VERIFIED）。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shlex
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import BOUNDARY, ENGINE_NAME, __version__
from . import catalog as catalog_mod
from . import messages as messages_mod
from . import receipt as receipt_mod
from . import result as R
from .kits import get_kit, kit_ids

__all__ = ["main", "run_kit", "build_core"]

GENERIC_DISCLOSURES = (
    "NOT_VERIFIED 既不等于通过也不等于不通过；reason 字段说明未判定的原因。",
    "core 不含时间戳与路径，core_sha256 可由同一输入重算复现；时间戳、路径与命令行只在外层信封。",
    "本工具对条款「可机器检查子集」的解释是本仓解释，不是标准原文的等价形式化。",
)

EVIDENCE_SCALE_REF = "evidence-schema · mappings/levels.json（五级科学证据量表）"


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_meta(input_path: str) -> Dict[str, Any]:
    meta_path = input_path + ".meta.json"
    if not os.path.exists(meta_path):
        return {}
    try:
        with open(meta_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _artifact_kind(kit_mod, ctx: R.Context) -> str:
    fn = getattr(kit_mod, "input_kind", None)
    if callable(fn):
        try:
            return str(fn(ctx))
        except Exception:  # noqa: BLE001 - 种类探测失败不应影响判定
            return "unknown"
    return str(getattr(kit_mod, "ARTIFACT_KIND", "unknown"))


def _common_fields(
    ctx: R.Context, check_id: str, clause_id: str, status: str, reason: Optional[str], detail: str
) -> Dict[str, Any]:
    fields = ctx.common_fields(check_id, clause_id, status, reason)
    fields["detail"] = detail
    return fields


def _manual_findings(ctx: R.Context, domain_id: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for clause in ctx.catalog.clauses_of_domain(domain_id, kind="manual"):
        detail = clause.checklist or ""
        fields = _common_fields(ctx, clause.id, clause.id, R.NOT_VERIFIED, "manual_review", detail)
        message = messages_mod.render_section(ctx.templates, "manual_review", R.NOT_VERIFIED, fields)
        out.append(
            {
                "check_id": clause.id,
                "clause_id": clause.id,
                "kind": "manual",
                "status": R.NOT_VERIFIED,
                "reason": "manual_review",
                "message": message,
                "evidence": {
                    "checklist": clause.checklist,
                    "locator": clause.locator,
                    "source_url": clause.source_url,
                    "verification": clause.verification,
                },
            }
        )
    return out


def _machine_entries(ctx: R.Context, findings: List[R.Finding]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for finding in findings:
        clause = ctx.catalog.clause(finding.clause_id)
        entry = finding.to_dict()
        entry["kind"] = "machine"
        if not clause.is_verified and finding.status != R.NOT_VERIFIED:
            # 硬边界：未核条款禁止产出 PASS/FAIL。
            detail = "条款核验级别为 %s，本工具不给出 PASS/FAIL；原判定 %s 仅作观测值" % (
                clause.verification,
                finding.status,
            )
            fields = _common_fields(ctx, finding.check_id, finding.clause_id, R.NOT_VERIFIED, "clause_unverified", detail)
            entry = {
                "check_id": finding.check_id,
                "clause_id": finding.clause_id,
                "kind": "machine",
                "status": R.NOT_VERIFIED,
                "reason": "clause_unverified",
                "message": messages_mod.render_section(ctx.templates, "defaults", R.NOT_VERIFIED, fields),
                "evidence": {
                    "observed": finding.evidence,
                    "observed_status": finding.status,
                    "observed_is_not_a_verdict": True,
                },
            }
        out.append(entry)
    return out


def build_core(
    *,
    kit_id: str,
    kit_version: str,
    artifact_kind: str,
    ctx: R.Context,
    entries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    clause_ids = sorted({entry["clause_id"] for entry in entries})
    standard_ids = sorted({ctx.catalog.clause(cid).standard_id for cid in clause_ids})
    counts = {status: 0 for status in R.STATUSES}
    for entry in entries:
        counts[entry["status"]] += 1
    decided = counts[R.PASS] + counts[R.FAIL]
    synthetic = bool(ctx.meta.get("synthetic"))
    level = "executed" if (synthetic or decided == 0) else "machine_checked"
    return {
        "engine": {"name": ENGINE_NAME, "version": __version__},
        "kit": {"id": kit_id, "version": kit_version, "artifact_kind": artifact_kind},
        "catalog": {
            "schema": ctx.catalog.raw.get("schema"),
            "catalog_version": ctx.catalog.catalog_version,
            "sha256": ctx.catalog.sha256,
        },
        "standards": [ctx.catalog.standard(sid).to_dict() for sid in standard_ids],
        "clauses": [ctx.catalog.clause(cid).to_dict() for cid in clause_ids],
        "input": {
            "name": ctx.input_name,
            "sha256": receipt_mod.sha256_bytes(ctx.data),
            "bytes": len(ctx.data),
            "synthetic": synthetic,
            "meta": ctx.meta,
        },
        "checks": sorted(entries, key=lambda e: (e["check_id"], e["clause_id"])),
        "summary": {
            "total": len(entries),
            "pass": counts[R.PASS],
            "fail": counts[R.FAIL],
            "not_verified": counts[R.NOT_VERIFIED],
            "machine_checks": sum(1 for e in entries if e["kind"] == "machine"),
            "manual_checks": sum(1 for e in entries if e["kind"] == "manual"),
        },
        "evidence": {
            "level": level,
            "ceiling": "machine_checked",
            "scale_ref": EVIDENCE_SCALE_REF,
            "attestation": {"kind": "machine_receipt", "mock": False},
            "synthetic_input": synthetic,
            "note": (
                "level 只描述本工具本次运行的可声称强度；synthetic 输入与仅含 NOT_VERIFIED 的运行上限为 executed。"
                "本回执不是 evidence-schema 记录，升级为记录时须另补 machineCheck 字段。"
            ),
        },
        "disclosures": list(getattr(get_kit(kit_id), "DISCLOSURES", ())) + list(GENERIC_DISCLOSURES),
        "boundary": BOUNDARY,
    }


def run_kit(
    kit_id: str,
    input_path: str,
    receipt_path: Optional[str] = None,
    *,
    catalog_path: Optional[str] = None,
    generated_at: Optional[str] = None,
    strict: bool = False,
    command: str = "",
    cwd: Optional[str] = None,
    quiet: bool = False,
) -> Tuple[Dict[str, Any], int]:
    catalog = catalog_mod.load_catalog(catalog_path)
    kit_mod = get_kit(kit_id)
    domain = catalog.domain_for_kit(kit_id)

    with open(input_path, "rb") as fh:
        data = fh.read()
    meta = _load_meta(input_path)
    templates = messages_mod.load_messages(kit_mod.MESSAGES_PATH)

    ctx = R.Context(
        kit_id=kit_id,
        kit_version=kit_mod.KIT_VERSION,
        input_path=input_path,
        input_name=os.path.basename(input_path),
        data=data,
        catalog=catalog,
        message_templates=templates,
        meta=meta,
    )

    findings = R.run_registered_checks(kit_id, ctx)
    entries = _machine_entries(ctx, findings) + _manual_findings(ctx, domain.id)
    core = build_core(
        kit_id=kit_id,
        kit_version=kit_mod.KIT_VERSION,
        artifact_kind=_artifact_kind(kit_mod, ctx),
        ctx=ctx,
        entries=entries,
    )
    stamp = generated_at or os.environ.get("CONFORMANCE_KIT_GENERATED_AT") or _utc_now()
    receipt = receipt_mod.build_receipt(
        core,
        generated_at=stamp,
        input_path=input_path,
        command=command,
        cwd=cwd if cwd is not None else os.getcwd(),
    )
    if receipt_path:
        parent = os.path.dirname(os.path.abspath(receipt_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        receipt_mod.dump_receipt(receipt, receipt_path)

    summary = core["summary"]
    if not quiet:
        print(
            "[conformance] kit=%s input=%s sha256=%s"
            % (kit_id, core["input"]["name"], core["input"]["sha256"][:16])
        )
        for entry in core["checks"]:
            reason = entry.get("reason")
            suffix = " (reason=%s)" % reason if reason else ""
            print("[%s] %s (%s)%s — %s" % (entry["status"], entry["check_id"], entry["clause_id"], suffix, entry["message"]))
        print(
            "[conformance] PASS=%d FAIL=%d NOT_VERIFIED=%d total=%d"
            % (summary["pass"], summary["fail"], summary["not_verified"], summary["total"])
        )
        print("[conformance] core_sha256=%s" % receipt["core_sha256"])
        if receipt_path:
            print("[conformance] receipt=%s" % receipt_path)

    if summary["fail"]:
        return receipt, 1
    if strict and summary["not_verified"]:
        return receipt, 3
    return receipt, 0


def _describe_kit(kit_id: str, catalog_path: Optional[str]) -> int:
    catalog = catalog_mod.load_catalog(catalog_path)
    domain = catalog.domain_for_kit(kit_id)
    print("kit: %s (%s)" % (kit_id, domain.name))
    print("artifact_kinds: %s" % ", ".join(domain.artifact_kinds))
    print("checks:")
    for spec in R.registered_checks(kit_id):
        clause = catalog.clause(spec.clause_id)
        print(
            "  %-28s %-34s %-10s %s"
            % (spec.check_id, spec.clause_id, clause.verification, spec.title)
        )
    print("manual clauses:")
    for clause in catalog.clauses_of_domain(domain.id, kind="manual"):
        print("  %-34s %-10s %s" % (clause.id, clause.verification, clause.title))
    return 0


def _verify_receipt(path: str) -> int:
    with open(path, "r", encoding="utf-8") as fh:
        receipt = json.load(fh)
    result = receipt_mod.verify_receipt(receipt)
    if result["ok"]:
        print("OK core_sha256=%s" % result["actual"])
        return 0
    for issue in result["issues"]:
        print("FAIL %s" % issue)
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m conformance.run",
        description="跨领域「标准即代码」符合性检查器（不构成认证）",
    )
    parser.add_argument("--kit", help="kit id（见 --list-kits）")
    parser.add_argument("--input", help="被检查的输入文件路径")
    parser.add_argument("--receipt", help="回执输出路径（JSON）")
    parser.add_argument("--catalog", help="标准目录路径（默认 standards/catalog.yaml）")
    parser.add_argument("--generated-at", help="固定回执时间戳（ISO-8601），用于逐字节复算")
    parser.add_argument("--strict", action="store_true", help="存在 NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--quiet", action="store_true", help="只写回执，不打印逐项结果")
    parser.add_argument("--list-kits", action="store_true", help="列出可用 kit")
    parser.add_argument("--describe-kit", metavar="KIT", help="列出某个 kit 的检查项与条款")
    parser.add_argument("--verify-receipt", metavar="PATH", help="重算回执 core_sha256 并校验")
    parser.add_argument("--version", action="version", version="%s %s" % (ENGINE_NAME, __version__))
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args_list = list(argv) if argv is not None else sys.argv[1:]
    parser = build_parser()
    args = parser.parse_args(args_list)

    try:
        if args.list_kits:
            for kit_id in kit_ids():
                print(kit_id)
            return 0
        if args.describe_kit:
            return _describe_kit(args.describe_kit, args.catalog)
        if args.verify_receipt:
            return _verify_receipt(args.verify_receipt)
        if not args.kit or not args.input:
            parser.print_help()
            return 2
        if args.kit not in kit_ids():
            print("error: unknown kit %r (known: %s)" % (args.kit, ", ".join(kit_ids())), file=sys.stderr)
            return 2
        command = "python -m conformance.run " + " ".join(shlex.quote(a) for a in args_list)
        _receipt, code = run_kit(
            args.kit,
            args.input,
            args.receipt,
            catalog_path=args.catalog,
            generated_at=args.generated_at,
            strict=args.strict,
            command=command,
            quiet=args.quiet,
        )
        return code
    except (OSError, catalog_mod.CatalogError, messages_mod.MessageError, KeyError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
