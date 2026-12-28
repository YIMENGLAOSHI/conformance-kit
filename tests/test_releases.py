# -*- coding: utf-8 -*-
"""标签指向校验（tools/verify_releases.py）的回归用例。

这条工具的意义全在"能不能真的红"：标签被移动、被换成轻量、远端没了，
都必须红；只有在"问不到远端"时才允许 NOT_VERIFIED——因为那时确实不知道。
"""

from __future__ import annotations

import importlib.util
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASES = os.path.join(REPO_ROOT, "releases.json")

COMMIT = "a" * 40
OBJ = "b" * 40


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "verify_releases", os.path.join(REPO_ROOT, "tools", "verify_releases.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _release(**over):
    base = {
        "tag": "v1.0.0",
        "commit": COMMIT,
        "annotated": True,
        "tag_object": OBJ,
        "named_in": ["README.md"],
        "why": "测试",
    }
    base.update(over)
    return base


def _remote(monkeypatch, tool, mapping):
    monkeypatch.setattr(tool, "_ls_remote", lambda remote, pattern: mapping)


def test_annotated_tag_matching_is_pass(monkeypatch):
    tool = _load_tool()
    _remote(monkeypatch, tool, {
        "refs/tags/v1.0.0": OBJ,
        "refs/tags/v1.0.0^{}": COMMIT,
    })
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.PASS, notes


def test_moved_tag_is_fail(monkeypatch):
    """标签被指向别的提交：所有写着旧 sha 的文档都过期了，必须红。"""
    tool = _load_tool()
    _remote(monkeypatch, tool, {
        "refs/tags/v1.0.0": OBJ,
        "refs/tags/v1.0.0^{}": "c" * 40,
    })
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.FAIL
    assert any("被移动过" in n for n in notes)


def test_lightweight_tag_is_fail_when_annotated_expected(monkeypatch):
    """轻量标签没有 ^{} 行，文档里那条 ls-remote 会空手而归——本项目真踩过这个坑。"""
    tool = _load_tool()
    _remote(monkeypatch, tool, {"refs/tags/v1.0.0": COMMIT})
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.FAIL
    assert any("轻量" in n for n in notes)


def test_missing_tag_on_remote_is_fail(monkeypatch):
    tool = _load_tool()
    _remote(monkeypatch, tool, {})
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.FAIL
    assert any("远端没有标签" in n for n in notes)


def test_retagged_same_commit_is_fail(monkeypatch):
    """同一提交重打标签：提交没变，但 release 正文里的说明可能过期。"""
    tool = _load_tool()
    _remote(monkeypatch, tool, {
        "refs/tags/v1.0.0": "d" * 40,
        "refs/tags/v1.0.0^{}": COMMIT,
    })
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.FAIL
    assert any("重打过标签" in n for n in notes)


def test_unreachable_remote_is_not_verified(monkeypatch):
    """问不到远端就报 NOT_VERIFIED：不猜，也不当成通过。"""
    tool = _load_tool()
    monkeypatch.setattr(tool, "_ls_remote", lambda remote, pattern: None)
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.NOT_VERIFIED
    assert any("未核" in n for n in notes)


def test_offline_without_local_tag_is_not_verified(monkeypatch):
    tool = _load_tool()
    monkeypatch.setattr(tool, "_local_tag", lambda tag: None)
    status, notes = tool.check_release(_release(), "origin", offline=True)
    assert status == tool.NOT_VERIFIED
    assert any("git fetch --tags" in n for n in notes)


def test_releases_file_is_well_formed():
    with open(RELEASES, encoding="utf-8") as fh:
        doc = json.load(fh)
    assert doc["schema"] == "conformance-kit/releases/1"
    tags = doc["releases"]
    assert tags, "登记表不能为空——空表会让校验永远通过"
    seen = set()
    for release in tags:
        assert release["tag"] and release["tag"] not in seen, "tag 必须唯一"
        seen.add(release["tag"])
        assert len(release["commit"]) == 40
        assert release.get("annotated") is True, "已发布标签应当是附注标签"
        assert len(release.get("tag_object", "")) == 40
        assert release.get("named_in"), "要写明哪些文档把「这个标签」和「这串 sha」写在一起"


# ---- named_in：从"哪些文档提到这个标签"改成"标签移动时必须跟着改的文档"，于是它可核了 ----


def _real_releases():
    with open(RELEASES, encoding="utf-8") as fh:
        return json.load(fh)["releases"]


def test_named_in_matches_repo_docs():
    """仓里这份登记表与 Markdown 双向一致：登记的篇篇都写着 sha，写着 sha 的篇篇都登记了。"""
    tool = _load_tool()
    docs = tool.read_docs()
    for release in _real_releases():
        status, notes = tool.check_named_in(release, docs)
        assert status == tool.PASS, (release["tag"], notes)


def test_named_in_rejects_listed_file_without_the_sha():
    """登记了一篇只提到标签名、没写 sha 的文件：标签移动时它不会过期，登记它就假了。"""
    tool = _load_tool()
    docs = tool.read_docs()
    release = dict(_real_releases()[2], named_in=["docs/CATALOG.md"])
    status, notes = tool.check_named_in(release, docs)
    assert status == tool.FAIL
    assert any("没有这串 40 位 sha" in n for n in notes), notes


def test_named_in_rejects_missing_file():
    tool = _load_tool()
    status, notes = tool.check_named_in(dict(_real_releases()[2], named_in=["docs/nope.md"]), tool.read_docs())
    assert status == tool.FAIL
    assert any("不在仓里" in n for n in notes), notes


def test_named_in_catches_unlisted_doc_quoting_the_sha():
    """反向漏登记：``CHANGELOG.md`` 写着 ``v0.1.0`` 的完整 sha，登记表里却没有它。

    这就是改之前真实存在的状态——三条标签一条都没登记 CHANGELOG，而这个字段当时
    只被要求"非空"，于是没人发现。
    """
    tool = _load_tool()
    docs = tool.read_docs()
    release = dict(_real_releases()[0], named_in=["README.md", "docs/INTEGRATE.md", "docs/VERSION-PINNING.md"])
    status, notes = tool.check_named_in(release, docs)
    assert status == tool.FAIL
    assert any("CHANGELOG.md" in n and "没登记进 named_in" in n for n in notes), notes


def test_named_in_failure_is_not_hidden_by_unreachable_remote(monkeypatch):
    """named_in 是纯本地判断：外地核不动时不能把"登记写错了"盖成 NOT_VERIFIED。"""
    tool = _load_tool()
    monkeypatch.setattr(tool, "_ls_remote", lambda remote, pattern: None)
    release = dict(_real_releases()[2], named_in=["docs/nope.md"])
    status, notes = tool.check_release(release, "origin", offline=False, docs=tool.read_docs())
    assert status == tool.FAIL, notes


def test_check_release_still_works_without_docs(monkeypatch):
    """把工具单独拷进别的仓时（那边没有这些 Markdown），``docs=None`` 就不核这一项。"""
    tool = _load_tool()
    _remote(monkeypatch, tool, {
        "refs/tags/v1.0.0": OBJ,
        "refs/tags/v1.0.0^{}": COMMIT,
    })
    status, notes = tool.check_release(_release(), "origin", offline=False)
    assert status == tool.PASS, notes

