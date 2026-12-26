"""gxp-data-integrity —— 药品数据完整性 / GxP 域符合性检查。

输入是「数据完整性卡片」（记录级 JSON 投影，见 ``kits/gxp-data-integrity/README.md``）。
字段缺失一律 ``NOT_VERIFIED(input_missing)``；只有卡片**声明了**某项却与条款不符时才记
``FAIL``。本工具只判「声明与条款可机器检查子集的一致性」，不判实际质量体系是否有效。

条款来源：21 CFR Part 11（§11.10 / §11.50 / §11.70）、21 CFR Part 211（§211.68 / §211.180）、
EU GMP Annex 11、FDA 数据完整性问答指南（2018，非约束性）。全部条款原文与核验级别见
``standards/catalog.yaml``。
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from .. import result as R
from ..result import FAIL, NOT_VERIFIED, PASS, check

KIT_ID = "gxp-data-integrity"
KIT_VERSION = "0.1.1"
ARTIFACT_KIND = "data-integrity-card"

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIT_DIR = os.path.join(_REPO_ROOT, "kits", KIT_ID)
MESSAGES_PATH = os.path.join(KIT_DIR, "messages.json")

FIELDS = ("count", "bad", "example")
MODIFY_ACTIONS = ("modify", "delete")

DISCLOSURES = (
    "本工具只检查卡片声明与条款可机器检查子集的一致性，不判断质量体系是否实际有效。",
    "绑定到 FDA 数据完整性指南的检查项是口径检查；该指南自述为 nonbinding recommendations。",
    "卡片缺字段一律记 NOT_VERIFIED(input_missing)，不记 FAIL。",
)

_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:?\d{2})?$")


def _card(ctx: R.Context) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    def build():
        try:
            data = json.loads(ctx.text)
        except ValueError as exc:
            return None, "卡片不是合法 JSON：%s" % exc
        if not isinstance(data, dict):
            return None, "卡片根必须是 JSON 对象"
        return data, None

    return ctx.cached("gxp_card", build)


def _get(card: Dict[str, Any], *path: str) -> Tuple[bool, Any]:
    cur: Any = card
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return False, None
        cur = cur[key]
    return True, cur


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() != ""
    if isinstance(value, (list, dict)):
        return len(value) > 0
    return True


def _result(
    ctx: R.Context,
    check_id: str,
    status: str,
    *,
    count: int = 0,
    bad: int = 0,
    example: str = "",
    evidence: Optional[Dict[str, Any]] = None,
    reason: Optional[str] = None,
    detail: str = "",
) -> R.Finding:
    return ctx.finding(
        check_id,
        status,
        reason=reason,
        evidence=evidence,
        detail=detail,
        count=count,
        bad=bad,
        example=example,
    )


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    match = _DATE_RE.match(value.strip())
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def _plus_one_year(value: date) -> date:
    try:
        return value.replace(year=value.year + 1)
    except ValueError:  # 2 月 29 日
        return value.replace(year=value.year + 1, day=28)


def _parse_error(ctx: R.Context, check_id: str) -> Optional[R.Finding]:
    card, err = _card(ctx)
    if card is None:
        return _result(ctx, check_id, NOT_VERIFIED, reason="parse_error", detail=err or "无法解析")
    return None


def _entries(ctx: R.Context) -> Tuple[bool, List[Dict[str, Any]]]:
    card, _err = _card(ctx)
    if card is None:
        return False, []
    ok, trail = _get(card, "audit_trail")
    if not ok or not isinstance(trail, dict):
        return False, []
    ok_e, entries = _get(trail, "entries")
    if not ok_e or not isinstance(entries, list):
        return False, []
    return True, [e for e in entries if isinstance(e, dict)]


def _signatures(ctx: R.Context) -> Tuple[bool, List[Dict[str, Any]]]:
    card, _err = _card(ctx)
    if card is None:
        return False, []
    ok, sigs = _get(card, "signatures")
    if not ok or not isinstance(sigs, list):
        return False, []
    return True, [s for s in sigs if isinstance(s, dict)]


def _authorized_roles(ctx: R.Context) -> Tuple[bool, Dict[str, str], Dict[str, List[str]]]:
    card, _err = _card(ctx)
    if card is None:
        return False, {}, {}
    ok, ac = _get(card, "access_control")
    if not ok or not isinstance(ac, dict):
        return False, {}, {}
    users: Dict[str, str] = {}
    ok_u, raw_users = _get(ac, "authorized_users")
    if ok_u and isinstance(raw_users, list):
        for item in raw_users:
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                users[item["id"]] = str(item.get("role", ""))
    perms: Dict[str, List[str]] = {}
    ok_p, raw_perms = _get(ac, "role_permissions")
    if ok_p and isinstance(raw_perms, dict):
        for role, actions in raw_perms.items():
            if isinstance(actions, list):
                perms[str(role)] = [str(a) for a in actions]
    return True, users, perms


def _label(index: int, item: Dict[str, Any]) -> str:
    ident = item.get("seq", item.get("id", index))
    return "条目 %s" % ident


# ---------------------------------------------------------------------- 21 CFR 11


@check(KIT_ID, "gxp.p11_validation", "P11-11.10a-VALIDATION", "系统验证声明", FIELDS)
def p11_validation(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_validation")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "validation")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p11_validation", NOT_VERIFIED, reason="input_missing", detail="卡片没有 validation 块")
    missing = [f for f in ("report_ref", "version") if not _nonempty(block.get(f))]
    evidence = {"declared_fields": sorted(block.keys()), "missing": missing}
    if missing:
        return _result(
            ctx,
            "gxp.p11_validation",
            FAIL,
            count=2,
            bad=len(missing),
            example="validation.%s 缺失或为空" % missing[0],
            evidence=evidence,
        )
    return _result(ctx, "gxp.p11_validation", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p11_copies", "P11-11.10b-COPIES", "人可读与电子副本", FIELDS)
def p11_copies(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_copies")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "copies")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p11_copies", NOT_VERIFIED, reason="input_missing", detail="卡片没有 copies 块")
    bad = [f for f in ("human_readable", "electronic") if block.get(f) is not True]
    evidence = {"declared_fields": sorted(block.keys()), "bad": bad}
    if bad:
        return _result(
            ctx, "gxp.p11_copies", FAIL, count=2, bad=len(bad), example="copies.%s 不为 true" % bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.p11_copies", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p11_retrieval", "P11-11.10c-RETENTION", "保留期内准确即时检索", FIELDS)
def p11_retrieval(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_retrieval")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "retrieval")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p11_retrieval", NOT_VERIFIED, reason="input_missing", detail="卡片没有 retrieval 块")
    bad = [f for f in ("ready_retrieval", "throughout_retention") if block.get(f) is not True]
    evidence = {"declared_fields": sorted(block.keys()), "bad": bad}
    if bad:
        return _result(
            ctx, "gxp.p11_retrieval", FAIL, count=2, bad=len(bad), example="retrieval.%s 不为 true" % bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.p11_retrieval", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p11_access", "P11-11.10d-ACCESS", "访问控制与授权人员清单", FIELDS)
def p11_access(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_access")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "access_control")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p11_access", NOT_VERIFIED, reason="input_missing", detail="卡片没有 access_control 块")
    bad: List[str] = []
    if not _nonempty(block.get("mechanism")):
        bad.append("access_control.mechanism 缺失或为空")
    users = block.get("authorized_users")
    if not isinstance(users, list) or not users:
        bad.append("access_control.authorized_users 缺失或为空")
    evidence = {"declared_fields": sorted(block.keys()), "authorized_user_count": len(users) if isinstance(users, list) else 0}
    if bad:
        return _result(ctx, "gxp.p11_access", FAIL, count=2, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.p11_access", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p11_audit_trail", "P11-11.10e-AUDIT-TRAIL", "安全、计算机生成、带时间戳的审计轨迹", FIELDS)
def p11_audit_trail(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_audit_trail")
    if err:
        return err
    card, _ = _card(ctx)
    ok, trail = _get(card, "audit_trail")
    if not ok or not isinstance(trail, dict):
        return _result(ctx, "gxp.p11_audit_trail", NOT_VERIFIED, reason="input_missing", detail="卡片没有 audit_trail 块")
    has_entries, entries = _entries(ctx)
    if not has_entries or not entries:
        return _result(
            ctx,
            "gxp.p11_audit_trail",
            NOT_VERIFIED,
            reason="input_missing",
            detail="audit_trail.entries 缺失或为空，无法判定",
        )
    bad: List[str] = []
    if trail.get("computer_generated") is not True:
        bad.append("audit_trail.computer_generated 不为 true")
    if trail.get("secure") is not True:
        bad.append("audit_trail.secure 不为 true")
    for idx, entry in enumerate(entries):
        label = _label(idx, entry)
        if not _nonempty(entry.get("actor")):
            bad.append("%s 缺少 actor" % label)
        if not _nonempty(entry.get("action")):
            bad.append("%s 缺少 action" % label)
        if not _nonempty(entry.get("at")):
            bad.append("%s 缺少 at（时间戳）" % label)
        if str(entry.get("action")) in MODIFY_ACTIONS and "old_value" not in entry:
            bad.append("%s 是 %s 却没有 old_value（会掩盖既有信息）" % (label, entry.get("action")))
        elif str(entry.get("action")) in MODIFY_ACTIONS and entry.get("old_value") is None:
            bad.append("%s 的 old_value 为空（会掩盖既有信息）" % label)
    evidence = {
        "entry_count": len(entries),
        "computer_generated": trail.get("computer_generated"),
        "secure": trail.get("secure"),
        "bad_count": len(bad),
    }
    if bad:
        return _result(ctx, "gxp.p11_audit_trail", FAIL, count=len(entries), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.p11_audit_trail", PASS, count=len(entries), evidence=evidence)


@check(KIT_ID, "gxp.p11_audit_retention", "P11-11.10e-AUDIT-RETENTION", "审计轨迹保留期不短于记录保留期", FIELDS)
def p11_audit_retention(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_audit_retention")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "retention")
    if not ok or not isinstance(block, dict):
        return _result(
            ctx, "gxp.p11_audit_retention", NOT_VERIFIED, reason="input_missing", detail="卡片没有 retention 块"
        )
    record_until = _parse_date(block.get("record_until"))
    audit_until = _parse_date(block.get("audit_trail_until"))
    if record_until is None or audit_until is None:
        return _result(
            ctx,
            "gxp.p11_audit_retention",
            NOT_VERIFIED,
            reason="parse_error",
            detail="retention.record_until / audit_trail_until 缺失或不是 YYYY-MM-DD",
        )
    evidence = {"record_until": record_until.isoformat(), "audit_trail_until": audit_until.isoformat()}
    if audit_until < record_until:
        return _result(
            ctx,
            "gxp.p11_audit_retention",
            FAIL,
            count=2,
            bad=1,
            example="audit_trail_until=%s 早于 record_until=%s" % (audit_until, record_until),
            evidence=evidence,
        )
    return _result(ctx, "gxp.p11_audit_retention", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p11_authority", "P11-11.10g-AUTHORITY", "权限检查", FIELDS)
def p11_authority(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p11_authority")
    if err:
        return err
    has_ac, users, perms = _authorized_roles(ctx)
    if not has_ac:
        return _result(ctx, "gxp.p11_authority", NOT_VERIFIED, reason="input_missing", detail="卡片没有 access_control 块")
    has_entries, entries = _entries(ctx)
    has_sigs, sigs = _signatures(ctx)
    if not has_entries and not has_sigs:
        return _result(
            ctx, "gxp.p11_authority", NOT_VERIFIED, reason="input_missing", detail="卡片既没有审计条目也没有签名"
        )
    bad: List[str] = []
    checked = 0
    items: List[Tuple[str, Dict[str, Any], str]] = []
    for idx, entry in enumerate(entries):
        items.append((_label(idx, entry), entry, str(entry.get("action", ""))))
    for idx, sig in enumerate(sigs):
        items.append(("签名 %s" % sig.get("id", idx), sig, "sign"))
    for label, item, action in items:
        checked += 1
        if not _nonempty(item.get("authority")):
            bad.append("%s 缺少 authority（权限依据）" % label)
            continue
        actor = item.get("actor")
        if not isinstance(actor, str) or actor not in users:
            bad.append("%s 的 actor=%r 不在授权人员清单内，无法确认权限" % (label, actor))
            continue
        role = users[actor]
        if perms:
            allowed = perms.get(role)
            if allowed is None:
                bad.append("%s 的角色 %r 没有声明任何权限" % (label, role))
            elif action and action not in allowed:
                bad.append("%s 的角色 %r 未被授权执行 %r" % (label, role, action))
    evidence = {"checked": checked, "bad_count": len(bad), "role_permissions_declared": bool(perms)}
    if bad:
        return _result(ctx, "gxp.p11_authority", FAIL, count=checked, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.p11_authority", PASS, count=checked, evidence=evidence)


def _signature_field(ctx: R.Context, check_id: str, field: str, label: str) -> R.Finding:
    err = _parse_error(ctx, check_id)
    if err:
        return err
    has_sigs, sigs = _signatures(ctx)
    if not has_sigs or not sigs:
        return _result(ctx, check_id, NOT_VERIFIED, reason="input_missing", detail="卡片没有 signatures 列表")
    bad: List[str] = []
    for idx, sig in enumerate(sigs):
        value = sig.get(field)
        if not _nonempty(value):
            bad.append("签名 %s 缺少 %s" % (sig.get("id", idx), label))
            continue
        if field == "executed_at" and not _DATETIME_RE.match(str(value).strip()):
            bad.append("签名 %s 的 executed_at=%r 不含日期与时间" % (sig.get("id", idx), value))
    evidence = {"signature_count": len(sigs), "bad_count": len(bad)}
    if bad:
        return _result(ctx, check_id, FAIL, count=len(sigs), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, check_id, PASS, count=len(sigs), evidence=evidence)


@check(KIT_ID, "gxp.p11_sig_name", "P11-11.50a1-NAME", "签名含签署人印刷姓名", FIELDS)
def p11_sig_name(ctx: R.Context) -> R.Finding:
    return _signature_field(ctx, "gxp.p11_sig_name", "printed_name", "printed_name")


@check(KIT_ID, "gxp.p11_sig_datetime", "P11-11.50a2-DATETIME", "签名含签署日期与时间", FIELDS)
def p11_sig_datetime(ctx: R.Context) -> R.Finding:
    return _signature_field(ctx, "gxp.p11_sig_datetime", "executed_at", "executed_at")


@check(KIT_ID, "gxp.p11_sig_meaning", "P11-11.50a3-MEANING", "签名含含义", FIELDS)
def p11_sig_meaning(ctx: R.Context) -> R.Finding:
    return _signature_field(ctx, "gxp.p11_sig_meaning", "meaning", "meaning")


def _signature_link(ctx: R.Context, check_id: str) -> R.Finding:
    err = _parse_error(ctx, check_id)
    if err:
        return err
    card, _ = _card(ctx)
    ok_rec, record = _get(card, "record")
    record_sha = record.get("sha256") if ok_rec and isinstance(record, dict) else None
    if not _nonempty(record_sha):
        return _result(ctx, check_id, NOT_VERIFIED, reason="input_missing", detail="record.sha256 缺失或为空")
    has_sigs, sigs = _signatures(ctx)
    if not has_sigs or not sigs:
        return _result(ctx, check_id, NOT_VERIFIED, reason="input_missing", detail="卡片没有 signatures 列表")
    bad: List[str] = []
    for idx, sig in enumerate(sigs):
        linked = sig.get("record_sha256")
        if not _nonempty(linked):
            bad.append("签名 %s 缺少 record_sha256（未与记录绑定）" % sig.get("id", idx))
        elif linked != record_sha:
            bad.append("签名 %s 的 record_sha256 与记录哈希不一致" % sig.get("id", idx))
    evidence = {"signature_count": len(sigs), "record_sha256": record_sha, "bad_count": len(bad)}
    if bad:
        return _result(ctx, check_id, FAIL, count=len(sigs), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, check_id, PASS, count=len(sigs), evidence=evidence)


@check(KIT_ID, "gxp.p11_sig_linking", "P11-11.70-LINKING", "签名与记录绑定", FIELDS)
def p11_sig_linking(ctx: R.Context) -> R.Finding:
    return _signature_link(ctx, "gxp.p11_sig_linking")


# ---------------------------------------------------------------------- 21 CFR 211


@check(KIT_ID, "gxp.p211_authorized_changes", "P211-211.68b-AUTHORIZED-CHANGES", "变更只能由授权人员发起", FIELDS)
def p211_authorized_changes(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_authorized_changes")
    if err:
        return err
    has_ac, users, _perms = _authorized_roles(ctx)
    if not has_ac:
        return _result(
            ctx, "gxp.p211_authorized_changes", NOT_VERIFIED, reason="input_missing", detail="卡片没有 access_control 块"
        )
    has_entries, entries = _entries(ctx)
    if not has_entries or not entries:
        return _result(
            ctx,
            "gxp.p211_authorized_changes",
            NOT_VERIFIED,
            reason="input_missing",
            detail="audit_trail.entries 缺失或为空，无法判定",
        )
    bad: List[str] = []
    for idx, entry in enumerate(entries):
        actor = entry.get("actor")
        if not isinstance(actor, str) or actor not in users:
            bad.append("%s 的 actor=%r 不在授权人员清单内" % (_label(idx, entry), actor))
    evidence = {"entry_count": len(entries), "authorized_user_count": len(users), "bad_count": len(bad)}
    if bad:
        return _result(
            ctx, "gxp.p211_authorized_changes", FAIL, count=len(entries), bad=len(bad), example=bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.p211_authorized_changes", PASS, count=len(entries), evidence=evidence)


@check(KIT_ID, "gxp.p211_io_verification", "P211-211.68b-IO-VERIFICATION", "输入输出准确性核对", FIELDS)
def p211_io_verification(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_io_verification")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "io_verification")
    if not ok or not isinstance(block, dict):
        return _result(
            ctx, "gxp.p211_io_verification", NOT_VERIFIED, reason="input_missing", detail="卡片没有 io_verification 块"
        )
    missing = [f for f in ("method", "frequency", "basis") if not _nonempty(block.get(f))]
    evidence = {"declared_fields": sorted(block.keys()), "missing": missing}
    if missing:
        return _result(
            ctx,
            "gxp.p211_io_verification",
            FAIL,
            count=3,
            bad=len(missing),
            example="io_verification.%s 缺失或为空" % missing[0],
            evidence=evidence,
        )
    return _result(ctx, "gxp.p211_io_verification", PASS, count=3, evidence=evidence)


@check(KIT_ID, "gxp.p211_backup", "P211-211.68b-BACKUP", "数据备份文件", FIELDS)
def p211_backup(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_backup")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "backup")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p211_backup", NOT_VERIFIED, reason="input_missing", detail="卡片没有 backup 块")
    evidence = {"declared_fields": sorted(block.keys()), "exists": block.get("exists")}
    if block.get("exists") is not True:
        return _result(
            ctx, "gxp.p211_backup", FAIL, count=1, bad=1, example="backup.exists 不为 true", evidence=evidence
        )
    return _result(ctx, "gxp.p211_backup", PASS, count=1, evidence=evidence)


@check(KIT_ID, "gxp.p211_retention", "P211-211.180a-RETENTION", "批记录保留至有效期后至少 1 年", FIELDS)
def p211_retention(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_retention")
    if err:
        return err
    card, _ = _card(ctx)
    ok_b, batch = _get(card, "batch")
    ok_r, retention = _get(card, "retention")
    expiration = _parse_date(batch.get("expiration_date")) if ok_b and isinstance(batch, dict) else None
    record_until = _parse_date(retention.get("record_until")) if ok_r and isinstance(retention, dict) else None
    if expiration is None:
        return _result(
            ctx,
            "gxp.p211_retention",
            NOT_VERIFIED,
            reason="input_missing",
            detail="batch.expiration_date 缺失或不是 YYYY-MM-DD；条款对无有效期 OTC 另有 3 年规则，本工具不判定",
        )
    if record_until is None:
        return _result(
            ctx,
            "gxp.p211_retention",
            NOT_VERIFIED,
            reason="input_missing",
            detail="retention.record_until 缺失或不是 YYYY-MM-DD",
        )
    required = _plus_one_year(expiration)
    evidence = {
        "expiration_date": expiration.isoformat(),
        "record_until": record_until.isoformat(),
        "required_until": required.isoformat(),
    }
    if record_until < required:
        return _result(
            ctx,
            "gxp.p211_retention",
            FAIL,
            count=1,
            bad=1,
            example="record_until=%s 早于 有效期+1 年=%s" % (record_until, required),
            evidence=evidence,
        )
    return _result(ctx, "gxp.p211_retention", PASS, count=1, evidence=evidence)


@check(KIT_ID, "gxp.p211_availability", "P211-211.180c-AVAILABILITY", "保留期内可随时供授权检查", FIELDS)
def p211_availability(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_availability")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "availability")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.p211_availability", NOT_VERIFIED, reason="input_missing", detail="卡片没有 availability 块")
    bad: List[str] = []
    if not _nonempty(block.get("establishment")):
        bad.append("availability.establishment 缺失或为空")
    if block.get("readily_available") is not True:
        bad.append("availability.readily_available 不为 true")
    evidence = {"declared_fields": sorted(block.keys()), "bad": bad}
    if bad:
        return _result(ctx, "gxp.p211_availability", FAIL, count=2, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.p211_availability", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.p211_original_or_copy", "P211-211.180d-ORIGINAL-OR-TRUE-COPY", "原始记录或真实副本", FIELDS)
def p211_original_or_copy(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.p211_original_or_copy")
    if err:
        return err
    card, _ = _card(ctx)
    ok, record = _get(card, "record")
    if not ok or not isinstance(record, dict):
        return _result(
            ctx, "gxp.p211_original_or_copy", NOT_VERIFIED, reason="input_missing", detail="卡片没有 record 块"
        )
    original = record.get("original")
    if original is True:
        return _result(
            ctx, "gxp.p211_original_or_copy", PASS, count=1, evidence={"original": True, "true_copy": record.get("true_copy")}
        )
    if original is False:
        true_copy = record.get("true_copy")
        if not isinstance(true_copy, dict) or not _nonempty(true_copy.get("method")):
            return _result(
                ctx,
                "gxp.p211_original_or_copy",
                FAIL,
                count=1,
                bad=1,
                example="record.original=false 但 record.true_copy.method 缺失或为空",
                evidence={"original": False, "true_copy": true_copy},
            )
        return _result(
            ctx, "gxp.p211_original_or_copy", PASS, count=1, evidence={"original": False, "true_copy": true_copy}
        )
    return _result(
        ctx,
        "gxp.p211_original_or_copy",
        NOT_VERIFIED,
        reason="input_missing",
        detail="record.original 既不是 true 也不是 false，无法判定",
    )


# ---------------------------------------------------------------------- EU Annex 11


@check(KIT_ID, "gxp.a11_validation_doc", "A11-4.1-VALIDATION-DOC", "验证文档覆盖生命周期", FIELDS)
def a11_validation_doc(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_validation_doc")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "validation")
    if not ok or not isinstance(block, dict):
        return _result(
            ctx, "gxp.a11_validation_doc", NOT_VERIFIED, reason="input_missing", detail="卡片没有 validation 块"
        )
    evidence = {"declared_fields": sorted(block.keys()), "lifecycle_steps_covered": block.get("lifecycle_steps_covered")}
    if block.get("lifecycle_steps_covered") is not True:
        return _result(
            ctx,
            "gxp.a11_validation_doc",
            FAIL,
            count=1,
            bad=1,
            example="validation.lifecycle_steps_covered 不为 true",
            evidence=evidence,
        )
    return _result(ctx, "gxp.a11_validation_doc", PASS, count=1, evidence=evidence)


@check(KIT_ID, "gxp.a11_change_control", "A11-4.2-CHANGE-CONTROL-DEVIATIONS", "变更控制与偏差报告", FIELDS)
def a11_change_control(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_change_control")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "validation")
    if not ok or not isinstance(block, dict):
        return _result(
            ctx, "gxp.a11_change_control", NOT_VERIFIED, reason="input_missing", detail="卡片没有 validation 块"
        )
    missing = [f for f in ("change_control_refs", "deviations") if f not in block]
    if missing:
        return _result(
            ctx,
            "gxp.a11_change_control",
            NOT_VERIFIED,
            reason="input_missing",
            detail="validation.%s 未声明；条款写明 change control 为 if applicable，本工具不代为判定" % missing[0],
        )
    bad = [f for f in ("change_control_refs", "deviations") if not isinstance(block.get(f), list)]
    evidence = {
        "change_control_refs": block.get("change_control_refs"),
        "deviations": block.get("deviations"),
        "bad": bad,
    }
    if bad:
        return _result(
            ctx,
            "gxp.a11_change_control",
            FAIL,
            count=2,
            bad=len(bad),
            example="validation.%s 不是列表" % bad[0],
            evidence=evidence,
        )
    return _result(ctx, "gxp.a11_change_control", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.a11_builtin_checks", "A11-5-BUILT-IN-CHECKS", "与外部系统交换数据时的内置校验", FIELDS)
def a11_builtin_checks(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_builtin_checks")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "system_interfaces")
    if not ok or not isinstance(block, dict):
        return _result(
            ctx, "gxp.a11_builtin_checks", NOT_VERIFIED, reason="input_missing", detail="卡片没有 system_interfaces 块"
        )
    exchanges = block.get("exchanges_data")
    if exchanges is False:
        return _result(
            ctx,
            "gxp.a11_builtin_checks",
            NOT_VERIFIED,
            reason="not_applicable",
            detail="卡片声明不与其他系统电子交换数据，本条款不适用",
        )
    if exchanges is not True:
        return _result(
            ctx,
            "gxp.a11_builtin_checks",
            NOT_VERIFIED,
            reason="input_missing",
            detail="system_interfaces.exchanges_data 既不是 true 也不是 false",
        )
    evidence = {"declared_fields": sorted(block.keys())}
    if not _nonempty(block.get("builtin_checks")):
        return _result(
            ctx,
            "gxp.a11_builtin_checks",
            FAIL,
            count=1,
            bad=1,
            example="system_interfaces.builtin_checks 缺失或为空",
            evidence=evidence,
        )
    return _result(ctx, "gxp.a11_builtin_checks", PASS, count=1, evidence=evidence)


@check(KIT_ID, "gxp.a11_accuracy_check", "A11-6-ACCURACY-CHECK", "关键人工录入数据的附加核对", FIELDS)
def a11_accuracy_check(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_accuracy_check")
    if err:
        return err
    card, _ = _card(ctx)
    ok, entries = _get(card, "manual_entries")
    if not ok or not isinstance(entries, list):
        return _result(
            ctx, "gxp.a11_accuracy_check", NOT_VERIFIED, reason="input_missing", detail="卡片没有 manual_entries 列表"
        )
    items = [e for e in entries if isinstance(e, dict)]
    if not items:
        return _result(
            ctx, "gxp.a11_accuracy_check", NOT_VERIFIED, reason="input_missing", detail="manual_entries 为空，无法判定"
        )
    bad: List[str] = []
    undecided: List[str] = []
    for idx, item in enumerate(items):
        critical = item.get("critical")
        if not isinstance(critical, bool):
            undecided.append("manual_entries[%d].critical 不是布尔值" % idx)
            continue
        if not critical:
            continue
        verification = item.get("verification")
        if not isinstance(verification, dict) or not _nonempty(verification.get("method")):
            bad.append("manual_entries[%d] 标记为关键但没有 verification.method" % idx)
    evidence = {"entry_count": len(items), "bad_count": len(bad), "undecided_count": len(undecided)}
    if undecided:
        return _result(
            ctx,
            "gxp.a11_accuracy_check",
            NOT_VERIFIED,
            reason="input_missing",
            evidence=evidence,
            detail=undecided[0],
        )
    if bad:
        return _result(ctx, "gxp.a11_accuracy_check", FAIL, count=len(items), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.a11_accuracy_check", PASS, count=len(items), evidence=evidence)


@check(KIT_ID, "gxp.a11_storage", "A11-7.1-STORAGE", "数据存储的物理与电子保护", FIELDS)
def a11_storage(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_storage")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "storage")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.a11_storage", NOT_VERIFIED, reason="input_missing", detail="卡片没有 storage 块")
    missing = [f for f in ("physical", "electronic", "accessibility_checked_at") if not _nonempty(block.get(f))]
    evidence = {"declared_fields": sorted(block.keys()), "missing": missing}
    if missing:
        return _result(
            ctx,
            "gxp.a11_storage",
            FAIL,
            count=3,
            bad=len(missing),
            example="storage.%s 缺失或为空" % missing[0],
            evidence=evidence,
        )
    return _result(ctx, "gxp.a11_storage", PASS, count=3, evidence=evidence)


@check(KIT_ID, "gxp.a11_backup", "A11-7.2-BACKUP", "定期备份与恢复能力检查", FIELDS)
def a11_backup(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_backup")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "backup")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.a11_backup", NOT_VERIFIED, reason="input_missing", detail="卡片没有 backup 块")
    bad: List[str] = []
    if block.get("exists") is not True:
        bad.append("backup.exists 不为 true")
    if not _nonempty(block.get("restore_checked_at")):
        bad.append("backup.restore_checked_at 缺失或为空")
    evidence = {"declared_fields": sorted(block.keys()), "bad": bad}
    if bad:
        return _result(ctx, "gxp.a11_backup", FAIL, count=2, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "gxp.a11_backup", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.a11_audit_reason", "A11-9-AUDIT-TRAIL-REASON", "变更或删除须记录理由", FIELDS)
def a11_audit_reason(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_audit_reason")
    if err:
        return err
    has_entries, entries = _entries(ctx)
    if not has_entries or not entries:
        return _result(
            ctx, "gxp.a11_audit_reason", NOT_VERIFIED, reason="input_missing", detail="audit_trail.entries 缺失或为空"
        )
    relevant = [(idx, e) for idx, e in enumerate(entries) if str(e.get("action")) in MODIFY_ACTIONS]
    if not relevant:
        return _result(
            ctx,
            "gxp.a11_audit_reason",
            NOT_VERIFIED,
            reason="not_applicable",
            detail="审计条目中没有 modify / delete 动作，本条款不适用",
        )
    bad: List[str] = []
    for idx, entry in relevant:
        if not _nonempty(entry.get("reason")):
            bad.append("%s（%s）缺少 reason" % (_label(idx, entry), entry.get("action")))
    evidence = {"relevant_entries": len(relevant), "bad_count": len(bad)}
    if bad:
        return _result(
            ctx, "gxp.a11_audit_reason", FAIL, count=len(relevant), bad=len(bad), example=bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.a11_audit_reason", PASS, count=len(relevant), evidence=evidence)


@check(KIT_ID, "gxp.a11_audit_review", "A11-9-AUDIT-TRAIL-REVIEW", "审计轨迹可读且定期审核", FIELDS)
def a11_audit_review(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_audit_review")
    if err:
        return err
    card, _ = _card(ctx)
    ok, trail = _get(card, "audit_trail")
    if not ok or not isinstance(trail, dict):
        return _result(ctx, "gxp.a11_audit_review", NOT_VERIFIED, reason="input_missing", detail="卡片没有 audit_trail 块")
    ok_r, review = _get(trail, "review")
    if not ok_r or not isinstance(review, dict):
        return _result(
            ctx, "gxp.a11_audit_review", NOT_VERIFIED, reason="input_missing", detail="audit_trail.review 缺失"
        )
    missing = [f for f in ("reviewer", "at") if not _nonempty(review.get(f))]
    evidence = {"declared_fields": sorted(review.keys()), "missing": missing}
    if missing:
        return _result(
            ctx,
            "gxp.a11_audit_review",
            FAIL,
            count=2,
            bad=len(missing),
            example="audit_trail.review.%s 缺失或为空" % missing[0],
            evidence=evidence,
        )
    return _result(ctx, "gxp.a11_audit_review", PASS, count=2, evidence=evidence)


@check(KIT_ID, "gxp.a11_security", "A11-12.1-SECURITY", "物理与/或逻辑访问控制", FIELDS)
def a11_security(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_security")
    if err:
        return err
    card, _ = _card(ctx)
    ok, block = _get(card, "access_control")
    if not ok or not isinstance(block, dict):
        return _result(ctx, "gxp.a11_security", NOT_VERIFIED, reason="input_missing", detail="卡片没有 access_control 块")
    evidence = {"declared_fields": sorted(block.keys())}
    if not _nonempty(block.get("mechanism")):
        return _result(
            ctx, "gxp.a11_security", FAIL, count=1, bad=1, example="access_control.mechanism 缺失或为空", evidence=evidence
        )
    return _result(ctx, "gxp.a11_security", PASS, count=1, evidence=evidence)


@check(KIT_ID, "gxp.a11_operator_identity", "A11-12.4-OPERATOR-IDENTITY", "记录操作者身份与日期时间", FIELDS)
def a11_operator_identity(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.a11_operator_identity")
    if err:
        return err
    has_entries, entries = _entries(ctx)
    if not has_entries or not entries:
        return _result(
            ctx, "gxp.a11_operator_identity", NOT_VERIFIED, reason="input_missing", detail="audit_trail.entries 缺失或为空"
        )
    bad: List[str] = []
    for idx, entry in enumerate(entries):
        label = _label(idx, entry)
        if not _nonempty(entry.get("actor")):
            bad.append("%s 缺少 actor" % label)
        if not _nonempty(entry.get("at")):
            bad.append("%s 缺少 at" % label)
    evidence = {"entry_count": len(entries), "bad_count": len(bad)}
    if bad:
        return _result(
            ctx, "gxp.a11_operator_identity", FAIL, count=len(entries), bad=len(bad), example=bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.a11_operator_identity", PASS, count=len(entries), evidence=evidence)


@check(KIT_ID, "gxp.a11_sig_link", "A11-14b-SIGNATURE-LINK", "电子签名与记录永久绑定", FIELDS)
def a11_sig_link(ctx: R.Context) -> R.Finding:
    return _signature_link(ctx, "gxp.a11_sig_link")


@check(KIT_ID, "gxp.a11_sig_time", "A11-14c-SIGNATURE-TIME", "电子签名含应用时间与日期", FIELDS)
def a11_sig_time(ctx: R.Context) -> R.Finding:
    return _signature_field(ctx, "gxp.a11_sig_time", "executed_at", "executed_at")


# ---------------------------------------------------------------------- FDA 指南


@check(KIT_ID, "gxp.fda_audit_trail_def", "FDA-DI-Q1c-AUDIT-TRAIL-DEF", "审计轨迹可重建事件过程", FIELDS)
def fda_audit_trail_def(ctx: R.Context) -> R.Finding:
    err = _parse_error(ctx, "gxp.fda_audit_trail_def")
    if err:
        return err
    has_entries, entries = _entries(ctx)
    if not has_entries or not entries:
        return _result(
            ctx, "gxp.fda_audit_trail_def", NOT_VERIFIED, reason="input_missing", detail="audit_trail.entries 缺失或为空"
        )
    bad: List[str] = []
    for idx, entry in enumerate(entries):
        label = _label(idx, entry)
        action = str(entry.get("action", ""))
        for field in ("action", "actor", "at"):
            if not _nonempty(entry.get(field)):
                bad.append("%s 缺少 %s" % (label, field))
        if action in MODIFY_ACTIONS:
            if not _nonempty(entry.get("field")):
                bad.append("%s 是 %s 却没有 field（无法定位被改字段）" % (label, action))
            if "old_value" not in entry or entry.get("old_value") is None:
                bad.append("%s 是 %s 却没有 old_value（无法重建旧值）" % (label, action))
            if action == "modify" and "new_value" not in entry:
                bad.append("%s 是 modify 却没有 new_value" % label)
    evidence = {"entry_count": len(entries), "bad_count": len(bad)}
    if bad:
        return _result(
            ctx, "gxp.fda_audit_trail_def", FAIL, count=len(entries), bad=len(bad), example=bad[0], evidence=evidence
        )
    return _result(ctx, "gxp.fda_audit_trail_def", PASS, count=len(entries), evidence=evidence)
