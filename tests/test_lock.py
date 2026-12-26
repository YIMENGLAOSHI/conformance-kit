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
