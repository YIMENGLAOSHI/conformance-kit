# -*- coding: utf-8 -*-
"""``docs/RECEIPT.md`` 是回执的对外规范：它列出的字段必须就是代码真产出的字段。

它是"给人看的规范"，而回执是机器产物——两边各自演化时谁也不会红：

* 代码里加了字段（比如 ``disclosures``），文档没跟上：读者按文档实现一个校验器，会拒掉合法回执；
* 文档里写了不存在的字段：读者照着写，永远对不上；
* 文档里的例子写着上一版的版本号（实测：``"version": "0.1.1"``，而当前是 0.1.2）。

所以这里做双向核对：

1. 结构块里的外层信封键 == 真实回执的外层键；
2. ``## 2. core 字段`` 那张表的字段 == 真实回执 ``core`` 的键；
3. 例子里的 ``engine.version`` 必须是当前 ``conformance.__version__``。

例子块不是严格 JSON（里面有 ``"..."`` 当占位），所以按缩进取顶层键，而不是 ``json.loads``。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re

import conformance

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(REPO_ROOT, "docs", "RECEIPT.md")
ENVELOPE_RE = re.compile(r"^  \"([a-z0-9_]+)\"", re.M)
ENGINE_RE = re.compile(r'"name":\s*"conformance-kit",\s*"version":\s*"([0-9][0-9.]*)"')


def _doc_text():
    with io.open(DOC, encoding="utf-8") as fh:
        return fh.read()


def _doc_envelope_keys():
    block = re.search(r"```json\n(.*?)\n```", _doc_text(), re.S).group(1)
    return set(ENVELOPE_RE.findall(block))


def _doc_core_fields():
    """``## 2.`` 里那张 core 字段表；``### checks[] 条目`` 那张是另一个对象，切掉。"""
    section = _doc_text().split("## 2. ", 1)[1].split("\n### ", 1)[0]
    fields = set()
    for line in section.splitlines():
        if line.startswith("| `"):
            fields.add(line.split("|")[1].strip().strip("`"))
    return fields


def _receipts():
    return sorted(glob.glob(os.path.join(REPO_ROOT, "kits", "*", "expected", "*.receipt.json")))


def _real_keys():
    envelope, core_keys = set(), set()
    for path in _receipts():
        with io.open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        envelope |= set(doc.keys())
        core_keys |= set(doc["core"].keys())
    return envelope, core_keys


def test_doc_envelope_matches_real_receipts():
    doc_keys = _doc_envelope_keys()
    real_keys, _core = _real_keys()
    assert doc_keys, "结构块里没取到任何键：解析可能已经失效"
    assert doc_keys == real_keys, (
        "docs/RECEIPT.md 的外层信封与真实回执对不上\n  只有文档有：%s\n  只有回执有：%s"
        % (sorted(doc_keys - real_keys), sorted(real_keys - doc_keys))
    )


def test_doc_core_fields_match_real_receipts():
    doc_fields = _doc_core_fields()
    _env, real_fields = _real_keys()
    assert len(doc_fields) >= 8, "只解析出 %d 个 core 字段，样本太少，这道门可能空转了" % len(doc_fields)
    assert doc_fields == real_fields, (
        "docs/RECEIPT.md 的 core 字段表与真实回执对不上\n  只有文档有：%s\n  只有回执有：%s"
        % (sorted(doc_fields - real_fields), sorted(real_fields - doc_fields))
    )


def test_doc_engine_version_is_current():
    """例子里的 ``engine.version`` 会随手抄，抄上一个版本照样发布——所以它得是当前版本。"""
    found = ENGINE_RE.findall(_doc_text())
    assert found, "docs/RECEIPT.md 里找不到 engine 例子（测试的前提变了）"
    for version in found:
        assert version == conformance.__version__, (
            "docs/RECEIPT.md 的 engine 例子写着 %s，当前版本是 %s"
            % (version, conformance.__version__)
        )
