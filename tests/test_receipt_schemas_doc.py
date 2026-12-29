# -*- coding: utf-8 -*-
"""`docs/RECEIPT-SCHEMAS.md` §2 是两套回执的结构对照表——它列的两串键名没人核。

表里写着 kit `receipt/1` 的顶层键有 8 个、`core` 装 11 个键，还写着“kit 样例固定
`1970-01-01T00:00:00Z`”。这三句话都是可核的事实，但以前只有 `docs/RECEIPT.md` 的字段表
被测试绑住，这份对照表手写的那两串没人比对。

核对当下（2026-12-29）：17 份回执顶层键并集 8 个、`core` 键并集 11 个、`generated_at`
17 份全是 `1970-01-01T00:00:00Z`。所以现在是对的——补的是护栏：谁加一个外层键却只改了
`RECEIPT.md` 或只改了这份对照表，两边就会有一个说谎。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re

DOC_REL = os.path.join("docs", "RECEIPT-SCHEMAS.md")
FIXED_STAMP = "1970-01-01T00:00:00Z"


def _doc_text(repo_root: str) -> str:
    with io.open(os.path.join(repo_root, DOC_REL), encoding="utf-8") as fh:
        return fh.read()


def section_two(text: str) -> str:
    start = text.find("## 2. 结构对照")
    assert start >= 0, "文档里没有 §2 结构对照"
    end = text.find("\n## 3.", start)
    return text[start:] if end < 0 else text[start:end]


def row_tokens(text: str, label: str) -> list[str]:
    for line in section_two(text).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or label not in cells[0]:
            continue
        return re.findall(r"`([A-Za-z0-9_]+)`", cells[1])
    raise AssertionError("表里找不到标签含 %r 的行" % label)


def _receipts(repo_root: str):
    pattern = os.path.join(repo_root, "kits", "*", "expected", "*.receipt.json")
    for path in sorted(glob.glob(pattern)):
        with io.open(path, encoding="utf-8") as fh:
            yield path, json.load(fh)


def test_top_level_keys_match_doc(repo_root: str) -> None:
    declared = row_tokens(_doc_text(repo_root), "顶层键")
    real = set()
    for _path, receipt in _receipts(repo_root):
        real |= set(receipt.keys())
    assert len(declared) == len(set(declared)), "文档里顶层键写重了：%s" % declared
    assert set(declared) == real, (
        "RECEIPT-SCHEMAS §2 的顶层键与回执不一致：只在文档 %s；只在回执 %s"
        % (sorted(set(declared) - real), sorted(real - set(declared)))
    )


def test_core_keys_match_doc(repo_root: str) -> None:
    declared = row_tokens(_doc_text(repo_root), "装什么")
    real = set()
    for _path, receipt in _receipts(repo_root):
        real |= set(receipt["core"].keys())
    assert set(declared) == real, (
        "RECEIPT-SCHEMAS §2 的 core 键与回执不一致：只在文档 %s；只在回执 %s"
        % (sorted(set(declared) - real), sorted(real - set(declared)))
    )


def test_samples_use_the_fixed_timestamp(repo_root: str) -> None:
    """文档说“kit 样例固定 1970-01-01T00:00:00Z”，那就逐份核。"""
    stamps = {}
    for path, receipt in _receipts(repo_root):
        stamps[os.path.basename(path)] = receipt.get("generated_at")
    wrong = {name: stamp for name, stamp in stamps.items() if stamp != FIXED_STAMP}
    assert not wrong, "这些回执的时间戳不是固定值：%s" % wrong


def test_row_parser_is_not_vacuous(repo_root: str) -> None:
    text = _doc_text(repo_root)
    assert len(row_tokens(text, "顶层键")) >= 6
    assert len(row_tokens(text, "装什么")) >= 8
    sample = "## 2. 结构对照\n\n| 顶层键 | `a` `b` | x |\n| --- | --- | --- |\n\n## 3. x\n"
    assert row_tokens(sample, "顶层键") == ["a", "b"]
    assert row_tokens(sample.replace("`b`", "b"), "顶层键") == ["a"]
    # 键名里有数字（`core_sha256`）时不能被正则截断——第一版就是在这里漏了一个键，
    # 报出来的症状像“文档少写了一个键”，其实是解析器的毛病。
    digits = "## 2. 结构对照\n\n| 顶层键 | `schema` `core_sha256` | x |\n| --- | --- | --- |\n\n## 3. x\n"
    assert row_tokens(digits, "顶层键") == ["schema", "core_sha256"]
