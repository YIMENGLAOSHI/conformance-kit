# -*- coding: utf-8 -*-
"""跨仓引用校验（tools/verify_citations.py）的回归用例。

要点：**这个工具有没有"永远绿"的倾向**，只能靠篡改来证明。
"""

from __future__ import annotations

import importlib.util
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITATIONS = os.path.join(REPO_ROOT, "citations.json")


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "verify_citations", os.path.join(REPO_ROOT, "tools", "verify_citations.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_citations_file_is_well_formed():
    with open(CITATIONS, encoding="utf-8") as fh:
        doc = json.load(fh)
    assert doc["schema"] == "conformance-kit/citations/1"
    entries = doc["citations"]
    assert entries, "登记表不能为空——空表会让校验永远通过"
    ids = set()
    for entry in entries:
        assert entry["id"] and entry["id"] not in ids, "id 必须唯一"
        ids.add(entry["id"])
        assert "/" in entry["cited_repo"], "cited_repo 用 owner/name 形式"
        assert len(entry["cited_commit"]) == 40, "cited_commit 必须是完整 sha"
        assert entry["artifacts"], "每条引用至少登记一个待核产物"
        for artifact in entry["artifacts"]:
            assert artifact["kind"] in ("file", "receipt_core")
            assert artifact["path"]
            key = "sha256" if artifact["kind"] == "file" else "core_sha256"
            assert len(artifact[key]) == 64


def test_tampered_hash_turns_red(monkeypatch):
    """把被引用字节换成别的，重算必须判 FAIL，而不是继续绿。"""
    tool = _load_tool()
    receipt = {
        "schema": "conformance-kit/receipt/1",
        "core": {"a": 1},
        "core_sha256": "",
    }
    from conformance import receipt as receipt_mod

    receipt["core_sha256"] = receipt_mod.sha_obj(receipt["core"])
    raw = json.dumps(receipt).encode("utf-8")

    monkeypatch.setattr(tool, "_blob_bytes", lambda *a, **k: (raw, ""))
    status, _ = tool._check_artifact(
        ".", "0" * 40, {"kind": "receipt_core", "path": "x.json", "core_sha256": receipt["core_sha256"]}
    )
    assert status == tool.PASS

    status, note = tool._check_artifact(
        ".", "0" * 40, {"kind": "receipt_core", "path": "x.json", "core_sha256": "1" * 64}
    )
    assert status == tool.FAIL
    assert "≠" in note


def test_missing_source_is_not_verified_not_pass():
    """查不到本地检出时必须报 NOT_VERIFIED：不猜，也不当成通过。"""
    tool = _load_tool()
    entry = {
        "id": "ghost",
        "consumer_repo": "YIMENGLAOSHI/does-not-exist",
        "consumer_file": "README.md",
        "consumer_must_contain": "abc",
        "cited_repo": "YIMENGLAOSHI/does-not-exist",
        "cited_commit": "0" * 40,
        "artifacts": [{"kind": "file", "path": "README.md", "sha256": "0" * 64}],
    }
    status, _ = tool.check_entry(entry, os.path.join(REPO_ROOT, "_no_such_sibling"))
    assert status == tool.NOT_VERIFIED
