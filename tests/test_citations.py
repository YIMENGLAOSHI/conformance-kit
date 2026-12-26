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
        assert entry["artifacts"], "每条引用至少登记一个待核产物"
        # 提交可以写在条目上，也可以写在每个产物上（同一个样例、两个版本、两串哈希）。
        # 但"两边都没有提交"是不允许的：那样无从核对。
        entry_commit = entry.get("cited_commit")
        if "cited_commit" in entry:
            assert len(entry_commit) == 40, "cited_commit 必须是完整 sha"
        for artifact in entry["artifacts"]:
            assert artifact["kind"] in ("file", "receipt_core")
            assert artifact["path"]
            key = "sha256" if artifact["kind"] == "file" else "core_sha256"
            assert len(artifact[key]) == 64
            if "commit" in artifact:
                assert len(artifact["commit"]) == 40, "产物级 commit 必须是完整 sha"
            assert entry_commit or artifact.get("commit"), "产物 %s 没有任何提交可核" % artifact["path"]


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


def _doc_with(*hashes, external=()):
    entry = {
        "id": "t",
        "consumer_repo": "o/n",
        "consumer_file": "README.md",
        "consumer_must_contain": hashes[0] if hashes else "x",
        "cited_repo": "o/n",
        "cited_commit": "0" * 40,
        "artifacts": [{"kind": "file", "path": "a", "sha256": h} for h in hashes],
    }
    return {
        "schema": "conformance-kit/citations/1",
        "citations": [entry],
        "external": [{"sha256": h, "where": "w", "why": "外部"} for h in external],
    }


def test_scan_flags_hash_nobody_checks(tmp_path, capsys):
    """文档里写下一串没人登记的哈希 → 扫描必须报出来（这正是'看不见的引用'）。"""
    tool = _load_tool()
    stray = "a" * 64
    (tmp_path / "doc.md").write_text("结果：`%s`\n" % stray, encoding="utf-8")
    code = tool.scan(_doc_with("b" * 64), [str(tmp_path)], quiet=False)
    out = capsys.readouterr().out
    assert code == 1
    assert stray in out
    assert "unregistered=1" in out


def test_scan_accepts_registered_and_external(tmp_path):
    tool = _load_tool()
    registered = "b" * 64
    external = "c" * 64
    (tmp_path / "doc.md").write_text("%s %s\n" % (registered, external), encoding="utf-8")
    assert tool.scan(_doc_with(registered, external=[]), [str(tmp_path)], quiet=True) == 1
    assert tool.scan(_doc_with(registered, external=[external]), [str(tmp_path)], quiet=True) == 0


def test_scan_ignores_commit_shas(tmp_path):
    """40 位提交 sha 不是"要被核的哈希"，别误报。"""
    tool = _load_tool()
    (tmp_path / "doc.md").write_text("钉 `%s`\n" % ("d" * 40), encoding="utf-8")
    assert tool.scan(_doc_with("b" * 64), [str(tmp_path)], quiet=True) == 0


def test_own_docs_are_fully_registered(capsys):
    """本仓文档里出现的每个 64 位哈希，都必须已登记或在外部白名单里。

    这条是会真红的：往 docs/ 里贴一串来源不明的哈希，CI 就挂。
    """
    tool = _load_tool()
    with open(CITATIONS, encoding="utf-8") as fh:
        doc = json.load(fh)
    assert tool.scan(doc, [REPO_ROOT], quiet=False) == 0, capsys.readouterr().out


def test_shallow_clone_is_not_verified_not_fail(monkeypatch):
    """浅克隆里老提交取不到，是本地取样不全，不是引用写错——报 NOT_VERIFIED 并给补齐命令。"""
    tool = _load_tool()
    entry = {
        "id": "old-pin",
        "consumer_repo": "YIMENGLAOSHI/conformance-kit",
        "cited_repo": "YIMENGLAOSHI/conformance-kit",
        "cited_commit": "a" * 40,
        "artifacts": [{"kind": "file", "path": "x", "sha256": "0" * 64}],
    }
    monkeypatch.setattr(tool, "_git", lambda *a, **k: (128, b""))
    monkeypatch.setattr(tool, "_is_shallow", lambda *a, **k: True)
    status, notes = tool.check_entry(entry, REPO_ROOT)
    assert status == tool.NOT_VERIFIED
    assert any("git fetch origin" in n for n in notes)

    monkeypatch.setattr(tool, "_is_shallow", lambda *a, **k: False)
    status, notes = tool.check_entry(entry, REPO_ROOT)
    assert status == tool.FAIL
    assert any("不存在" in n for n in notes)


def test_artifact_commit_overrides_entry_commit(monkeypatch):
    """同一个样例在两个版本下有两串哈希时，产物各自带 commit，两串都要真核到各自提交。"""
    tool = _load_tool()
    seen = []

    def fake_git(repo_dir, *args):
        return 0, b"commit"

    def fake_artifact(repo_dir, commit, artifact):
        seen.append((commit, artifact["path"]))
        return tool.PASS, "%s ok" % artifact["path"]

    monkeypatch.setattr(tool, "_git", fake_git)
    monkeypatch.setattr(tool, "_check_artifact", fake_artifact)
    old, new = "a" * 40, "b" * 40
    entry = {
        "id": "two-versions",
        "cited_repo": "YIMENGLAOSHI/conformance-kit",
        "cited_commit": old,
        "artifacts": [
            {"kind": "receipt_core", "path": "x.json", "core_sha256": "1" * 64},
            {"kind": "receipt_core", "path": "x.json", "core_sha256": "2" * 64, "commit": new},
        ],
    }
    status, _ = tool.check_entry(entry, REPO_ROOT)
    assert status == tool.PASS
    assert seen == [(old, "x.json"), (new, "x.json")]


def test_artifact_without_any_commit_fails(monkeypatch):
    """条目和产物都不给提交 → 无从核对，必须红，不能默默跳过。"""
    tool = _load_tool()
    monkeypatch.setattr(tool, "_git", lambda *a, **k: (0, b"commit"))
    entry = {
        "id": "no-commit",
        "cited_repo": "YIMENGLAOSHI/conformance-kit",
        "artifacts": [{"kind": "file", "path": "x", "sha256": "0" * 64}],
    }
    status, notes = tool.check_entry(entry, REPO_ROOT)
    assert status == tool.FAIL
    assert any("无从核对" in n for n in notes)
