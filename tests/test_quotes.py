# -*- coding: utf-8 -*-
"""`NOTICE.md` 说 `quote` 只是「短原文摘录」，但「短」从来没有数字，也没有设备在管。

实测（2026-12-29）：目录 90 条条款里 73 条带 `quote`，最长 484 字符
（`P211-M-211.180f-NOTIFICATION`，21 CFR 211.180(f)），其次 423（`P211-211.180a-RETENTION`）；
17 份回执里的 379 条条目，引文与目录逐字一致（0 处不符）。

这一族测试管三件事：

1. 回执里的 `quote` 必须与目录同 id 条款**逐字相同**——回执是第三方直接读的产物，
   若它引的句子目录里没有登记，那句话就没有可追溯的来源；
2. 任何 `quote` 都不得超过 `NOTICE.md` 写明的上限；
3. `NOTICE.md` 里声明的「本版最长」必须真的是最长，且点名的那条条款确实最长。

第 2、3 条把「短」变成可核的数字：谁想粘一整段条文进去，先得改 NOTICE 的公开承诺。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re

from conformance import yamlmini

_CAP_RE = re.compile(
    r"单条 `quote` 不超过 (\d+) 字符；本版最长为 (\d+) 字符（`([^`]+)`）"
)


def _catalog_quotes(repo_root: str) -> dict[str, str]:
    with io.open(os.path.join(repo_root, "standards", "catalog.yaml"), encoding="utf-8") as fh:
        data = yamlmini.loads(fh.read())
    quotes = {}
    for domain in data["domains"]:
        for standard in domain["standards"]:
            for key in ("machine_checkable_clauses", "manual_clauses"):
                for clause in standard.get(key) or []:
                    quotes[clause["id"]] = clause.get("quote") or ""
    return quotes


def _receipts(repo_root: str):
    pattern = os.path.join(repo_root, "kits", "*", "expected", "*.receipt.json")
    for path in sorted(glob.glob(pattern)):
        with io.open(path, encoding="utf-8") as fh:
            yield path, json.load(fh)


def _notice_claims(repo_root: str) -> tuple[int, int, str]:
    with io.open(os.path.join(repo_root, "NOTICE.md"), encoding="utf-8") as fh:
        text = fh.read()
    match = _CAP_RE.search(text)
    assert match is not None, "NOTICE.md 里没有写明引文长度上限与当前最长"
    return int(match.group(1)), int(match.group(2)), match.group(3)


def test_receipt_quotes_match_catalog(repo_root: str) -> None:
    quotes = _catalog_quotes(repo_root)
    problems = []
    seen = 0
    for path, receipt in _receipts(repo_root):
        for clause in receipt["core"]["clauses"]:
            cid = clause.get("id")
            got = clause.get("quote") or ""
            if not got:
                continue
            seen += 1
            if cid not in quotes:
                problems.append("%s: 条款 %s 不在目录里" % (os.path.basename(path), cid))
            elif got != quotes[cid]:
                problems.append(
                    "%s: 条款 %s 的引文与目录不一致（%d vs %d 字符）"
                    % (os.path.basename(path), cid, len(got), len(quotes[cid]))
                )
    assert seen > 0, "回执里一条引文都没取到，测试空转"
    assert not problems, "回执引文与目录对不上：\n" + "\n".join(problems)


def test_no_quote_exceeds_notice_cap(repo_root: str) -> None:
    cap, _longest, _cid = _notice_claims(repo_root)
    over = []
    for cid, quote in _catalog_quotes(repo_root).items():
        if len(quote) > cap:
            over.append("%s: %d 字符" % (cid, len(quote)))
    for path, receipt in _receipts(repo_root):
        for clause in receipt["core"]["clauses"]:
            quote = clause.get("quote") or ""
            if len(quote) > cap:
                over.append("%s: %s 的 %d 字符" % (os.path.basename(path), clause.get("id"), len(quote)))
    assert not over, "有引文超过 NOTICE 写明的 %d 字符上限：\n%s" % (cap, "\n".join(over))


def test_notice_longest_quote_claim_is_true(repo_root: str) -> None:
    cap, longest, cid = _notice_claims(repo_root)
    quotes = _catalog_quotes(repo_root)
    real = max((len(q), c) for c, q in quotes.items() if q)
    assert longest == real[0], "NOTICE 说本版最长 %d，实际是 %d（%s）" % (longest, real[0], real[1])
    assert cid == real[1], "NOTICE 点名 %r 最长，实际是 %r" % (cid, real[1])
    assert 200 <= cap <= 2000, "上限 %d 不像一个有用意的数字" % cap
    assert longest <= cap, "本版最长 %d 已超过上限 %d" % (longest, cap)
    assert longest > 100, "最长引文只有 %d 字符，`quote` 就不成其为摘录了" % longest


def test_cap_regex_catches_drift() -> None:
    """解析器自身的负对照：句子被改写或数字被抹掉时必须报，而不是静默返回默认值。"""
    good = "单条 `quote` 不超过 600 字符；本版最长为 484 字符（`P211-M-211.180f-NOTIFICATION`）"
    assert _CAP_RE.search(good) is not None
    assert _CAP_RE.search(good.replace("600", "六百")) is None
    assert _CAP_RE.search(good.replace("本版最长为 484 字符", "本版最长的不多")) is None
