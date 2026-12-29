# -*- coding: utf-8 -*-
"""`UPSTREAM.md` §1 那张「标准来源」表没人核，于是漏登了一个标准。

实测：`standards/catalog.yaml` 有 13 个标准条目，而 UPSTREAM §1 只登记了 12 行——
`attribution` 域的 `sid-attribution-v1.2` 从没进过来源登记。那个标准还是 `verified`，
它的三条机器条款都带着逐字 `quote`，来源却不在这张表里。

这一族测试把两件事变成可核的：

1. §1 登记的 id 集合必须与目录里的标准 id 集合**双向相等**（漏登、多登都红）；
2. §1 每行的「核验级别」必须与目录里该标准的 `verification` 一致
   （`verified（EXPRESS 原文）` 取首词 `verified`）；
3. §2 表里的样例路径必须真实存在，登记了却找不到文件也红。
"""

from __future__ import annotations

import io
import os
import re

from conformance import yamlmini

LEVELS = ("verified", "title_only", "unverified")


def _read(repo_root: str, rel: str) -> str:
    with io.open(os.path.join(repo_root, rel), encoding="utf-8") as fh:
        return fh.read()


def section(text: str, number: int) -> str:
    start = text.find("## %d." % number)
    assert start >= 0, "UPSTREAM.md 里没有 §%d" % number
    nxt = text.find("\n## ", start + 1)
    return text[start:] if nxt < 0 else text[start:nxt]


def table_rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(set(cell) <= set("-: ") for cell in cells):
            continue  # 分隔行
        rows.append(cells)
    return rows[1:]  # 去掉表头


def catalog_standards(repo_root: str) -> dict[str, str]:
    data = yamlmini.loads(_read(repo_root, os.path.join("standards", "catalog.yaml")))
    out = {}
    for domain in data["domains"]:
        for standard in domain["standards"]:
            out[standard["id"]] = standard["verification"]
    return out


def level_of(cell: str) -> str:
    for word in LEVELS:
        if re.search(r"(?<![a-z_])%s(?![a-z_])" % word, cell):
            return word
    return ""


def first_backticked(cell: str) -> str:
    """单元格里的路径可能后面还跟着说明（如「（字段投影，非副本）」），只取首个反引号内的内容。"""
    match = re.search(r"`([^`]+)`", cell)
    return match.group(1) if match else cell.strip()


def test_upstream_lists_every_catalog_standard(repo_root: str) -> None:
    listed = {row[0].strip("`") for row in table_rows(section(_read(repo_root, "UPSTREAM.md"), 1))}
    known = set(catalog_standards(repo_root))
    missing = known - listed
    extra = listed - known
    assert not missing, "目录里有、UPSTREAM §1 没登记的标准：%s" % ", ".join(sorted(missing))
    assert not extra, "UPSTREAM §1 登记了、目录里没有的标准：%s" % ", ".join(sorted(extra))


def test_upstream_verification_matches_catalog(repo_root: str) -> None:
    known = catalog_standards(repo_root)
    problems = []
    for row in table_rows(section(_read(repo_root, "UPSTREAM.md"), 1)):
        std = row[0].strip("`")
        if std not in known:
            continue
        want = known[std]
        got = level_of(row[-1])
        if got != want:
            problems.append("%s: UPSTREAM 写 %r，目录写 %r" % (std, got, want))
    assert not problems, "核验级别对不上：\n" + "\n".join(problems)


def test_upstream_artifact_samples_exist(repo_root: str) -> None:
    missing = []
    for row in table_rows(section(_read(repo_root, "UPSTREAM.md"), 2)):
        path = first_backticked(row[0])
        if not path.startswith("kits/"):
            continue
        if not os.path.exists(os.path.join(repo_root, path.replace("/", os.sep))):
            missing.append(path)
    assert not missing, "§2 登记的样例找不到文件：\n" + "\n".join(missing)


def test_row_parsers_are_not_vacuous(repo_root: str) -> None:
    """解析器自身要证明抓得住东西，否则上面三条可能对着空表通过。"""
    text = _read(repo_root, "UPSTREAM.md")
    standards = table_rows(section(text, 1))
    artifacts = table_rows(section(text, 2))
    assert len(standards) == len(catalog_standards(repo_root)), (
        "§1 行数 %d 与标准数 %d 不等" % (len(standards), len(catalog_standards(repo_root)))
    )
    assert len(artifacts) >= 3, "§2 只解析出 %d 行" % len(artifacts)
    assert level_of("verified（EXPRESS 原文）") == "verified"
    assert level_of("title_only") == "title_only"
    assert level_of("**unverified**") == "unverified"
    assert level_of("仅公开页面") == ""
