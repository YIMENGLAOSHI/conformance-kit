"""deed-quota —— 归属域（attribution）的可判定子集检查。

输入是「宣告卡片」（announcement-card JSON，见 ``kits/deed-quota/README.md``）。
判定三条款，全部来自本生态自布规范 evidence-schema docs/41（SID v1.2 提案）：

1. ``DQ-GROUND-FIELD``：宣告专名的文档必须携带 ground 句（deed quota 门）。
2. ``DQ-GROUND-LOSSLESS``：ground 句必须无损——含主语指称、动作词，且不含合并残留形容词。
3. ``DQ-R4-PROHIBITION``：禁止从流传统计（触达/曝光/阅读量）推断理解状态（R4 禁令）。

卡片缺字段一律 ``NOT_VERIFIED(input_missing)``。本工具只判宣告文档的算术/语法层一致性，
不判断任何人的实际认知——这正是 R4 禁令自身的要求。
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from .. import result as R
from ..result import NOT_VERIFIED, PASS, FAIL, check

KIT_ID = "deed-quota"
KIT_VERSION = "0.1.0"
ARTIFACT_KIND = "announcement-card"

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIT_DIR = os.path.join(_REPO_ROOT, "kits", KIT_ID)
MESSAGES_PATH = os.path.join(KIT_DIR, "messages.json")

FIELDS = ("count", "bad", "example")

DISCLOSURES = (
    "本工具只检查宣告卡片与归属规范可机器检查子集的一致性，不判断任何主体的实际认知（R4）。",
    "规范来源为生态自布文档 evidence-schema docs/41（proposal 状态）；条款非外部标准。",
    "卡片缺字段一律记 NOT_VERIFIED(input_missing)，不记 FAIL。",
)

# 动作词表：ground 句必须含其一，保证句子陈述的是"做过什么"而非"是什么样"
ACTION_TOKENS = (
    "发现", "证明", "提出", "建立", "发明", "解决", "建成", "治愈",
    "开发", "撰写", "改进", "识别出", "测定", "推导", "discover", "prove",
    "propose", "build", "solve", "derive",
)

# 合并残留形容词（5K §6.6 的 adjective test 的机检词表起点，允许按域扩充）
BANNED_GROUND_TOKENS = (
    "iconic", "legendary", "viral", "beloved", "标志性", "传奇", "网红", "顶流",
)

# R4 推理模式：统计名词 +（说明|证明|意味着|表明|可见）+ 认知名词
R4_PATTERN = re.compile(
    r"(触达|曝光|阅读量|播放量|粉丝|热度|reach|views|impressions|followers)"
    r"[^。.;;]{0,24}(说明|证明|意味着|表明|可见|shows|proves|means)"
    r"[^。.;;]{0,24}(了解|认识|理解|知道|认知|understand|know)",
    re.IGNORECASE,
)


def _card(ctx: R.Context) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    def build():
        try:
            data = json.loads(ctx.text)
        except ValueError as exc:
            return None, "卡片不是合法 JSON：%s" % exc
        if not isinstance(data, dict):
            return None, "卡片根必须是 JSON 对象"
        return data, None

    return ctx.cached("dq_card", build)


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
        count=count,
        bad=bad,
        example=example,
        reason=reason,
        detail=detail,
        evidence=evidence or {},
    )


def _nonempty(v: Any) -> bool:
    return isinstance(v, str) and v.strip() != ""


@check(KIT_ID, "dq.ground_field", "DQ-GROUND-FIELD", "宣告专名必须携带 ground 句", FIELDS)
def dq_ground_field(ctx: R.Context) -> R.Finding:
    card, err = _card(ctx)
    if card is None:
        return _result(ctx, "dq.ground_field", NOT_VERIFIED, reason="input_missing", detail=err or "")
    subject = card.get("subject", "")
    if not _nonempty(subject):
        return _result(ctx, "dq.ground_field", PASS, count=0, detail="卡片未宣告专名，义务不触发")
    ground = card.get("ground")
    if ground is None:
        return _result(
            ctx, "dq.ground_field", NOT_VERIFIED, reason="input_missing",
            detail="subject 已宣告但 ground 字段缺失（未声明 vs 未填写无法区分）",
        )
    if not _nonempty(ground):
        return _result(
            ctx, "dq.ground_field", FAIL, count=1, bad=1,
            example="subject=%r 而 ground 为空" % subject,
        )
    return _result(ctx, "dq.ground_field", PASS, count=1)


@check(KIT_ID, "dq.ground_lossless", "DQ-GROUND-LOSSLESS", "ground 句的无损形态", FIELDS)
def dq_ground_lossless(ctx: R.Context) -> R.Finding:
    card, err = _card(ctx)
    if card is None:
        return _result(ctx, "dq.ground_lossless", NOT_VERIFIED, reason="input_missing", detail=err or "")
    subject = card.get("subject", "")
    ground = card.get("ground", "")
    if not _nonempty(subject) or not _nonempty(ground):
        return _result(ctx, "dq.ground_lossless", PASS, count=0, detail="无 ground 句可检（义务状态由 dq.ground_field 判）")
    problems: List[str] = []
    g = ground.strip()
    gl = g.lower()
    subj_core = subject.strip().lower().split()[-1] if subject.strip() else ""
    if subj_core and subj_core not in gl:
        problems.append("ground 句未包含主语指称 %r" % subject.strip())
    if not any(tok in gl for tok in ACTION_TOKENS):
        problems.append("ground 句不含任何动作词（陈述了'是什么样'而非'做过什么'）")
    hits = [tok for tok in BANNED_GROUND_TOKENS if tok in gl]
    if hits:
        problems.append("ground 句含合并残留形容词：%s" % ", ".join(hits))
    evidence = {"ground_len": len(g), "problem_count": len(problems)}
    if problems:
        return _result(
            ctx, "dq.ground_lossless", FAIL, count=1, bad=len(problems),
            example=problems[0], evidence=evidence,
        )
    return _result(ctx, "dq.ground_lossless", PASS, count=1, evidence=evidence)


@check(KIT_ID, "dq.r4_claim", "DQ-R4-PROHIBITION", "禁止统计→理解的推理", FIELDS)
def dq_r4_claim(ctx: R.Context) -> R.Finding:
    card, err = _card(ctx)
    if card is None:
        return _result(ctx, "dq.r4_claim", NOT_VERIFIED, reason="input_missing", detail=err or "")
    texts: List[str] = []
    claims = card.get("claims", [])
    if isinstance(claims, list):
        texts.extend(str(c) for c in claims)
    if _nonempty(card.get("text", "")):
        texts.append(str(card["text"]))
    hits = []
    for t in texts:
        m = R4_PATTERN.search(t)
        if m:
            hits.append("%r…（命中：%s）" % (t[:24], m.group(0)[:40]))
    evidence = {"scanned": len(texts), "hit_count": len(hits)}
    if hits:
        return _result(
            ctx, "dq.r4_claim", FAIL, count=len(texts), bad=len(hits),
            example=hits[0], evidence=evidence,
        )
    return _result(ctx, "dq.r4_claim", PASS, count=len(texts), evidence=evidence)
