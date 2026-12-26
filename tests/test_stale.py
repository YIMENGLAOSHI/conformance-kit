# -*- coding: utf-8 -*-
"""残留检查（tools/verify_stale.py）的回归用例。

要证明的是：升级之后**文档里抄着的旧值会被点名**，而不是整体红一下；
以及"第一次生成锁、没得比"必须是 NOT_VERIFIED，不能伪装成 PASS。
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "a" * 64
NEW = "b" * 64


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "verify_stale", os.path.join(REPO_ROOT, "tools", "verify_stale.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def tool():
    return _load_tool()


def _lock(cores, commit="c" * 40):
    return {
        "schema": "conformance-kit/lock/1",
        "pin": {"repo": "x/y", "commit": commit, "version": "0.1.1"},
        "entries": [
            {"kit": "gxp-data-integrity", "input": "data/%d.json" % i,
             "receipt": "receipts/%d.json" % i, "core_sha256": core}
            for i, core in enumerate(cores)
        ],
    }


def _git(args, cwd):
    proc = subprocess.run(["git"] + args, cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8", "replace")


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _git(["init", "-q"], tmp_path)
    _git(["config", "user.email", "t@example.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "0.json").write_text("{}", encoding="utf-8")
    # 上一版：锁里是旧值，文档里也写着旧值（那时候它是对的）
    (tmp_path / "conformance.lock.json").write_text(
        json.dumps(_lock([OLD]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (tmp_path / "docs" / "SCIENCE.md").write_text(
        "# 结果\n\n回执 core `%s`。\n" % OLD, encoding="utf-8"
    )
    _git(["add", "-A"], tmp_path)
    _git(["commit", "-q", "-m", "init"], tmp_path)
    return tmp_path


def test_old_value_still_in_docs_is_reported(tool, repo, capsys):
    """升级锁到新值、文档没改：必须点名到文件与行号。"""
    (repo / "conformance.lock.json").write_text(
        json.dumps(_lock([NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    code = tool.main(["--lock", "conformance.lock.json", "--root", str(repo)])
    out = capsys.readouterr().out
    assert code == 1, out
    assert "docs/SCIENCE.md:3" in out, "要指到文件与行号，不能只说'有残留'"
    assert "retired=1 hits=1" in out


def test_docs_updated_means_clean(tool, repo, capsys):
    (repo / "docs" / "SCIENCE.md").write_text(
        "# 结果\n\n回执 core 见 `conformance.lock.json`。\n", encoding="utf-8"
    )
    (repo / "conformance.lock.json").write_text(
        json.dumps(_lock([NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert tool.main(["--lock", "conformance.lock.json", "--root", str(repo)]) == 0


def test_lock_file_itself_is_not_a_hit(tool, repo, capsys):
    """锁文件里当然有值；但它不该被当成'残留'。"""
    (repo / "conformance.lock.json").write_text(
        json.dumps(_lock([OLD, NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (repo / "docs" / "SCIENCE.md").write_text("无引用\n", encoding="utf-8")
    assert tool.main(["--lock", "conformance.lock.json", "--root", str(repo)]) == 0


def test_unchanged_entries_are_not_retired(tool, repo, capsys):
    """只升了别的条目时，没变的 core 不算"被换掉"。"""
    (repo / "conformance.lock.json").write_text(
        json.dumps(_lock([OLD, NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert tool.main(["--lock", "conformance.lock.json", "--root", str(repo)]) == 0
    assert "没有 core 被换掉" in capsys.readouterr().out


def test_first_lock_is_not_verified(tool, tmp_path, monkeypatch, capsys):
    """没有上一版可比：这是 NOT_VERIFIED，不是 PASS。"""
    monkeypatch.chdir(tmp_path)
    _git(["init", "-q"], tmp_path)
    (tmp_path / "conformance.lock.json").write_text(
        json.dumps(_lock([NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert tool.main(["--lock", "conformance.lock.json", "--root", str(tmp_path)]) == 0
    assert "NOT_VERIFIED" in capsys.readouterr().out
    assert tool.main(
        ["--lock", "conformance.lock.json", "--root", str(tmp_path), "--strict"]
    ) == 3, "--strict 下'没得比'必须让构建失败"


def test_previous_lock_can_be_given_explicitly(tool, repo, tmp_path, capsys):
    """也可以直接把上一版锁递进来（不依赖 HEAD）。"""
    old = tmp_path / "old.lock.json"
    old.write_text(json.dumps(_lock([OLD]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (repo / "conformance.lock.json").write_text(
        json.dumps(_lock([NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    code = tool.main(
        ["--lock", "conformance.lock.json", "--root", str(repo),
         "--previous-lock", str(old)]
    )
    assert code == 1
    assert "docs/SCIENCE.md:3" in capsys.readouterr().out


def test_shallow_clone_is_not_verified(tool, tmp_path, monkeypatch, capsys):
    """浅克隆只看得到一条提交：那是"没得比"，不能报成"每一版都相同"。"""
    origin = tmp_path / "origin"
    origin.mkdir()
    monkeypatch.chdir(origin)
    _git(["init", "-q"], origin)
    _git(["config", "user.email", "t@example.com"], origin)
    _git(["config", "user.name", "t"], origin)
    (origin / "conformance.lock.json").write_text(
        json.dumps(_lock([OLD]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _git(["add", "-A"], origin)
    _git(["commit", "-q", "-m", "0.1.0"], origin)
    (origin / "conformance.lock.json").write_text(
        json.dumps(_lock([NEW]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _git(["add", "-A"], origin)
    _git(["commit", "-q", "-m", "0.1.1"], origin)

    clone = tmp_path / "shallow"
    _git(["clone", "-q", "--depth", "1", origin.as_uri(), str(clone)], tmp_path)
    monkeypatch.chdir(clone)
    code = tool.main(["--lock", "conformance.lock.json", "--root", str(clone), "--strict"])
    out = capsys.readouterr().out
    assert code == 3, out
    assert "NOT_VERIFIED" in out
    assert "浅克隆" in out
