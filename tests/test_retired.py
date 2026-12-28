# -*- coding: utf-8 -*-
"""退役登记表（tools/build_retired.py）与它的两种用法。

要证明的是三件事：
1. "哪个值在哪个版本退役"从标签算得对（不是手写的）；
2. 登记表与标签不一致时 `--check` 会红——它不能变成一份没人核的死文件；
3. `--pin-version` 的方向正确：钉 0.1.0 的人不该被 0.1.1 才退役的值判红。
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1 = "1" * 64
V2 = "2" * 64
V3 = "3" * 64


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(REPO_ROOT, "tools", name + ".py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def build_tool():
    return _load_tool("build_retired")


@pytest.fixture()
def stale_tool():
    return _load_tool("verify_stale")


def _git(args, cwd):
    proc = subprocess.run(["git"] + args, cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8", "replace")


def _receipt(core):
    return json.dumps({"schema": "conformance-kit/receipt/1", "core_sha256": core,
                       "core": {}}, ensure_ascii=False, indent=2) + "\n"


def _write_expected(repo, kit, sample, core):
    d = repo / "kits" / kit / "expected"
    d.mkdir(parents=True, exist_ok=True)
    (d / (sample + ".receipt.json")).write_text(_receipt(core), encoding="utf-8")


def _tag(repo, tag, message="rel"):
    _git(["add", "-A"], repo)
    _git(["commit", "-q", "-m", message], repo)
    _git(["tag", "-a", tag, "-m", tag], repo)


@pytest.fixture()
def released(tmp_path):
    """两版：v0.1.0 有 A/B 两个样例，v0.1.1 里 A 的 core 变了、B 没变。"""
    _git(["init", "-q"], tmp_path)
    _git(["config", "user.email", "t@example.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    (tmp_path / "releases.json").write_text(json.dumps({
        "schema": "conformance-kit/releases/1",
        "releases": [{"tag": "v0.1.0"}, {"tag": "v0.1.1"}],
    }, ensure_ascii=False), encoding="utf-8")
    _write_expected(tmp_path, "midi-musicxml", "a", V1)
    _write_expected(tmp_path, "midi-musicxml", "b", V2)
    _tag(tmp_path, "v0.1.0")
    _write_expected(tmp_path, "midi-musicxml", "a", V3)
    _tag(tmp_path, "v0.1.1")
    return tmp_path


def test_retired_entries_come_from_tags(build_tool, released, monkeypatch):
    """v0.1.0 的 a 值在 v0.1.1 退役；b 没变就不该出现在表里。"""
    monkeypatch.chdir(released)
    assert build_tool.main(["--root", str(released), "--quiet"]) == 0
    doc = json.loads((released / "retired.json").read_text(encoding="utf-8"))
    assert doc["schema"] == "conformance-kit/retired/1"
    assert doc["current_version"] == "0.1.1"
    assert len(doc["entries"]) == 1, "只该登记真正被换掉的那一个"
    entry = doc["entries"][0]
    assert entry["core_sha256"] == V1
    assert entry["sample"] == "a"
    assert entry["last_version"] == "0.1.0"
    assert entry["retired_in"] == "0.1.1"


def test_check_detects_drift(build_tool, released, monkeypatch, capsys):
    """有人手改登记表、或标签/样例变了却没重算：--check 必须红。"""
    monkeypatch.chdir(released)
    assert build_tool.main(["--root", str(released), "--quiet"]) == 0
    out = released / "retired.json"
    assert build_tool.main(["--root", str(released), "--check", "--quiet"]) == 0

    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["entries"][0]["core_sha256"] = V2
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert build_tool.main(["--root", str(released), "--check", "--quiet"]) == 1
    assert "漂移" in capsys.readouterr().err


def test_missing_tag_is_not_verified(build_tool, released, monkeypatch, capsys):
    """标签取不到（浅克隆）时是 NOT_VERIFIED，不能报成'没有退役'。"""
    monkeypatch.chdir(released)
    _git(["tag", "-d", "v0.1.0"], released)
    assert build_tool.main(["--root", str(released), "--quiet"]) == 3
    assert "NOT_VERIFIED" in capsys.readouterr().out


def test_retired_mode_reports_hits(stale_tool, released, monkeypatch, capsys):
    """登记表模式：文档里还留着 v0.1.0 的值必须被点名。"""
    monkeypatch.chdir(released)
    assert build_tool_main(released) == 0
    (released / "docs").mkdir(exist_ok=True)
    (released / "docs" / "NOTE.md").write_text("旧值 `%s`\n" % V1, encoding="utf-8")
    _git(["add", "-A"], released)  # 扫描只认 git 跟踪的文件
    code = stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.1",
                            "--root", str(released)])
    out = capsys.readouterr().out
    assert code == 1
    assert "docs/NOTE.md:1" in out
    assert "retired=1 hits=1" in out
    assert "0.1.1 起作废" in out, "要告诉读者这串值是什么、什么时候作废的"


def test_pin_version_direction(stale_tool, released, monkeypatch, capsys):
    """钉 0.1.0 的人：0.1.1 才退役的值对他仍是当前值，不许判红。"""
    monkeypatch.chdir(released)
    assert build_tool_main(released) == 0
    (released / "docs").mkdir(exist_ok=True)
    (released / "docs" / "NOTE.md").write_text("旧值 `%s`\n" % V1, encoding="utf-8")
    _git(["add", "-A"], released)
    code = stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.0",
                            "--root", str(released)])
    assert code == 0
    assert "retired=0" in capsys.readouterr().out
    # 反过来钉 0.1.1 就必须红——两个方向都测，避免把比较写反了还自洽
    assert stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.1",
                            "--root", str(released)]) == 1


def test_allow_suppresses_with_reason(stale_tool, released, monkeypatch, capsys):
    """故意保留旧值的地方可以豁免，但要说清几处、且提示失效条目。"""
    monkeypatch.chdir(released)
    assert build_tool_main(released) == 0
    (released / "docs").mkdir(exist_ok=True)
    (released / "docs" / "VERSIONS.md").write_text("v0.1.0: `%s`\n" % V1, encoding="utf-8")
    _git(["add", "-A"], released)  # 扫描只认 git 跟踪的文件
    (released / "retired-allow.json").write_text(json.dumps({
        "schema": "conformance-kit/retired-allow/1",
        "allow": [{"path": "docs/VERSIONS.md", "core_sha256": V1, "why": "版本对照表"},
                  {"path": "docs/GONE.md", "core_sha256": V2, "why": "文件已经删了"}],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    code = stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.1",
                            "--allow", "retired-allow.json", "--root", str(released)])
    out = capsys.readouterr().out
    assert code == 0
    assert "豁免了 1 处" in out, "豁免必须被说出来，不能悄悄变绿"
    assert "已不再命中" in out, "失效的豁免要提示可以删掉"


def test_post_commit_still_visible(stale_tool, tmp_path, monkeypatch, capsys):
    """回归：升级**已经提交**之后，必须还看得见旧值。

    曾经只看 `HEAD:<锁>`，于是升级一提交就瞎了（HEAD 的锁成了新锁）。
    这条用例把它钉住：锁改完、提交完，文档里的旧值仍然要被点名。
    """
    monkeypatch.chdir(tmp_path)
    _git(["init", "-q"], tmp_path)
    _git(["config", "user.email", "t@example.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    (tmp_path / "docs").mkdir()

    def lock(core):
        return json.dumps({
            "schema": "conformance-kit/lock/1",
            "pin": {"repo": "x/y", "commit": "c" * 40, "version": "0.1.1"},
            "entries": [{"kit": "gxp", "input": "d.json", "receipt": "r.json",
                         "core_sha256": core}],
        }, ensure_ascii=False, indent=2) + "\n"

    (tmp_path / "conformance.lock.json").write_text(lock(V1), encoding="utf-8")
    (tmp_path / "docs" / "A.md").write_text("旧值 `%s`\n" % V1, encoding="utf-8")
    _git(["add", "-A"], tmp_path)
    _git(["commit", "-q", "-m", "0.1.0"], tmp_path)

    # 升级：锁改新值并提交，文档故意不改
    (tmp_path / "conformance.lock.json").write_text(lock(V2), encoding="utf-8")
    _git(["add", "-A"], tmp_path)
    _git(["commit", "-q", "-m", "0.1.1"], tmp_path)

    code = stale_tool.main(["--lock", "conformance.lock.json", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1, "升级提交之后仍然要看见，否则这台设备只有一半时间有眼睛"
    assert "docs/A.md:1" in out


def build_tool_main(repo):
    mod = _load_tool("build_retired")
    return mod.main(["--root", str(repo), "--quiet"])


def _allow_doc(entries):
    return json.dumps({"schema": "conformance-kit/retired-allow/1", "allow": entries},
                      ensure_ascii=False, indent=2)


def test_dangling_allow_fails_under_strict(stale_tool, released, monkeypatch, capsys):
    """豁免表里"已经不再命中"的条目不是无事可做，是这张表已经和仓里脱钩了。

    它在 `--strict` 下必须红——否则豁免就变成永久占位：旧值早改成新值了，条目还在，
    谁也不会去删；而下一次真正的豁免就混在这堆死条目里，没人看得出。
    """
    monkeypatch.chdir(released)
    assert build_tool_main(released) == 0
    (released / "docs").mkdir(exist_ok=True)
    (released / "docs" / "VERSIONS.md").write_text("v0.1.0: `%s`\n" % V1, encoding="utf-8")
    _git(["add", "-A"], released)
    (released / "retired-allow.json").write_text(_allow_doc([
        {"path": "docs/VERSIONS.md", "core_sha256": V1, "why": "版本对照表"},
        {"path": "docs/GONE.md", "core_sha256": V1, "why": "这个文件早就删了"},
    ]), encoding="utf-8")

    code = stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.1",
                            "--allow", "retired-allow.json", "--root", str(released),
                            "--strict"])
    captured = capsys.readouterr()
    assert code == 1, "失效豁免在 --strict 下必须红"
    assert "失效豁免" in captured.err and "docs/GONE.md" in captured.err
    assert "这个文件早就删了" in captured.err, "要把它自己写的理由带出来，方便判断该删还是该改"
    assert "豁免了 1 处" in captured.out, "有用的那条仍要说清"


def test_dead_allow_table_is_reported_even_when_nothing_is_suppressed(
        stale_tool, released, monkeypatch, capsys):
    """上一版只在"发生过豁免"时才提一句：整张表全死时反而一声不响。现在必须说话。"""
    monkeypatch.chdir(released)
    assert build_tool_main(released) == 0
    (released / "retired-allow.json").write_text(_allow_doc([
        {"path": "docs/GONE.md", "core_sha256": V1, "why": "全死了"},
    ]), encoding="utf-8")

    code = stale_tool.main(["--retired", "retired.json", "--pin-version", "0.1.1",
                            "--allow", "retired-allow.json", "--root", str(released)])
    captured = capsys.readouterr()
    assert code == 0, "不加 --strict 时不改退出码，但话必须说"
    assert "失效豁免" in captured.err
    assert "已不再命中" in captured.out
