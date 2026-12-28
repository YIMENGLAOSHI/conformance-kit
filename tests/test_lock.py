# -*- coding: utf-8 -*-
"""消费方锁校验（tools/verify_lock.py）的回归用例。

两件事必须为真：**模板本身是通的**（否则教人抄一个坏东西），
以及**任何一种"悄悄变了"都会被抓住**（改锁、改回执、换输入、没提交回执）。
"""

from __future__ import annotations

import importlib.util
import json
import os

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_LOCK = os.path.join(REPO_ROOT, "examples", "consumer-template", "conformance.lock.json")


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "verify_lock", os.path.join(REPO_ROOT, "tools", "verify_lock.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def tool():
    return _load_tool()


@pytest.fixture()
def lock_doc():
    with open(TEMPLATE_LOCK, encoding="utf-8") as fh:
        return json.load(fh)


def test_template_entries_are_all_green(tool, lock_doc, monkeypatch, tmp_path):
    """仓里发出去的模板必须当真能过：回执自洽 + 重跑一致。"""
    monkeypatch.chdir(REPO_ROOT)
    entries = lock_doc["entries"]
    assert entries, "模板不能是空表"
    for entry in entries:
        status, notes = tool.check_entry(entry, rerun=True, tmpdir=str(tmp_path))
        assert status == tool.PASS, (entry.get("kit"), notes)


def test_changed_lock_value_fails(tool, lock_doc, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    entry = json.loads(json.dumps(lock_doc["entries"][0]))
    entry["core_sha256"] = "0" * 64
    status, notes = tool.check_entry(entry, rerun=False, tmpdir=".")
    assert status == tool.FAIL
    assert any("≠ 锁里登记" in n for n in notes)


def test_tampered_receipt_fails_even_with_right_lock(tool, lock_doc, monkeypatch, tmp_path):
    """手改回执：自报值和重算值对不上，必须在"自洽"这一步就红。"""
    monkeypatch.chdir(REPO_ROOT)
    entry = json.loads(json.dumps(lock_doc["entries"][0]))
    with open(os.path.join(REPO_ROOT, entry["receipt"]), encoding="utf-8") as fh:
        doc = json.load(fh)
    doc["core"]["summary"]["pass"] = doc["core"]["summary"].get("pass", 0) + 1
    target = tmp_path / "tampered.json"
    target.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    entry["receipt"] = str(target)
    status, notes = tool.check_entry(entry, rerun=False, tmpdir=".")
    assert status == tool.FAIL
    assert any("被改过" in n for n in notes)


def test_missing_receipt_fails(tool, lock_doc, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    entry = json.loads(json.dumps(lock_doc["entries"][0]))
    entry["receipt"] = "does/not/exist.receipt.json"
    status, notes = tool.check_entry(entry, rerun=False, tmpdir=".")
    assert status == tool.FAIL
    assert any("文件不在" in n for n in notes)


def test_rerun_catches_changed_input(tool, lock_doc, monkeypatch, tmp_path):
    """回执文件没动、锁没动，但输入换了：只有重跑才发现。"""
    monkeypatch.chdir(REPO_ROOT)
    entry = json.loads(json.dumps(lock_doc["entries"][0]))
    entry.pop("receipt", None)  # 只看重跑这一侧
    entry["input"] = "kits/midi-musicxml/samples/team_score_bian.mid"  # 换成另一个样例
    status, notes = tool.check_entry(entry, rerun=True, tmpdir=str(tmp_path))
    assert status == tool.FAIL
    assert any("重跑得到" in n for n in notes)


def test_no_receipt_and_no_rerun_is_not_verified(tool, lock_doc, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    entry = json.loads(json.dumps(lock_doc["entries"][0]))
    entry.pop("receipt", None)
    status, notes = tool.check_entry(entry, rerun=False, tmpdir=".")
    assert status == tool.NOT_VERIFIED
    assert any("无从核对" in n for n in notes)


def test_incomplete_entry_fails(tool):
    status, notes = tool.check_entry({"kit": "x", "core_sha256": "short"}, rerun=False, tmpdir=".")
    assert status == tool.FAIL
    assert any("登记不完整" in n for n in notes)


def test_lock_schema_is_declared(lock_doc):
    assert lock_doc["schema"] == "conformance-kit/lock/1"
    pin = lock_doc["pin"]
    assert len(pin["commit"]) == 40, "pin 必须是完整 sha（tag 会移动）"
    assert pin["version"], "要写明 pin 的版本，版本参与哈希"


def test_check_pin_rejects_running_another_commit(tool, monkeypatch):
    """--rerun 只证明"这套代码能算出锁里的值"；跑错提交必须被单独抓出来。"""
    monkeypatch.setattr(tool, "_running_head", lambda: "b" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: True)
    status, notes = tool.check_pin({"commit": "a" * 40})
    assert status == tool.FAIL
    assert any("不能说明跑的就是钉住的提交" in n for n in notes)


def test_check_pin_passes_on_the_pinned_commit(tool, monkeypatch):
    monkeypatch.setattr(tool, "_running_head", lambda: "a" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: True)
    status, notes = tool.check_pin({"commit": "a" * 40})
    assert status == tool.PASS, notes


def test_check_pin_rejects_short_sha(tool, monkeypatch):
    """短 sha 比字符串会得到"两个一样的串不相等"——那种话没人能照着排查。"""
    monkeypatch.setattr(tool, "_running_head", lambda: "a" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: True)
    status, notes = tool.check_pin({"commit": "a" * 12})
    assert status == tool.FAIL
    assert any("40 位完整 sha" in n for n in notes), notes
    assert any("标签会被移动" in n for n in notes), notes


def test_check_pin_rejects_tag_name(tool, monkeypatch):
    monkeypatch.setattr(tool, "_running_head", lambda: "a" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: True)
    status, notes = tool.check_pin({"commit": "v0.1.1", "version": "0.1.1"})
    assert status == tool.FAIL
    assert any("40 位完整 sha" in n for n in notes), notes


def test_check_pin_rejects_commit_that_no_longer_exists(tool, monkeypatch):
    """force-push 掉之后，"钉版"就是一句空话——要说的正是这个，而不是"你 clone 错了"。"""
    monkeypatch.setattr(tool, "_running_head", lambda: "a" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: False)
    status, notes = tool.check_pin({"commit": "c" * 40})
    assert status == tool.FAIL
    assert any("不存在" in n for n in notes), notes
    assert any("force-push" in n for n in notes), notes


def test_check_pin_rejects_version_that_contradicts_pinned_code(tool, monkeypatch):
    """锁里自称的版本也是断言：它进 core 哈希，对不上就是锁写错了（曾经只是一句提示）。"""
    import conformance

    monkeypatch.setattr(tool, "_running_head", lambda: "a" * 40)
    monkeypatch.setattr(tool, "_commit_exists", lambda commit, root=None: True)
    status, notes = tool.check_pin({"commit": "a" * 40, "version": "9.9.9"})
    assert status == tool.FAIL
    assert any("锁里写 version=9.9.9" in n for n in notes), notes
    assert any(conformance.__version__ in n for n in notes), notes


def test_version_mismatch_without_check_pin_is_only_a_hint(tool, monkeypatch, tmp_path, capsys):
    """没加 --check-pin 时工具并没被要求判 pin：那时只提示、不改退出码。"""
    lock = tmp_path / "conformance.lock.json"
    lock.write_text(
        json.dumps({
            "schema": "conformance-kit/lock/1",
            "pin": {"repo": "x/y", "commit": "a" * 40, "version": "9.9.9"},
            "entries": [],
        }),
        encoding="utf-8",
    )
    code = tool.main(["--lock", str(lock), "--quiet"])
    assert code == 0
    assert "锁里是 9.9.9" in capsys.readouterr().out


def test_check_pin_without_git_is_not_verified(tool, monkeypatch):
    monkeypatch.setattr(tool, "_running_head", lambda: None)
    status, _notes = tool.check_pin({"commit": "a" * 40})
    assert status == tool.NOT_VERIFIED, "取不到提交就说取不到，不要假装核过"


def test_reexec_keeps_kit_root_argument(tool, monkeypatch, tmp_path):
    """换代码重跑时，``--kit-root`` 必须原样传下去。

    曾经这里把 ``--kit-root`` 删掉再交给子进程，子进程于是用回本仓代码、
    静默算错了版本——"用钉住的提交去重算"这件事当场失效，输出还照样是绿的。
    """
    captured = {}

    def fake_call(cmd, env=None):
        captured["cmd"] = cmd
        captured["env"] = env
        return 0

    monkeypatch.setattr(tool.subprocess, "call", fake_call)
    kit_root = str(tmp_path)
    argv = ["--lock", "conformance.lock.json", "--kit-root", kit_root, "--rerun", "--check-pin"]
    assert tool._reexec_with_kit_root(kit_root, argv) == 0
    assert "--kit-root" in captured["cmd"] and kit_root in captured["cmd"], captured["cmd"]
    assert captured["env"][tool._REEXEC_ENV] == kit_root
    assert kit_root in captured["env"]["PYTHONPATH"]


# ---- 模板锁的 pin 本身是不是"一个真发布过的版本" ----

RELEASES = os.path.join(REPO_ROOT, "releases.json")


def _published_commit(version):
    """``v<version>`` 在 ``releases.json`` 里登记的提交；没这个标签就给 ``None``。"""
    with open(RELEASES, encoding="utf-8") as fh:
        doc = json.load(fh)
    for rel in doc.get("releases", []):
        if rel.get("tag") == "v" + version:
            return rel.get("commit")
    return None


def _check_template_pin(lock_doc, published, version):
    """模板锁的 pin 必须指向"当前版本对应的那个已发布提交"。返回错误列表。

    为什么要单独核：本仓 CI 跑的是
    ``verify_lock --lock <模板锁> --rerun``——它证明"这套代码能算出锁里的值"，
    但**不碰 pin**（``--check-pin`` 在 CI 里用不了：检出在 HEAD，而 pin 指向某个发布提交，
    两者本就不该相等）。于是模板的 ``pin.commit`` 从来没人核：手滑粘错一串、或者发新版
    忘了重新生成锁，六道闸门都是绿的，直到下游拿着这串去 checkout 才炸，报的还是
    "提交不存在／被 force-push 掉了"——方向指错了。

    ``releases.json`` 已经把"标签 → 提交"登记成可核的断言（``verify_releases --check``
    守着远端），所以这里不需要网络也不需要标签，比较两个字符串就够。
    """
    errors = []
    pin = lock_doc.get("pin", {})
    stated = pin.get("version")
    if stated != version:
        errors.append(
            "模板锁钉的是 %s，而这份代码是 %s：模板要教人钉当前版本，钉旧版等于教人抄一个过期的例子"
            % (stated, version)
        )
    if published is None:
        errors.append("releases.json 里没有标签 v%s：模板钉了一个没发布过的版本" % stated)
    elif pin.get("commit") != published:
        errors.append(
            "pin.commit=%s 与 releases.json 里 v%s 登记的 %s 不一致（粘错了，或者发版后忘了重新生成锁）"
            % (pin.get("commit"), stated, published)
        )
    return errors


def test_template_pin_is_a_published_commit(lock_doc):
    """随模板发出去的锁，pin 必须等于当前版本在 releases.json 里的提交。"""
    import conformance

    errs = _check_template_pin(lock_doc, _published_commit(lock_doc["pin"]["version"]),
                               conformance.__version__)
    assert errs == [], "\n".join(errs)


def test_template_pin_checker_catches_wrong_commit(lock_doc):
    """负对照：pin 换成另一串（哪怕也是 40 位），检查器要报。"""
    import conformance

    doc = json.loads(json.dumps(lock_doc))
    doc["pin"]["commit"] = "0" * 40
    errs = _check_template_pin(doc, _published_commit(doc["pin"]["version"]), conformance.__version__)
    assert any("不一致" in e for e in errs), errs


def test_template_pin_checker_catches_unreleased_version(lock_doc):
    """负对照：钉一个没有对应标签的版本号，要报"没发布过"。"""
    import conformance

    doc = json.loads(json.dumps(lock_doc))
    doc["pin"]["version"] = "9.9.9"
    errs = _check_template_pin(doc, _published_commit("9.9.9"), conformance.__version__)
    assert any("没发布过" in e for e in errs), errs


def test_check_pin_entry_is_counted_in_summary(tool, monkeypatch, tmp_path, capsys):
    """--check-pin 要计入总数与退出码，不能只打印一行了事。"""
    lock = tmp_path / "conformance.lock.json"
    lock.write_text(
        json.dumps(
            {
                "schema": "conformance-kit/lock/1",
                "pin": {"repo": "x/y", "commit": "a" * 40, "version": "0.1.1"},
                "entries": [],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(tool, "_running_head", lambda: "b" * 40)
    code = tool.main(["--lock", str(lock), "--check-pin", "--quiet"])
    out = capsys.readouterr().out
    assert code == 1, "pin 对不上必须让退出码非零"
    assert "entries=1" in out and "fail=1" in out
