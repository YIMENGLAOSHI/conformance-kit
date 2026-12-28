# -*- coding: utf-8 -*-
"""`catalog_version` 这件事以前没有人核：两份不同字节可以都自称 1.0.0。

实测过一次：`standards/catalog.yaml` 在 0.1.2 多了一个 `attribution` 域
（59215 B / sha `8fa4a87dbe50…` → 62290 B / sha `e1777d52b3d7…`，标准 12 → 13 条），
而 `catalog_version` 与 `updated` 都停在 `1.0.0` / `2026-12-15`。

回执之间不会混：每份回执的目录身份是 `core.catalog.sha256`，逐字节。但下游若拿
`catalog_version` 判"目录没变"，就会判错——同一个 `1.0.0` 对应过两份不同内容。

这一族测试管两件事，都只读文件、不联网：

1. ``docs/CATALOG.md`` 里那段结构示例是**手抄**的版本字段，必须与
   ``standards/catalog.yaml`` 逐字一致；
2. ``standards/CHANGELOG.md`` 最新一节必须写着当前字节的 sha256 与当前
   ``catalog_version``——再动目录而不写变更记录，这一条就红。

第 2 条的用意不是"让人记得写文档"，而是把"要不要升版本号"这个判断逼到台面上：
字节一变，本节必然过期，写新一节时就得说清版本号升不升、为什么。
"""

from __future__ import annotations

import hashlib
import io
import os
import re

from conformance import yamlmini

_CATALOG_REL = os.path.join("standards", "catalog.yaml")
_CHANGELOG_REL = os.path.join("standards", "CHANGELOG.md")
_DOC_REL = os.path.join("docs", "CATALOG.md")

_SECTION_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2}) — (.+)$", re.M)


def _read_bytes(repo_root: str, rel: str) -> bytes:
    with io.open(os.path.join(repo_root, rel), "rb") as fh:
        return fh.read()


def _read_text(repo_root: str, rel: str) -> str:
    return _read_bytes(repo_root, rel).decode("utf-8")


def _catalog_version_and_sha(repo_root: str) -> tuple[str, str, str]:
    raw = _read_bytes(repo_root, _CATALOG_REL)
    data = yamlmini.loads(raw.decode("utf-8"))
    return str(data["catalog_version"]), str(data["updated"]), hashlib.sha256(raw).hexdigest()


def _doc_quoted_fields(repo_root: str) -> tuple[str, str]:
    text = _read_text(repo_root, _DOC_REL)
    version = re.search(r'^catalog_version:\s*"([^"]+)"', text, re.M)
    updated = re.search(r'^updated:\s*"([^"]+)"', text, re.M)
    assert version is not None, "docs/CATALOG.md 里没有 catalog_version 示例行"
    assert updated is not None, "docs/CATALOG.md 里没有 updated 示例行"
    return version.group(1), updated.group(1)


def _dated_sections(text: str) -> list[tuple[str, str]]:
    marks = list(_SECTION_RE.finditer(text))
    out = []
    for i, match in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((match.group(1), text[match.start():end]))
    return out


def _newest_section(text: str) -> tuple[str, str]:
    sections = _dated_sections(text)
    assert sections, "standards/CHANGELOG.md 里没有 `## YYYY-MM-DD — 标题` 形式的节"
    return max(sections, key=lambda pair: pair[0])


def section_problems(section: str, version: str, sha256: str) -> list[str]:
    """最新一节缺了什么：版本号或字节指纹。纯函数，便于用合成样本证明它抓得到。"""
    problems = []
    if version not in section:
        problems.append("最新一节没写当前 catalog_version=%r" % version)
    if sha256[:12] not in section:
        problems.append("最新一节没写当前目录字节 sha256 前 12 位=%r" % sha256[:12])
    return problems


def test_docs_catalog_mirrors_source_version_fields(repo_root: str) -> None:
    version, updated, _ = _catalog_version_and_sha(repo_root)
    doc_version, doc_updated = _doc_quoted_fields(repo_root)
    assert doc_version == version, (
        "docs/CATALOG.md 抄的 catalog_version=%r，standards/catalog.yaml 是 %r"
        % (doc_version, version)
    )
    assert doc_updated == updated, (
        "docs/CATALOG.md 抄的 updated=%r，standards/catalog.yaml 是 %r"
        % (doc_updated, updated)
    )


def test_standards_changelog_pins_current_catalog_bytes(repo_root: str) -> None:
    version, updated, sha = _catalog_version_and_sha(repo_root)
    date, section = _newest_section(_read_text(repo_root, _CHANGELOG_REL))
    problems = section_problems(section, version, sha)
    assert not problems, "standards/CHANGELOG.md 最新一节（%s）与目录对不上：%s" % (
        date,
        "；".join(problems),
    )
    assert date >= updated, (
        "最新一节日期 %s 早于目录的 updated=%s" % (date, updated)
    )


def test_section_checker_catches_missing_sha() -> None:
    version, _updated, sha = _catalog_version_and_sha(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    good = "## 2026-12-28 — demo\n\n版本 %s，字节 %s\n" % (version, sha[:12])
    assert section_problems(good, version, sha) == []
    bad = good.replace(sha[:12], "000000000000")
    assert section_problems(bad, version, sha), "字节指纹写错却没报"


def test_section_checker_catches_wrong_version() -> None:
    version, _updated, sha = _catalog_version_and_sha(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    good = "## 2026-12-28 — demo\n\n版本 %s，字节 %s\n" % (version, sha[:12])
    assert section_problems(good, version, sha) == []
    bad = good.replace(version, "9.9.9")
    assert section_problems(bad, version, sha), "版本号写错却没报"
