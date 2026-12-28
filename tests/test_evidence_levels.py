# -*- coding: utf-8 -*-
"""`docs/EVIDENCE-LEVELS.md` 的三条等级规则，只有 4 处 spot 断言在看着它们。

文档 §1 的规则是：非合成输入且至少一项 PASS/FAIL → `machine_checked`；只有
`NOT_VERIFIED` → `executed`；`synthetic: true` → `executed`（最高）。

但仓里只有 `test_kits_*.py` 的 4 句逐 kit 断言（三句 `== "executed"`、一句
`== "machine_checked"`），谁也没从**回执自己的数据**反算一遍。于是一份被手改过等级的回执
（合成夹具写着 `machine_checked`，正是 §4 边界 1「不越级」禁止的事）不会让任何测试变红。

这里对 17 份期望回执统一反算：
- `evidence.level` 必须等于由 `input.synthetic` 与 `checks[].status` 算出来的等级；
- `evidence.synthetic_input` 必须与 `input.synthetic` 一致（同一事实两处声明）；
- 任何回执都不得出现 `numerically_reproduced` / `externally_validated`（§1 明令禁止），
  `ceiling` 恒为 `machine_checked`；
- 两条分支都要在样本里真实出现，否则这条规则是空转的。
"""

from __future__ import annotations

import glob
import io
import json
import os

DECIDED = ("PASS", "FAIL")
FORBIDDEN = ("numerically_reproduced", "externally_validated")
CEILING = "machine_checked"


def expected_level(synthetic: bool, statuses) -> str:
    """文档 §1 的三条规则，写成一行：合成或没作出判定，都只能到 executed。"""
    decided = any(status in DECIDED for status in statuses)
    return "executed" if (synthetic or not decided) else "machine_checked"


def _receipts(repo_root: str):
    pattern = os.path.join(repo_root, "kits", "*", "expected", "*.receipt.json")
    for path in sorted(glob.glob(pattern)):
        with io.open(path, encoding="utf-8") as fh:
            yield path, json.load(fh)


def test_declared_level_matches_recomputation(repo_root: str) -> None:
    problems = []
    for path, receipt in _receipts(repo_root):
        core = receipt["core"]
        evidence = core["evidence"]
        statuses = [check.get("status") for check in core["checks"]]
        want = expected_level(bool(core["input"].get("synthetic")), statuses)
        if evidence["level"] != want:
            problems.append(
                "%s: level=%r，按 synthetic=%r 与 checks 反算应为 %r"
                % (os.path.basename(path), evidence["level"], core["input"].get("synthetic"), want)
            )
    assert not problems, "回执声明的等级与自己的数据对不上：\n" + "\n".join(problems)


def test_synthetic_flag_declared_twice_agrees(repo_root: str) -> None:
    problems = []
    for path, receipt in _receipts(repo_root):
        core = receipt["core"]
        left = core["input"].get("synthetic")
        right = core["evidence"].get("synthetic_input")
        if left != right:
            problems.append("%s: input.synthetic=%r 而 evidence.synthetic_input=%r" % (
                os.path.basename(path), left, right))
    assert not problems, "同一事实两处声明不一致：\n" + "\n".join(problems)


def test_no_receipt_claims_forbidden_level(repo_root: str) -> None:
    for path, receipt in _receipts(repo_root):
        evidence = receipt["core"]["evidence"]
        assert evidence["level"] not in FORBIDDEN, "%s 声称了禁止的等级 %r" % (
            os.path.basename(path), evidence["level"])
        assert evidence["ceiling"] == CEILING, "%s 的 ceiling=%r，应为 %r" % (
            os.path.basename(path), evidence["ceiling"], CEILING)


def test_both_level_branches_are_exercised(repo_root: str) -> None:
    """规则不能空转：三个分支各要有样本，否则这条测试证明不了任何事。"""
    seen = set()
    for path, receipt in _receipts(repo_root):
        core = receipt["core"]
        statuses = [check.get("status") for check in core["checks"]]
        synthetic = bool(core["input"].get("synthetic"))
        if synthetic:
            seen.add("synthetic")
        elif any(status in DECIDED for status in statuses):
            seen.add("decided")
        else:
            seen.add("nothing_decided")
    missing = {"synthetic", "decided", "nothing_decided"} - seen
    assert not missing, "样本里没有覆盖到这些分支：%s" % ", ".join(sorted(missing))
    assert "machine_checked" in {
        receipt["core"]["evidence"]["level"] for _p, receipt in _receipts(repo_root)
    }, "没有任何一份回执到过 machine_checked，等级阶梯的上半段没被验证"


def test_expected_level_function_guards_both_branches() -> None:
    assert expected_level(True, ["PASS"]) == "executed"
    assert expected_level(True, ["NOT_VERIFIED"]) == "executed"
    assert expected_level(False, ["NOT_VERIFIED"]) == "executed"
    assert expected_level(False, ["PASS"]) == "machine_checked"
    assert expected_level(False, ["FAIL"]) == "machine_checked"
