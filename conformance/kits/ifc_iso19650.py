"""ifc-iso19650 —— BIM 域符合性检查（IFC4 ADD2 TC1 EXPRESS 约束 + ISO 19650 人工核查）。

机器检查项只覆盖 ``standards/catalog.yaml`` 中 ``verification = verified`` 的 EXPRESS
约束（属性类型、WHERE 规则、UNIQUE 约束、全局 RULE）。ISO 19650 的条款级正文在本环境
未取得（付费标准），因此 ISO 19650 相关条目只产出人工核查清单（NOT_VERIFIED /
``manual_review``），由运行器根据目录自动追加。

**能力边界**

* 只支持 ``FILE_SCHEMA`` 声明为 ``IFC4`` 的文件；其他模式（如 IFC4X3、IFC2X3）一律
  ``NOT_VERIFIED``（``reason = unsupported``），本工具不声称覆盖 IFC4.3。
* 解析器基于 ISO 10303-21 明文编码的公开示例与团队产物实现，规范正文未核；该假设写入
  回执 ``disclosures``，解析成功不等于符合 ISO 10303-21。
* ``ifc.context_same_wcs`` 只在多个上下文引用同一 ``WorldCoordinateSystem`` 且精度文本
  相同时判 PASS；需要几何比较时记 ``NOT_VERIFIED``（``reason = not_implemented``）。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from .. import result as R
from ..result import FAIL, NOT_VERIFIED, PASS, check
from ..step import StepDerived, StepError, StepFile, StepInstance, StepRef, parse_step

KIT_ID = "ifc-iso19650"
KIT_VERSION = "0.1.0"
ARTIFACT_KIND = "ifc"
SUPPORTED_SCHEMA = "IFC4"

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIT_DIR = os.path.join(_REPO_ROOT, "kits", KIT_ID)
ENTITY_TABLE_PATH = os.path.join(KIT_DIR, "schema", "ifc4_add2_tc1_entities.json")
MESSAGES_PATH = os.path.join(KIT_DIR, "messages.json")

DISCLOSURES = (
    "IFC 解析器按 ISO 10303-21 明文编码的公开示例与团队产物实现；ISO 10303-21 正文未核"
    "（见 standards/catalog.yaml 的 iso-10303-21 条目），解析成功不等于符合该标准。",
    "机器检查项只覆盖 IFC4 ADD2 TC1 EXPRESS 中已核的约束子集；概念模板、MVD、几何与属性语义"
    "不在本工具判定范围内。",
    "本工具不声称覆盖 IFC4.3 / ISO 16739-1:2024；FILE_SCHEMA 非 IFC4 的输入一律 NOT_VERIFIED。",
)


def _load_table() -> Dict[str, Any]:
    with open(ENTITY_TABLE_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _table(ctx: R.Context) -> Dict[str, Any]:
    return ctx.cached("ifc_table", _load_table)


def _stepfile(ctx: R.Context) -> Tuple[Optional[StepFile], Optional[str]]:
    def build():
        try:
            step = parse_step(ctx.text)
        except StepError as exc:
            return None, "STEP 解析失败：%s" % exc
        if not step.encoding_declared and not step.instances:
            return None, "未识别到 ISO-10303-21 交换结构（缺少 ISO-10303-21 声明且没有实例）"
        return step, None

    return ctx.cached("ifc_step", build)


def _schema(ctx: R.Context) -> Tuple[bool, str, List[str]]:
    def build():
        step, err = _stepfile(ctx)
        if step is None:
            return False, err or "无法解析", []
        declared = step.file_schema()
        if not declared:
            return False, "头段缺少 FILE_SCHEMA，无法确认模式", []
        if set(declared) == {SUPPORTED_SCHEMA}:
            return True, "", declared
        return (
            False,
            "FILE_SCHEMA 声明为 %s，本工具只支持 %s"
            % (", ".join(sorted(set(declared))), SUPPORTED_SCHEMA),
            declared,
        )

    return ctx.cached("ifc_schema", build)


def _gate(ctx: R.Context, check_id: str) -> Optional[R.Finding]:
    """解析失败或模式不支持时返回 NOT_VERIFIED；否则返回 None。"""
    step, err = _stepfile(ctx)
    if step is None:
        return ctx.finding(check_id, NOT_VERIFIED, reason="parse_error", detail=err or "无法解析")
    supported, detail, _declared = _schema(ctx)
    if not supported:
        return ctx.finding(check_id, NOT_VERIFIED, reason="unsupported", detail=detail)
    return None


def _is_sub(table: Dict[str, Any], type_upper: str, ancestor: str) -> bool:
    """判断实体类型是否等于或继承自 ``ancestor``（大小写不敏感）。"""
    entities = table["entities"]
    ancestor_upper = ancestor.upper()
    seen = set()
    stack = [type_upper.upper()]
    while stack:
        cur = stack.pop()
        if cur == ancestor_upper:
            return True
        if cur in seen:
            continue
        seen.add(cur)
        entry = entities.get(cur)
        if not entry:
            continue
        stack.extend(s.upper() for s in entry.get("supertypes") or [])
    return False


def _attr_index(table: Dict[str, Any], type_upper: str, attr: str) -> Optional[int]:
    entry = table["entities"].get(type_upper)
    if not entry:
        return None
    for idx, name in enumerate(entry.get("attrs") or []):
        if name.rstrip("?*") == attr:
            return idx
    return None


def _arg(ctx: R.Context, inst: StepInstance, attr: str) -> Tuple[bool, Any]:
    """返回 (属性是否存在, 值)。属性缺失或实体类型未知时返回 (False, None)。"""
    table = _table(ctx)
    idx = _attr_index(table, inst.type, attr)
    if idx is None or idx >= len(inst.args):
        return False, None
    return True, inst.args[idx]


def _instances(ctx: R.Context, ancestor: str) -> List[StepInstance]:
    def build():
        step, _err = _stepfile(ctx)
        if step is None:
            return []
        table = _table(ctx)
        out = [step.instances[i] for i in step.order if _is_sub(table, step.instances[i].type, ancestor)]
        return out

    return ctx.cached("ifc_instances_" + ancestor.upper(), build)


def _resolve(ctx: R.Context, value: Any) -> Optional[StepInstance]:
    step, _err = _stepfile(ctx)
    if step is None or not isinstance(value, StepRef):
        return None
    return step.get(value)


def _effective(ctx: R.Context, inst: StepInstance, attr: str, _depth: int = 0) -> Tuple[bool, Any]:
    """取属性的有效值；派生属性（``*``）沿 ``ParentContext`` 继承。

    IFC4 的 ``IfcGeometricRepresentationSubContext`` 把 CoordinateSpaceDimension / Precision /
    WorldCoordinateSystem / TrueNorth 声明为 DERIVE，文件里写成 ``*``，其有效值来自父上下文。
    """
    ok, value = _arg(ctx, inst, attr)
    if not ok:
        return False, None
    if not isinstance(value, StepDerived):
        return True, value
    if _depth > 8:
        return False, None
    ok_parent, parent = _arg(ctx, inst, "ParentContext")
    target = _resolve(ctx, parent) if ok_parent else None
    if target is None:
        return False, None
    return _effective(ctx, target, attr, _depth + 1)


def _describe(inst: StepInstance, note: str) -> str:
    return "#%d %s %s" % (inst.id, inst.type, note)


# ---------------------------------------------------------------------- 检查项


@check(KIT_ID, "ifc.step_encoding", "ISO10303-21-CLEAR-TEXT", "观测 ISO-10303-21 交换结构")
def step_encoding(ctx: R.Context) -> R.Finding:
    step, err = _stepfile(ctx)
    if step is None:
        return ctx.finding(
            "ifc.step_encoding", NOT_VERIFIED, reason="parse_error", detail=err or "无法解析"
        )
    observed = {
        "iso_10303_21_declared": step.encoding_declared,
        "end_marker": step.end_marker,
        "section_order": list(step.section_order),
        "header_entities": step.header_names(),
        "data_instance_count": len(step.instances),
        "parse_warnings": list(step.warnings[:5]),
    }
    return ctx.finding(
        "ifc.step_encoding",
        NOT_VERIFIED,
        reason="clause_unverified",
        evidence={"observed": observed},
        detail="条款未核到公开原文，本工具只输出观测值，不给出 PASS/FAIL",
    )


@check(KIT_ID, "ifc.guid_length", "IFC4-GUID-LENGTH", "GlobalId 定长 22 字符", ("count", "bad", "example"))
def guid_length(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.guid_length")
    if gated:
        return gated
    roots = _instances(ctx, "IfcRoot")
    if not roots:
        return ctx.finding(
            "ifc.guid_length",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcRoot 实例",
        )
    bad: List[str] = []
    for inst in roots:
        ok, value = _arg(ctx, inst, "GlobalId")
        if not ok or not isinstance(value, str) or len(value) != 22:
            shown = "null" if not ok or value is None else ("%r" % value)
            bad.append(_describe(inst, "GlobalId=%s len=%s" % (shown, len(value) if isinstance(value, str) else "n/a")))
    evidence = {"root_instances": len(roots), "bad_count": len(bad)}
    if bad:
        return ctx.finding(
            "ifc.guid_length",
            FAIL,
            evidence=evidence,
            count=len(roots),
            bad=len(bad),
            example=bad[0],
        )
    return ctx.finding("ifc.guid_length", PASS, evidence=evidence, count=len(roots), bad=0, example="")


@check(KIT_ID, "ifc.guid_charset", "IFC4-GUID-CHARSET", "观测 GlobalId 字符集")
def guid_charset(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.guid_charset")
    if gated:
        return gated
    roots = _instances(ctx, "IfcRoot")
    if not roots:
        return ctx.finding(
            "ifc.guid_charset", NOT_VERIFIED, reason="input_missing", detail="文件里没有 IfcRoot 实例"
        )
    charset = set()
    for inst in roots:
        ok, value = _arg(ctx, inst, "GlobalId")
        if ok and isinstance(value, str):
            charset.update(value)
    observed = {
        "root_instances": len(roots),
        "observed_characters": "".join(sorted(charset)),
        "character_count": len(charset),
    }
    return ctx.finding(
        "ifc.guid_charset",
        NOT_VERIFIED,
        reason="clause_unverified",
        evidence={"observed": observed},
        detail="条款未核到公开原文（EXPRESS 只规定定长 22），本工具只输出观测到的字符集",
    )


@check(KIT_ID, "ifc.guid_unique", "IFC4-GUID-UNIQUE", "GlobalId 全文件唯一", ("count", "duplicates", "example"))
def guid_unique(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.guid_unique")
    if gated:
        return gated
    roots = _instances(ctx, "IfcRoot")
    if not roots:
        return ctx.finding(
            "ifc.guid_unique", NOT_VERIFIED, reason="input_missing", detail="文件里没有 IfcRoot 实例"
        )
    seen: Dict[str, List[int]] = {}
    for inst in roots:
        ok, value = _arg(ctx, inst, "GlobalId")
        if ok and isinstance(value, str):
            seen.setdefault(value, []).append(inst.id)
    dupes = {guid: ids for guid, ids in seen.items() if len(ids) > 1}
    evidence = {"root_instances": len(roots), "distinct_guids": len(seen), "duplicate_count": len(dupes)}
    if dupes:
        guid = sorted(dupes)[0]
        example = "GlobalId=%r 出现在 #%s" % (guid, ", #".join(str(i) for i in dupes[guid]))
        return ctx.finding(
            "ifc.guid_unique", FAIL, evidence=evidence, count=len(roots), duplicates=len(dupes), example=example
        )
    return ctx.finding(
        "ifc.guid_unique", PASS, evidence=evidence, count=len(roots), duplicates=0, example=""
    )


@check(KIT_ID, "ifc.single_project", "IFC4-SINGLE-PROJECT", "最多一个 IfcProject", ("count",))
def single_project(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.single_project")
    if gated:
        return gated
    projects = _instances(ctx, "IfcProject")
    evidence = {"project_instances": len(projects), "ids": [p.id for p in projects]}
    if len(projects) > 1:
        return ctx.finding("ifc.single_project", FAIL, evidence=evidence, count=len(projects))
    return ctx.finding("ifc.single_project", PASS, evidence=evidence, count=len(projects))


@check(KIT_ID, "ifc.project_has_name", "IFC4-PROJECT-HAS-NAME", "IfcProject 必须有 Name", ("count", "missing", "example"))
def project_has_name(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.project_has_name")
    if gated:
        return gated
    projects = _instances(ctx, "IfcProject")
    if not projects:
        return ctx.finding(
            "ifc.project_has_name", NOT_VERIFIED, reason="input_missing", detail="文件里没有 IfcProject 实例"
        )
    missing: List[str] = []
    for inst in projects:
        ok, value = _arg(ctx, inst, "Name")
        if not ok or value is None or (isinstance(value, str) and value == ""):
            missing.append(_describe(inst, "Name 缺失"))
    evidence = {"project_instances": len(projects), "missing_count": len(missing)}
    if missing:
        return ctx.finding(
            "ifc.project_has_name", FAIL, evidence=evidence, count=len(projects), missing=len(missing), example=missing[0]
        )
    return ctx.finding(
        "ifc.project_has_name", PASS, evidence=evidence, count=len(projects), missing=0, example=""
    )


@check(KIT_ID, "ifc.project_no_decomposition", "IFC4-PROJECT-NO-DECOMPOSITION", "IfcProject 不得被分解", ("count", "bad", "example"))
def project_no_decomposition(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.project_no_decomposition")
    if gated:
        return gated
    projects = _instances(ctx, "IfcProject")
    if not projects:
        return ctx.finding(
            "ifc.project_no_decomposition",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcProject 实例",
        )
    aggregates = _instances(ctx, "IfcRelAggregates")
    decomposed: Dict[int, List[int]] = {}
    for agg in aggregates:
        ok, related = _arg(ctx, agg, "RelatedObjects")
        if not ok or not isinstance(related, list):
            continue
        for ref in related:
            if isinstance(ref, StepRef):
                decomposed.setdefault(int(ref), []).append(agg.id)
    bad = []
    for inst in projects:
        if inst.id in decomposed:
            bad.append(_describe(inst, "被 IfcRelAggregates #%s 分解" % ", #".join(str(i) for i in decomposed[inst.id])))
    evidence = {"project_instances": len(projects), "aggregate_count": len(aggregates), "bad_count": len(bad)}
    if bad:
        return ctx.finding(
            "ifc.project_no_decomposition", FAIL, evidence=evidence, count=len(projects), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.project_no_decomposition", PASS, evidence=evidence, count=len(projects), bad=0, example=""
    )


@check(KIT_ID, "ifc.project_correct_context", "IFC4-PROJECT-CORRECT-CONTEXT", "项目上下文不得含几何子上下文", ("count", "bad", "example"))
def project_correct_context(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.project_correct_context")
    if gated:
        return gated
    projects = _instances(ctx, "IfcProject")
    if not projects:
        return ctx.finding(
            "ifc.project_correct_context",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcProject 实例",
        )
    table = _table(ctx)
    bad: List[str] = []
    unresolved: List[str] = []
    for inst in projects:
        ok, contexts = _arg(ctx, inst, "RepresentationContexts")
        if not ok or contexts is None:
            continue
        if not isinstance(contexts, list):
            unresolved.append(_describe(inst, "RepresentationContexts 不是列表"))
            continue
        for ref in contexts:
            target = _resolve(ctx, ref)
            if target is None:
                unresolved.append(_describe(inst, "RepresentationContexts 引用无法解析：%s" % ref))
                continue
            if _is_sub(table, target.type, "IFCGEOMETRICREPRESENTATIONSUBCONTEXT"):
                bad.append(_describe(inst, "RepresentationContexts 含几何子上下文 #%d" % target.id))
    evidence = {
        "project_instances": len(projects),
        "bad_count": len(bad),
        "unresolved_count": len(unresolved),
    }
    if unresolved:
        return ctx.finding(
            "ifc.project_correct_context",
            NOT_VERIFIED,
            reason="parse_error",
            evidence=evidence,
            detail="引用无法解析：%s" % unresolved[0],
        )
    if bad:
        return ctx.finding(
            "ifc.project_correct_context", FAIL, evidence=evidence, count=len(projects), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.project_correct_context", PASS, evidence=evidence, count=len(projects), bad=0, example=""
    )


@check(KIT_ID, "ifc.aggregate_no_self_reference", "IFC4-AGGREGATE-NO-SELF-REFERENCE", "IfcRelAggregates 不得自引用", ("count", "bad", "example"))
def aggregate_no_self_reference(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.aggregate_no_self_reference")
    if gated:
        return gated
    aggregates = _instances(ctx, "IfcRelAggregates")
    if not aggregates:
        return ctx.finding(
            "ifc.aggregate_no_self_reference",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcRelAggregates 实例",
        )
    bad: List[str] = []
    for inst in aggregates:
        ok_rel, relating = _arg(ctx, inst, "RelatingObject")
        ok_obj, related = _arg(ctx, inst, "RelatedObjects")
        if not ok_rel or not ok_obj or not isinstance(related, list):
            bad.append(_describe(inst, "RelatingObject / RelatedObjects 缺失或类型不符"))
            continue
        if isinstance(relating, StepRef) and int(relating) in [int(r) for r in related if isinstance(r, StepRef)]:
            bad.append(_describe(inst, "RelatingObject #%d 出现在自身的 RelatedObjects 中" % int(relating)))
    evidence = {"aggregate_count": len(aggregates), "bad_count": len(bad)}
    if bad:
        return ctx.finding(
            "ifc.aggregate_no_self_reference", FAIL, evidence=evidence, count=len(aggregates), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.aggregate_no_self_reference", PASS, evidence=evidence, count=len(aggregates), bad=0, example=""
    )


@check(KIT_ID, "ifc.spatial_decomposition", "IFC4-SPATIAL-DECOMPOSITION-WR41", "空间结构元素的分解约束", ("count", "bad", "example"))
def spatial_decomposition(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.spatial_decomposition")
    if gated:
        return gated
    spatial = _instances(ctx, "IfcSpatialStructureElement")
    if not spatial:
        return ctx.finding(
            "ifc.spatial_decomposition",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcSpatialStructureElement 实例（IfcSite / IfcBuilding / IfcBuildingStorey / IfcSpace）",
        )
    table = _table(ctx)
    aggregates = _instances(ctx, "IfcRelAggregates")
    parents: Dict[int, List[Tuple[int, Any]]] = {}
    for agg in aggregates:
        ok, related = _arg(ctx, agg, "RelatedObjects")
        if not ok or not isinstance(related, list):
            continue
        ok_rel, relating = _arg(ctx, agg, "RelatingObject")
        for ref in related:
            if isinstance(ref, StepRef):
                parents.setdefault(int(ref), []).append((agg.id, relating if ok_rel else None))
    bad: List[str] = []
    for inst in spatial:
        entries = parents.get(inst.id, [])
        if len(entries) != 1:
            bad.append(_describe(inst, "被 %d 个 IfcRelAggregates 分解（规则要求恰好 1 个）" % len(entries)))
            continue
        agg_id, relating = entries[0]
        target = _resolve(ctx, relating)
        if target is None:
            bad.append(_describe(inst, "IfcRelAggregates #%d 的 RelatingObject 无法解析" % agg_id))
            continue
        if not (
            _is_sub(table, target.type, "IFCPROJECT")
            or _is_sub(table, target.type, "IFCSPATIALSTRUCTUREELEMENT")
        ):
            bad.append(
                _describe(inst, "父对象 #%d %s 既不是 IfcProject 也不是空间结构元素" % (target.id, target.type))
            )
    evidence = {
        "spatial_instances": len(spatial),
        "aggregate_count": len(aggregates),
        "bad_count": len(bad),
    }
    if bad:
        return ctx.finding(
            "ifc.spatial_decomposition", FAIL, evidence=evidence, count=len(spatial), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.spatial_decomposition", PASS, evidence=evidence, count=len(spatial), bad=0, example=""
    )


@check(KIT_ID, "ifc.context_north2d", "IFC4-CONTEXT-NORTH2D", "TrueNorth 必须是二维方向", ("count", "bad", "example"))
def context_north2d(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.context_north2d")
    if gated:
        return gated
    contexts = _instances(ctx, "IfcGeometricRepresentationContext")
    if not contexts:
        return ctx.finding(
            "ifc.context_north2d",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcGeometricRepresentationContext 实例",
        )
    table = _table(ctx)
    bad: List[str] = []
    unresolved: List[str] = []
    for inst in contexts:
        ok, north = _effective(ctx, inst, "TrueNorth")
        if not ok or north is None:
            continue
        target = _resolve(ctx, north)
        if target is None:
            unresolved.append(_describe(inst, "TrueNorth 引用无法解析：%s" % north))
            continue
        if not _is_sub(table, target.type, "IFCDIRECTION"):
            unresolved.append(_describe(inst, "TrueNorth 引用 #%d 不是 IfcDirection（%s）" % (target.id, target.type)))
            continue
        ok_r, ratios = _arg(ctx, target, "DirectionRatios")
        if not ok_r or not isinstance(ratios, list):
            unresolved.append(_describe(inst, "IfcDirection #%d 缺少 DirectionRatios" % target.id))
            continue
        if len(ratios) != 2:
            bad.append(_describe(inst, "TrueNorth #%d 的 DirectionRatios 有 %d 个分量（规则要求 2 个）" % (target.id, len(ratios))))
    evidence = {
        "context_instances": len(contexts),
        "bad_count": len(bad),
        "unresolved_count": len(unresolved),
    }
    if unresolved:
        return ctx.finding(
            "ifc.context_north2d",
            NOT_VERIFIED,
            reason="parse_error",
            evidence=evidence,
            detail="无法判定：%s" % unresolved[0],
        )
    if bad:
        return ctx.finding(
            "ifc.context_north2d", FAIL, evidence=evidence, count=len(contexts), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.context_north2d", PASS, evidence=evidence, count=len(contexts), bad=0, example=""
    )


@check(KIT_ID, "ifc.context_same_wcs", "IFC4-CONTEXT-SAME-WCS", "多个几何上下文共享同一世界坐标系", ("count",))
def context_same_wcs(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.context_same_wcs")
    if gated:
        return gated
    contexts = _instances(ctx, "IfcGeometricRepresentationContext")
    if not contexts:
        return ctx.finding(
            "ifc.context_same_wcs",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcGeometricRepresentationContext 实例",
        )
    if len(contexts) == 1:
        return ctx.finding(
            "ifc.context_same_wcs",
            PASS,
            evidence={"context_instances": 1, "note": "只有一个几何上下文，规则不触发"},
            count=1,
        )
    wcs: List[Any] = []
    precisions: List[Any] = []
    for inst in contexts:
        ok_w, value_w = _effective(ctx, inst, "WorldCoordinateSystem")
        ok_p, value_p = _effective(ctx, inst, "Precision")
        wcs.append(value_w if ok_w else None)
        precisions.append(value_p if ok_p else None)
    evidence = {
        "context_instances": len(contexts),
        "wcs_refs": [str(v) for v in wcs],
        "precision_values": [str(v) for v in precisions],
    }
    if len(set(map(str, wcs))) == 1 and len(set(map(str, precisions))) == 1:
        return ctx.finding("ifc.context_same_wcs", PASS, evidence=evidence, count=len(contexts))
    return ctx.finding(
        "ifc.context_same_wcs",
        NOT_VERIFIED,
        reason="not_implemented",
        evidence=evidence,
        detail="多个上下文引用了不同的 WorldCoordinateSystem 或 Precision，需要 IfcSameAxis2Placement 几何比较，本工具未实现",
        count=len(contexts),
    )


@check(KIT_ID, "ifc.unit_assignment", "IFC4-UNIT-ASSIGNMENT-WR01", "单位指派中同一单位类型不得重复", ("count", "bad", "example"))
def unit_assignment(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "ifc.unit_assignment")
    if gated:
        return gated
    assignments = _instances(ctx, "IfcUnitAssignment")
    if not assignments:
        return ctx.finding(
            "ifc.unit_assignment",
            NOT_VERIFIED,
            reason="input_missing",
            detail="文件里没有 IfcUnitAssignment 实例",
        )
    table = _table(ctx)
    bad: List[str] = []
    unresolved: List[str] = []
    for inst in assignments:
        ok, units = _arg(ctx, inst, "Units")
        if not ok or not isinstance(units, list):
            unresolved.append(_describe(inst, "Units 缺失或不是列表"))
            continue
        named: Dict[str, int] = {}
        derived: Dict[str, int] = {}
        monetary = 0
        for ref in units:
            target = _resolve(ctx, ref)
            if target is None:
                unresolved.append(_describe(inst, "Units 引用无法解析：%s" % ref))
                continue
            if _is_sub(table, target.type, "IFCNAMEDUNIT"):
                ok_t, unit_type = _arg(ctx, target, "UnitType")
                key = str(unit_type) if ok_t else "<缺失>"
                if key == "USERDEFINED":
                    continue
                named[key] = named.get(key, 0) + 1
                if named[key] > 1:
                    bad.append(_describe(inst, "命名单位类型 %s 重复（#%d）" % (key, target.id)))
            elif _is_sub(table, target.type, "IFCDERIVEDUNIT"):
                ok_t, unit_type = _arg(ctx, target, "UnitType")
                key = str(unit_type) if ok_t else "<缺失>"
                if key == "USERDEFINED":
                    continue
                derived[key] = derived.get(key, 0) + 1
                if derived[key] > 1:
                    bad.append(_describe(inst, "导出单位类型 %s 重复（#%d）" % (key, target.id)))
            elif _is_sub(table, target.type, "IFCMONETARYUNIT"):
                monetary += 1
                if monetary > 1:
                    bad.append(_describe(inst, "货币单位多于一个（#%d）" % target.id))
            else:
                unresolved.append(_describe(inst, "Units 含未知单位类型 #%d %s" % (target.id, target.type)))
    evidence = {
        "assignment_count": len(assignments),
        "bad_count": len(bad),
        "unresolved_count": len(unresolved),
    }
    if unresolved:
        return ctx.finding(
            "ifc.unit_assignment",
            NOT_VERIFIED,
            reason="parse_error",
            evidence=evidence,
            detail="无法判定：%s" % unresolved[0],
        )
    if bad:
        return ctx.finding(
            "ifc.unit_assignment", FAIL, evidence=evidence, count=len(assignments), bad=len(bad), example=bad[0]
        )
    return ctx.finding(
        "ifc.unit_assignment", PASS, evidence=evidence, count=len(assignments), bad=0, example=""
    )
