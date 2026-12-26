# -*- coding: utf-8 -*-
"""锁生成器（tools/init_lock.py）的回归用例。

重点不是"能生成"，而是"**不让人无意中改掉证据**"：
输入变了、又没给 --force，就必须拒绝写入并把旧值→新值摆出来。
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = "a" * 40


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO_ROOT, "tools", filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def tool():
    return _load("init_lock", "init_lock.py")


@pytest.fixture()
def verifier():
    return _load("verify_lock", "verify_lock.py")


@pytest.fixture()
def workspace(tmp_path, monkeypatch):
    """一个"假消费方"目录：data/ 下放两份 kit 自带样例的副本。"""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    shutil.copy(
        os.path.join(REPO_ROOT, "kits", "midi-musicxml", "samples", "minimal_ok.musicxml"),
        tmp_path / "data" / "music.xml",
    )
    shutil.copy(
        os.path.join(REPO_ROOT, "kits", "gxp-data-integrity", "samples", "card_ok.json"),
        tmp_path / "data" / "card.json",
    )
    return tmp_path


def _init(tool, *entries, force=False):
    argv = []
    for spec in entries:
        argv += ["--entry", spec]
    argv += ["--pin-commit", PIN, "--pin-version", "0.1.1", "--quiet"]
    if force:
        argv.append("--force")
    return tool.main(argv)


def test_init_writes_lock_that_verifies(tool, verifier, workspace, capsys):
    code = _init(tool, "midi-musicxml=data/music.xml")
    assert code == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        doc = json.load(fh)
    assert doc["schema"] == "conformance-kit/lock/1"
    assert doc["pin"]["commit"] == PIN
    entry = doc["entries"][0]
    assert entry["kit"] == "midi-musicxml"
    assert entry["input"] == "data/music.xml"
    assert len(entry["core_sha256"]) == 64
    assert os.path.isfile(entry["receipt"]), "回执应当被写到锁里记的位置"

    status, notes = verifier.check_entry(entry, rerun=True, tmpdir=str(workspace))
    assert status == verifier.PASS, notes


def test_init_is_idempotent(tool, workspace):
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    before = open("conformance.lock.json", "rb").read()
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    after = open("conformance.lock.json", "rb").read()
    assert before == after, "值没变就不该重写文件"


def test_changed_input_without_force_refuses(tool, workspace, capsys):
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    before = open("conformance.lock.json", "rb").read()
    with open("data/music.xml", "ab") as fh:
        fh.write(b"\n<!-- changed -->\n")
    code = _init(tool, "midi-musicxml=data/music.xml")
    out = capsys.readouterr().out
    assert code == 1, "输入变了却没给 --force，必须拒绝"
    assert "→" in out, "要把旧值→新值摆出来，不能只说'不一致'"
    assert open("conformance.lock.json", "rb").read() == before, "被拒绝时锁文件一个字节都不能动"


def test_force_updates_and_stays_verifiable(tool, verifier, workspace):
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        old_core = json.load(fh)["entries"][0]["core_sha256"]
    with open("data/music.xml", "ab") as fh:
        fh.write(b"\n<!-- changed -->\n")
    assert _init(tool, "midi-musicxml=data/music.xml", force=True) == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        entry = json.load(fh)["entries"][0]
    assert entry["core_sha256"] != old_core
    status, notes = verifier.check_entry(entry, rerun=True, tmpdir=str(workspace))
    assert status == verifier.PASS, notes


def test_absolute_input_is_rejected(tool, workspace):
    absolute = str(workspace / "data" / "music.xml")
    argv = ["--entry", "midi-musicxml=%s" % absolute, "--pin-commit", PIN, "--pin-version", "0.1.1"]
    assert tool.main(argv) == 2


def test_missing_input_is_rejected(tool, workspace):
    argv = ["--entry", "midi-musicxml=data/nope.xml", "--pin-commit", PIN, "--pin-version", "0.1.1"]
    assert tool.main(argv) == 2


def test_short_pin_commit_is_rejected(tool, workspace):
    argv = ["--entry", "midi-musicxml=data/music.xml", "--pin-commit", "abc", "--pin-version", "0.1.1"]
    assert tool.main(argv) == 2


def test_unmentioned_entries_are_kept(tool, workspace):
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    assert _init(tool, "gxp-data-integrity=data/card.json") == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        kits = sorted(e["kit"] for e in json.load(fh)["entries"])
    assert kits == ["gxp-data-integrity", "midi-musicxml"], "一次只跑一个 kit 时，别的条目不能被抹掉"


def test_receipt_pattern_is_honored(tool, verifier, workspace):
    """真实消费方的回执命名各异（drug-line 用 <stem>.receipt.json），模板不能硬编码一种。"""
    argv = [
        "--entry", "midi-musicxml=data/music.xml",
        "--receipt-pattern", "{stem}.receipt.json",
        "--pin-commit", PIN, "--pin-version", "0.1.1", "--quiet",
    ]
    assert tool.main(argv) == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        entry = json.load(fh)["entries"][0]
    assert entry["receipt"] == "compliance/receipts/music.receipt.json"
    assert os.path.isfile(entry["receipt"])
    status, notes = verifier.check_entry(entry, rerun=True, tmpdir=str(workspace))
    assert status == verifier.PASS, notes


def test_default_receipt_name_is_unchanged(tool, workspace):
    """默认命名是已发出去的模板的一部分，不该被 --receipt-pattern 的行为改动。"""
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        receipt = json.load(fh)["entries"][0]["receipt"]
    assert receipt == "compliance/receipts/midi-musicxml-music.json"


def test_existing_receipt_bytes_are_kept(tool, workspace):
    """消费方的回执已经提交在库里；跑一次不该因为 generated_at 变了就弄脏工作树。"""
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    with open("conformance.lock.json", encoding="utf-8") as fh:
        receipt = json.load(fh)["entries"][0]["receipt"]
    with open(receipt, encoding="utf-8") as fh:
        doc = json.load(fh)
    assert "generated_at" in doc, "回执里应当有 generated_at 字段（它在 core 之外，不影响哈希）"
    doc["generated_at"] = "2020-01-01T00:00:00Z"  # 模拟"上次提交时的时间戳"
    with open(receipt, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(receipt, "rb") as fh:
        patched = fh.read()

    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    with open(receipt, "rb") as fh:
        assert fh.read() == patched, "core 没变就不该重写已提交的回执"


def test_refusal_keeps_receipts_untouched(tool, workspace):
    """被拒绝时工作树一个字节都不能动——包括回执。"""
    assert _init(tool, "midi-musicxml=data/music.xml") == 0
    receipt = json.load(open("conformance.lock.json", encoding="utf-8"))["entries"][0]["receipt"]
    before = open(receipt, "rb").read()
    with open("data/music.xml", "ab") as fh:
        fh.write(b"\n<!-- changed -->\n")
    assert _init(tool, "midi-musicxml=data/music.xml") == 1
    assert open(receipt, "rb").read() == before, "拒绝写入时连回执都不能动"
