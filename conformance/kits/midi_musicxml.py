"""midi-musicxml —— 音乐域符合性检查（MusicXML 4.0 XSD 子集 + Standard MIDI Files 观测）。

**MusicXML**：只覆盖 ``standards/catalog.yaml`` 中已核的 XSD 约束子集；**不等于**完整 XSD
校验（完整校验列在人工核查清单里）。

**MIDI / SMF**：RP-001 正文在本环境未取得（需加入 MIDI Association，下载链接不可达），
因此四个 SMF 检查项一律 ``NOT_VERIFIED(clause_unverified)``，只输出观测值。任何对 ``.mid``
文件的解析都依赖未核的 SMF 结构假设，观测值**不是**判定。
"""

from __future__ import annotations

import os
import struct
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

from .. import result as R
from ..result import FAIL, NOT_VERIFIED, PASS, check

KIT_ID = "midi-musicxml"
KIT_VERSION = "0.1.0"
ARTIFACT_KIND = "musicxml|smf"

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIT_DIR = os.path.join(_REPO_ROOT, "kits", KIT_ID)
MESSAGES_PATH = os.path.join(KIT_DIR, "messages.json")

FIELDS = ("count", "bad", "example")

DISCLOSURES = (
    "MusicXML 检查只覆盖 MusicXML 4.0 XSD 的已列子集，不等于完整 XSD 校验。",
    "SMF（RP-001）正文未取得，四个 SMF 检查项一律 NOT_VERIFIED，只输出观测值；"
    "对 .mid 的解析依赖未核的结构假设。",
    "音乐语义（时值合计、谱号与调号一致性等）不在本工具判定范围内。",
)

HEADER_ORDER = ("work", "movement-number", "movement-title", "identification", "defaults", "credit", "part-list")
HEADER_SINGLETONS = ("work", "movement-number", "movement-title", "identification", "defaults", "part-list")

_HEAD_RANK = {"grace": 0, "cue": 1, "chord": 2, "pitch": 3, "unpitched": 3, "rest": 3, "duration": 4, "tie": 5}
_TAIL_ORDER = (
    "instrument",
    "footnote",
    "level",
    "voice",
    "type",
    "dot",
    "accidental",
    "time-modification",
    "stem",
    "notehead",
    "notehead-text",
    "staff",
    "beam",
    "notations",
    "lyric",
    "play",
    "listen",
)
_TAIL_RANK = {name: 6 + idx for idx, name in enumerate(_TAIL_ORDER)}
_NOTE_RANK = dict(_HEAD_RANK)
_NOTE_RANK.update(_TAIL_RANK)


def _kind(ctx: R.Context) -> str:
    def build() -> str:
        name = ctx.input_name.lower()
        if name.endswith((".mid", ".midi")):
            return "smf"
        if name.endswith((".musicxml", ".xml")):
            return "musicxml"
        if name.endswith(".mxl"):
            return "mxl"
        return "unknown"

    return ctx.cached("music_kind", build)


def input_kind(ctx: R.Context) -> str:
    """供回执记录输入类型（musicxml / smf / mxl / unknown）。"""
    return _kind(ctx)


def _xml(ctx: R.Context) -> Tuple[Optional[ET.Element], Optional[str]]:
    def build():
        try:
            return ET.fromstring(ctx.text), None
        except ET.ParseError as exc:
            return None, "XML 解析失败：%s" % exc

    return ctx.cached("music_xml", build)


def _smf(ctx: R.Context) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    def build():
        return _parse_smf(ctx.data)

    return ctx.cached("music_smf", build)


def _gate(ctx: R.Context, check_id: str, wants: str) -> Optional[R.Finding]:
    kind = _kind(ctx)
    if kind == "unknown":
        return ctx.finding(
            check_id,
            NOT_VERIFIED,
            reason="unsupported",
            detail="无法从扩展名判断输入类型（支持 .musicxml / .xml / .mid / .midi）",
        )
    if kind == "mxl":
        return ctx.finding(check_id, NOT_VERIFIED, reason="unsupported", detail="压缩 .mxl 未支持")
    if kind != wants:
        return ctx.finding(
            check_id,
            NOT_VERIFIED,
            reason="not_applicable",
            detail="输入类型为 %s，本检查项只适用于 %s" % (kind, wants),
        )
    if wants == "musicxml":
        root, err = _xml(ctx)
        if root is None:
            return ctx.finding(check_id, NOT_VERIFIED, reason="parse_error", detail=err or "无法解析")
    else:
        parsed, err = _smf(ctx)
        if parsed is None:
            return ctx.finding(check_id, NOT_VERIFIED, reason="parse_error", detail=err or "无法解析")
    return None


def _require_root(ctx: R.Context, check_id: str) -> Optional[R.Finding]:
    """结构类检查项的前置：输入必须解析成功且根元素是 MusicXML 文档根。

    根元素不是 score-partwise / score-timewise 时不做「空过」判定（避免在非 MusicXML
    文档上给出空洞的 PASS），一律 NOT_VERIFIED(input_missing)。
    """
    gated = _gate(ctx, check_id, "musicxml")
    if gated:
        return gated
    root, _err = _xml(ctx)
    name = _local(root.tag)
    if name not in ("score-partwise", "score-timewise"):
        return _result(
            ctx,
            check_id,
            NOT_VERIFIED,
            reason="input_missing",
            detail="根元素是 <%s>，不是 score-partwise / score-timewise，无法判定" % name,
        )
    return None


def _local(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _names(el: ET.Element) -> List[str]:
    return [_local(child.tag) for child in list(el)]


def _iter(root: ET.Element, name: str) -> List[ET.Element]:
    return [el for el in root.iter() if _local(el.tag) == name]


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


def _describe(el: ET.Element, note: str) -> str:
    return "<%s>%s" % (_local(el.tag), note)


# ---------------------------------------------------------------------- MusicXML


@check(KIT_ID, "music.root_element", "MXML-ROOT-ELEMENT", "文档根元素", FIELDS)
def root_element(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.root_element", "musicxml")
    if gated:
        return gated
    root, _err = _xml(ctx)
    name = _local(root.tag)
    namespace = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""
    evidence = {"root": name, "namespace": namespace}
    if name in ("score-partwise", "score-timewise"):
        return _result(ctx, "music.root_element", PASS, count=1, evidence=evidence)
    return _result(
        ctx,
        "music.root_element",
        FAIL,
        count=1,
        bad=1,
        example="根元素是 <%s>，XSD 只定义 score-partwise 与 score-timewise" % name,
        evidence=evidence,
    )


@check(KIT_ID, "music.no_namespace", "MXML-NO-NAMESPACE", "文档元素不得落在命名空间内", FIELDS)
def no_namespace(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.no_namespace", "musicxml")
    if gated:
        return gated
    root, _err = _xml(ctx)
    bad: List[str] = []
    total = 0
    for el in root.iter():
        total += 1
        if el.tag.startswith("{"):
            ns = el.tag[1:].split("}", 1)[0]
            bad.append("<%s> 位于命名空间 %s" % (_local(el.tag), ns))
    evidence = {"element_count": total, "namespaced_count": len(bad)}
    if bad:
        return _result(ctx, "music.no_namespace", FAIL, count=total, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.no_namespace", PASS, count=total, evidence=evidence)


@check(KIT_ID, "music.header_order", "MXML-SCORE-HEADER-ORDER", "头部子元素顺序", FIELDS)
def header_order(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.header_order")
    if gated:
        return gated
    root, _err = _xml(ctx)
    root_name = _local(root.tag)
    tail_name = "part" if root_name == "score-partwise" else "measure"
    bad: List[str] = []
    index = -1
    seen_part_list = False
    counts: Dict[str, int] = {}
    children = list(root)
    for pos, child in enumerate(children):
        name = _local(child.tag)
        counts[name] = counts.get(name, 0) + 1
        if name in HEADER_ORDER:
            if seen_part_list:
                bad.append("第 %d 个子元素 <%s> 出现在 part-list 之后" % (pos + 1, name))
                continue
            new_index = HEADER_ORDER.index(name)
            if new_index < index:
                bad.append("第 %d 个子元素 <%s> 顺序错误（应在 <%s> 之前）" % (pos + 1, name, HEADER_ORDER[index]))
                continue
            index = new_index
            if name == "part-list":
                seen_part_list = True
            elif name in HEADER_SINGLETONS and counts[name] > 1:
                bad.append("<%s> 出现 %d 次（XSD 规定最多一次）" % (name, counts[name]))
        elif name == tail_name:
            if not seen_part_list:
                bad.append("第 %d 个子元素 <%s> 出现在 part-list 之前" % (pos + 1, name))
        else:
            bad.append("第 %d 个子元素 <%s> 不属于 %s 的内容模型" % (pos + 1, name, root_name))
    evidence = {"root": root_name, "child_names": [_local(c.tag) for c in children], "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.header_order", FAIL, count=len(children), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.header_order", PASS, count=len(children), evidence=evidence)


@check(KIT_ID, "music.part_list", "MXML-PART-LIST-REQUIRED", "part-list 必需且至少一个 score-part", FIELDS)
def part_list(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.part_list")
    if gated:
        return gated
    root, _err = _xml(ctx)
    part_lists = [child for child in list(root) if _local(child.tag) == "part-list"]
    bad: List[str] = []
    if not part_lists:
        bad.append("根元素缺少 part-list")
    elif len(part_lists) > 1:
        bad.append("part-list 出现 %d 次（应恰有一次）" % len(part_lists))
    score_parts: List[ET.Element] = []
    if part_lists:
        score_parts = [el for el in part_lists[0].iter() if _local(el.tag) == "score-part"]
        if not score_parts:
            bad.append("part-list 里没有 score-part")
        children = list(root)
        positions = [i for i, c in enumerate(children) if _local(c.tag) == "part-list"]
        first_tail = next(
            (i for i, c in enumerate(children) if _local(c.tag) in ("part", "measure")),
            None,
        )
        if positions and first_tail is not None and positions[0] > first_tail:
            bad.append("part-list 出现在第一个 part / measure 之后")
    evidence = {
        "part_list_count": len(part_lists),
        "score_part_count": len(score_parts),
        "bad_count": len(bad),
    }
    if bad:
        return _result(ctx, "music.part_list", FAIL, count=1, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.part_list", PASS, count=1, evidence=evidence)


@check(KIT_ID, "music.score_part_name", "MXML-SCORE-PART-NAME", "score-part 必须有 part-name", FIELDS)
def score_part_name(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.score_part_name")
    if gated:
        return gated
    root, _err = _xml(ctx)
    score_parts = _iter(root, "score-part")
    if not score_parts:
        return _result(
            ctx, "music.score_part_name", NOT_VERIFIED, reason="input_missing", detail="文档里没有 score-part"
        )
    bad: List[str] = []
    for el in score_parts:
        names = [n for n in _names(el) if n == "part-name"]
        if len(names) != 1:
            bad.append(_describe(el, "part-name 出现 %d 次（应恰有一次）" % len(names)))
    evidence = {"score_part_count": len(score_parts), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.score_part_name", FAIL, count=len(score_parts), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.score_part_name", PASS, count=len(score_parts), evidence=evidence)


@check(KIT_ID, "music.part_measures", "MXML-PART-REQUIRED", "part 与 measure 的最少数量", FIELDS)
def part_measures(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.part_measures")
    if gated:
        return gated
    root, _err = _xml(ctx)
    root_name = _local(root.tag)
    bad: List[str] = []
    if root_name == "score-partwise":
        parts = [c for c in list(root) if _local(c.tag) == "part"]
        if not parts:
            bad.append("score-partwise 没有任何 part")
        for part in parts:
            measures = [c for c in list(part) if _local(c.tag) == "measure"]
            if not measures:
                bad.append(_describe(part, "没有任何 measure"))
        count = len(parts)
    else:
        measures = [c for c in list(root) if _local(c.tag) == "measure"]
        if not measures:
            bad.append("score-timewise 没有任何 measure")
        for measure in measures:
            parts = [c for c in list(measure) if _local(c.tag) == "part"]
            if not parts:
                bad.append(_describe(measure, "没有任何 part"))
        count = len(measures)
    evidence = {"root": root_name, "container_count": count, "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.part_measures", FAIL, count=max(count, 1), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.part_measures", PASS, count=max(count, 1), evidence=evidence)


@check(KIT_ID, "music.measure_number", "MXML-MEASURE-NUMBER", "measure 必须有 number 属性", FIELDS)
def measure_number(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.measure_number")
    if gated:
        return gated
    root, _err = _xml(ctx)
    measures = _iter(root, "measure")
    if not measures:
        return _result(ctx, "music.measure_number", NOT_VERIFIED, reason="input_missing", detail="文档里没有 measure")
    bad: List[str] = []
    for el in measures:
        value = el.get("number")
        if value is None or value.strip() == "":
            bad.append(_describe(el, "缺少 number 属性"))
    evidence = {"measure_count": len(measures), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.measure_number", FAIL, count=len(measures), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.measure_number", PASS, count=len(measures), evidence=evidence)


@check(KIT_ID, "music.part_id", "MXML-PART-ID", "part 与 score-part 必须有 id 属性", FIELDS)
def part_id(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.part_id")
    if gated:
        return gated
    root, _err = _xml(ctx)
    parts = _iter(root, "part")
    score_parts = _iter(root, "score-part")
    if not parts and not score_parts:
        return _result(ctx, "music.part_id", NOT_VERIFIED, reason="input_missing", detail="文档里既没有 part 也没有 score-part")
    bad: List[str] = []
    for el in parts:
        if not (el.get("id") or "").strip():
            bad.append(_describe(el, "缺少 id 属性"))
    for el in score_parts:
        if not (el.get("id") or "").strip():
            bad.append(_describe(el, "缺少 id 属性"))
    count = len(parts) + len(score_parts)
    evidence = {"part_count": len(parts), "score_part_count": len(score_parts), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.part_id", FAIL, count=count, bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.part_id", PASS, count=count, evidence=evidence)


@check(KIT_ID, "music.part_id_reference", "MXML-PART-ID-REFERENCE", "part/@id 必须解析到 score-part/@id", FIELDS)
def part_id_reference(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.part_id_reference")
    if gated:
        return gated
    root, _err = _xml(ctx)
    parts = _iter(root, "part")
    score_parts = _iter(root, "score-part")
    if not parts:
        return _result(ctx, "music.part_id_reference", NOT_VERIFIED, reason="input_missing", detail="文档里没有 part")
    declared: Dict[str, int] = {}
    for el in score_parts:
        ident = el.get("id")
        if ident:
            declared[ident] = declared.get(ident, 0) + 1
    bad: List[str] = []
    for ident, times in sorted(declared.items()):
        if times > 1:
            bad.append("score-part id=%r 出现 %d 次（xs:ID 必须唯一）" % (ident, times))
    for el in parts:
        ident = el.get("id")
        if not ident:
            continue  # 由 music.part_id 负责
        if ident not in declared:
            bad.append(_describe(el, "id=%r 没有对应的 score-part" % ident))
    evidence = {"part_count": len(parts), "declared_ids": sorted(declared), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.part_id_reference", FAIL, count=len(parts), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.part_id_reference", PASS, count=len(parts), evidence=evidence)


@check(KIT_ID, "music.note_order", "MXML-NOTE-ORDER", "note 子元素顺序", FIELDS)
def note_order(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.note_order")
    if gated:
        return gated
    root, _err = _xml(ctx)
    notes = _iter(root, "note")
    if not notes:
        return _result(ctx, "music.note_order", NOT_VERIFIED, reason="input_missing", detail="文档里没有 note")
    bad: List[str] = []
    for el in notes:
        names = _names(el)
        counts: Dict[str, int] = {}
        last_rank = -1
        for pos, name in enumerate(names):
            counts[name] = counts.get(name, 0) + 1
            rank = _NOTE_RANK.get(name)
            if rank is None:
                bad.append(_describe(el, "第 %d 个子元素 <%s> 不在 note 的内容模型里" % (pos + 1, name)))
                continue
            if name == "grace" and pos != 0:
                bad.append(_describe(el, "grace 必须是第一个子元素"))
            if rank < last_rank:
                bad.append(_describe(el, "子元素 <%s> 顺序错误" % name))
            last_rank = max(last_rank, rank)
        for name in ("grace", "cue", "chord"):
            if counts.get(name, 0) > 1:
                bad.append(_describe(el, "<%s> 出现 %d 次" % (name, counts[name])))
        pitched = sum(counts.get(n, 0) for n in ("pitch", "unpitched", "rest"))
        if pitched != 1:
            bad.append(_describe(el, "pitch / unpitched / rest 合计 %d 个（应恰有 1 个）" % pitched))
    evidence = {"note_count": len(notes), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.note_order", FAIL, count=len(notes), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.note_order", PASS, count=len(notes), evidence=evidence)


@check(KIT_ID, "music.note_duration", "MXML-NOTE-DURATION-REQUIRED", "duration 的有无规则", FIELDS)
def note_duration(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.note_duration")
    if gated:
        return gated
    root, _err = _xml(ctx)
    notes = _iter(root, "note")
    if not notes:
        return _result(ctx, "music.note_duration", NOT_VERIFIED, reason="input_missing", detail="文档里没有 note")
    bad: List[str] = []
    for el in notes:
        names = _names(el)
        durations = names.count("duration")
        if "grace" in names:
            if durations:
                bad.append(_describe(el, "grace 音符不得有 duration"))
        elif durations != 1:
            bad.append(_describe(el, "duration 出现 %d 次（非 grace 音符应恰有 1 次）" % durations))
    evidence = {"note_count": len(notes), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.note_duration", FAIL, count=len(notes), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.note_duration", PASS, count=len(notes), evidence=evidence)


@check(KIT_ID, "music.duration_positive", "MXML-DURATION-POSITIVE", "duration 与 divisions 必须为正", FIELDS)
def duration_positive(ctx: R.Context) -> R.Finding:
    gated = _require_root(ctx, "music.duration_positive")
    if gated:
        return gated
    root, _err = _xml(ctx)
    targets: List[ET.Element] = [
        el for el in root.iter() if _local(el.tag) in ("duration", "divisions")
    ]
    if not targets:
        return _result(
            ctx, "music.duration_positive", NOT_VERIFIED, reason="input_missing", detail="文档里没有 duration / divisions"
        )
    bad: List[str] = []
    for el in targets:
        text = (el.text or "").strip()
        try:
            value = float(text)
        except ValueError:
            bad.append("<%s> 的值 %r 不是数字" % (_local(el.tag), text))
            continue
        if not value > 0:
            bad.append("<%s> 的值 %s 不大于 0" % (_local(el.tag), text))
    evidence = {"value_count": len(targets), "bad_count": len(bad)}
    if bad:
        return _result(ctx, "music.duration_positive", FAIL, count=len(targets), bad=len(bad), example=bad[0], evidence=evidence)
    return _result(ctx, "music.duration_positive", PASS, count=len(targets), evidence=evidence)


# ---------------------------------------------------------------------- SMF（观测）


def _read_vlq(data: bytes, pos: int) -> Tuple[int, int]:
    value = 0
    while True:
        if pos >= len(data):
            raise ValueError("变长整数越界")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, pos


def _parse_smf(data: bytes) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if len(data) < 14 or data[:4] != b"MThd":
        return None, "文件开头不是 MThd 头块"
    try:
        header_len = struct.unpack(">I", data[4:8])[0]
        if header_len < 6:
            return None, "头块长度 %d 小于 6" % header_len
        fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
        pos = 8 + header_len
        chunks: List[Dict[str, Any]] = []
        tracks: List[Dict[str, Any]] = []
        while pos + 8 <= len(data):
            chunk_id = data[pos:pos + 4]
            length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
            body_start = pos + 8
            body_end = body_start + length
            if body_end > len(data):
                return None, "块 %r 长度越界" % chunk_id.decode("latin-1")
            chunks.append({"id": chunk_id.decode("latin-1"), "length": length})
            if chunk_id == b"MTrk":
                tracks.append(_parse_track(data[body_start:body_end]))
            pos = body_end
        parsed = {
            "header_length": header_len,
            "format": fmt,
            "ntrks": ntrks,
            "division": division,
            "division_is_smpte": bool(division & 0x8000),
            "chunks": chunks,
            "tracks": tracks,
            "trailing_bytes": len(data) - pos,
        }
        return parsed, None
    except (struct.error, ValueError) as exc:
        return None, "SMF 解析失败：%s" % exc


def _parse_track(body: bytes) -> Dict[str, Any]:
    pos = 0
    running: Optional[int] = None
    events = 0
    ended = False
    error: Optional[str] = None
    try:
        while pos < len(body):
            _delta, pos = _read_vlq(body, pos)
            if pos >= len(body):
                break
            byte = body[pos]
            if byte == 0xFF:
                pos += 1
                meta_type = body[pos]
                pos += 1
                length, pos = _read_vlq(body, pos)
                pos += length
                events += 1
                if meta_type == 0x2F:
                    ended = True
                    break
                continue
            if byte in (0xF0, 0xF7):
                pos += 1
                length, pos = _read_vlq(body, pos)
                pos += length
                events += 1
                continue
            if byte & 0x80:
                running = byte
                pos += 1
            elif running is None:
                error = "出现数据字节但没有可用的 running status"
                break
            status = running if running is not None else byte
            high = status & 0xF0
            data_bytes = 1 if high in (0xC0, 0xD0) else 2
            pos += data_bytes
            events += 1
    except (IndexError, ValueError) as exc:
        error = "轨内解析失败：%s" % exc
    return {
        "length": len(body),
        "event_count": events,
        "ended_with_end_of_track": ended,
        "parse_error": error,
    }


def _observed_finding(ctx: R.Context, check_id: str, observed: Dict[str, Any], detail: str) -> R.Finding:
    return ctx.finding(
        check_id,
        NOT_VERIFIED,
        reason="clause_unverified",
        evidence={"observed": observed},
        detail=detail,
        count=observed.get("count", 0),
        bad=0,
        example="",
    )


@check(KIT_ID, "music.smf_header", "SMF-HEADER-CHUNK", "观测 MThd 头块", FIELDS)
def smf_header(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.smf_header", "smf")
    if gated:
        return gated
    parsed, _err = _smf(ctx)
    observed = {
        "header_length": parsed["header_length"],
        "format": parsed["format"],
        "ntrks": parsed["ntrks"],
        "division": parsed["division"],
        "division_is_smpte": parsed["division_is_smpte"],
        "chunk_ids": [c["id"] for c in parsed["chunks"]],
        "trailing_bytes": parsed["trailing_bytes"],
        "count": len(parsed["chunks"]),
    }
    return _observed_finding(
        ctx, "music.smf_header", observed, "RP-001 正文未取得，本工具只输出观测到的头块字段，不给出 PASS/FAIL"
    )


@check(KIT_ID, "music.smf_tracks", "SMF-TRACK-CHUNK", "观测 MTrk 轨块", FIELDS)
def smf_tracks(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.smf_tracks", "smf")
    if gated:
        return gated
    parsed, _err = _smf(ctx)
    observed = {
        "declared_ntrks": parsed["ntrks"],
        "track_chunk_count": len(parsed["tracks"]),
        "tracks": parsed["tracks"],
        "count": len(parsed["tracks"]),
    }
    return _observed_finding(
        ctx, "music.smf_tracks", observed, "RP-001 正文未取得，本工具只输出观测到的轨块数量与长度，不给出 PASS/FAIL"
    )


@check(KIT_ID, "music.smf_end_of_track", "SMF-END-OF-TRACK", "观测轨尾标记", FIELDS)
def smf_end_of_track(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.smf_end_of_track", "smf")
    if gated:
        return gated
    parsed, _err = _smf(ctx)
    observed = {
        "track_count": len(parsed["tracks"]),
        "ended_with_end_of_track": [t["ended_with_end_of_track"] for t in parsed["tracks"]],
        "parse_errors": [t["parse_error"] for t in parsed["tracks"] if t["parse_error"]],
        "count": len(parsed["tracks"]),
    }
    return _observed_finding(
        ctx, "music.smf_end_of_track", observed, "RP-001 正文未取得，本工具只输出观测到的轨尾标记，不给出 PASS/FAIL"
    )


@check(KIT_ID, "music.smf_division", "SMF-DIVISION", "观测时间分辨率字段", FIELDS)
def smf_division(ctx: R.Context) -> R.Finding:
    gated = _gate(ctx, "music.smf_division", "smf")
    if gated:
        return gated
    parsed, _err = _smf(ctx)
    observed = {
        "division": parsed["division"],
        "division_is_smpte": parsed["division_is_smpte"],
        "ticks_per_quarter": None if parsed["division_is_smpte"] else parsed["division"],
        "count": 1,
    }
    return _observed_finding(
        ctx, "music.smf_division", observed, "RP-001 正文未取得，本工具只输出观测到的 division 字段，不给出 PASS/FAIL"
    )
