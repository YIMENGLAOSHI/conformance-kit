# -*- coding: utf-8 -*-
"""预注册 §2 的 `NOT_VERIFIED.reason` 枚举，是「预注册先于结果」里最容易被悄悄放宽的一处。

`prereg/0001-conformance-kit.md` 写了 7 个 reason，代码里 `conformance.result.REASONS` 也是 7 个，
17 份回执实际用到的只有 5 个（`clause_unverified` / `manual_review` / `input_missing` /
`not_applicable` / `unsupported`），`parse_error` 与 `not_implemented` 从没出现过。

以前没有任何测试把这三处对齐：有人往 `REASONS` 里加一个值、或让 PASS/FAIL 也带上 `reason`，
预注册里的枚举就悄悄失效了，而它正是「不得事后放宽口径」这句话的载体。

约束：预注册**不许改**（它自己写着「结果与本文件不一致时不得修改本文件去迁就结果」）。
所以这一族测试只**读**它，两边对不上就是红，改的应该是实现或新开一份预注册。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re

from conformance import result as result_mod

PREREG_REL = os.path.join("prereg", "0001-conformance-kit.md")


def _prereg_text(repo_root: str) -> str:
    with io.open(os.path.join(repo_root, PREREG_REL), encoding="utf-8") as fh:
        return fh.read()


def prereg_reasons(text: str) -> list[str]:
    start = text.find("`NOT_VERIFIED` 的 `reason` 枚举（预注册）")
    assert start >= 0, "预注册里没有 reason 枚举那一段"
    end = text.find("退出码（预注册）", start)
    assert end > start, "reason 枚举段之后找不到退出码段"
    block = text[start:end]
    return re.findall(r"^\|\s*`([a-z_]+)`\s*\|", block, re.M)


def _receipts(repo_root: str):
    pattern = os.path.join(repo_root, "kits", "*", "expected", "*.receipt.json")
    for path in sorted(glob.glob(pattern)):
        with io.open(path, encoding="utf-8") as fh:
            yield path, json.load(fh)


def test_prereg_reasons_match_code(repo_root: str) -> None:
    declared = prereg_reasons(_prereg_text(repo_root))
    assert len(declared) == 7, "预注册的 reason 枚举解析出 %d 条，应该 7 条" % len(declared)
    assert set(declared) == set(result_mod.REASONS), (
        "预注册与 conformance.result.REASONS 不一致：只在预注册 %s；只在代码 %s"
        % (
            sorted(set(declared) - set(result_mod.REASONS)),
            sorted(set(result_mod.REASONS) - set(declared)),
        )
    )


def test_receipt_reasons_are_registered_and_attached_correctly(repo_root: str) -> None:
    registered = set(result_mod.REASONS)
    problems = []
    used = set()
    for path, receipt in _receipts(repo_root):
        for check in receipt["core"]["checks"]:
            status = check.get("status")
            reason = check.get("reason")
            if status == "NOT_VERIFIED":
                if not reason:
                    problems.append("%s: %s 是 NOT_VERIFIED 却没有 reason" % (
                        os.path.basename(path), check.get("check_id")))
                    continue
                used.add(reason)
                if reason not in registered:
                    problems.append("%s: reason=%r 不在预注册枚举里" % (
                        os.path.basename(path), reason))
            elif reason:
                problems.append("%s: %s 是 %s 却带 reason=%r（只有 NOT_VERIFIED 该有）" % (
                    os.path.basename(path), check.get("check_id"), status, reason))
    assert len(used) >= 3, "回执里只用到了 %d 个 reason，枚举没被真正覆盖" % len(used)
    assert not problems, "reason 用法与预注册不符：\n" + "\n".join(problems)


def test_prereg_change_rule_is_still_there(repo_root: str) -> None:
    """预注册最关键的纪律句不能被悄悄改掉——它决定了「对不上时改谁」。"""
    text = _prereg_text(repo_root)
    assert "结果与本文件不一致时" in text and "必须新开预注册编号" in text, (
        "预注册的变更规则句不见了或被改写")


def test_reason_parser_catches_drift() -> None:
    sample = (
        "`NOT_VERIFIED` 的 `reason` 枚举（预注册）：\n\n"
        "| reason | 含义 |\n| --- | --- |\n| `alpha` | a |\n| `beta` | b |\n\n"
        "退出码（预注册）：\n"
    )
    assert prereg_reasons(sample) == ["alpha", "beta"]
    assert prereg_reasons(sample.replace("`beta`", "beta")) == ["alpha"]
