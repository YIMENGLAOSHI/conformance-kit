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
        assert release.get("named_in"), "要写明哪些文档提到这个标签"
