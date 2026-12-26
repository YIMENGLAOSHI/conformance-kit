#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核一份 ``conformance.lock.json``：你钉住的版本，产出的回执还是不是那串哈希。

这是给**消费方**用的，不是给本仓自检用的。本仓的样例复算由 ``tools/verify_samples.py`` 负责
（它比的是仓内 `kits/*/expected/`）；这里解决的是另一半问题：

> 我在自己的仓里钉了 kit 的某个提交、跑了几个输入、把回执提交进仓。
> 半年后有人改了输入、升了 kit、或者手改过回执——**怎么在 CI 里发现？**

答案是把"我记住的那串 `core_sha256`"写成锁文件，每次 CI 都核两件事：

1. **回执自洽**：回执文件里重算出来的 core 必须等于它自己写的 `core_sha256`（防止手改）；
2. **与锁一致**：重算值必须等于锁里登记的值（防止换了输入/升了版本还不自知）。

加 ``--rerun`` 再往下走一层：直接用锁里的 ``kit`` 与 ``input`` **重跑一遍**，把新算出的 core
与锁里的值比。这样核的是"能不能复算出来"，而不只是"文件没被改"。

退出码：0 全部一致；1 存在不一致；2 用法或 I/O 错误；3 仅 ``--strict`` 且存在 ``NOT_VERIFIED``。

用法::

    python tools/verify_lock.py --lock conformance.lock.json
    python tools/verify_lock.py --lock conformance.lock.json --rerun
    python tools/verify_lock.py --lock conformance.lock.json --rerun --strict
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from conformance import receipt as receipt_mod  # noqa: E402

SCHEMA = "conformance-kit/lock/1"
PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

FIXED_GENERATED_AT = "1970-01-01T00:00:00Z"


def _load(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _check_receipt_file(path: str, want_core: str) -> Tuple[str, List[str]]:
    """回执文件必须自洽，且等于锁里登记的值。"""
    notes: List[str] = []
    if not os.path.isfile(path):
        return FAIL, ["锁里写了回执 %s，但文件不在（要么没提交，要么路径写错）" % path]
    try:
        with open(path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except (ValueError, UnicodeDecodeError) as exc:
        return FAIL, ["%s 不是可解析的 JSON：%s" % (path, exc)]

    core = doc.get("core")
    if not isinstance(core, dict):
        return FAIL, ["%s 缺 core 字段" % path]
    recomputed = receipt_mod.sha_obj(core)
    declared = doc.get("core_sha256")
    if declared and declared != recomputed:
        return FAIL, [
            "%s 自报 core_sha256=%s，重算=%s（回执被改过）"
            % (path, str(declared)[:16], recomputed[:16])
        ]
    if recomputed != want_core:
        return FAIL, [
            "%s core_sha256=%s ≠ 锁里登记 %s" % (path, recomputed[:16], str(want_core)[:16])
        ]
    notes.append("%s core_sha256=%s（与锁一致）" % (os.path.basename(path), recomputed[:16]))
    return PASS, notes


def _rerun(entry: Dict[str, Any], tmpdir: str) -> Tuple[str, List[str], Optional[str]]:
    """用锁里的 kit 与 input 重跑一遍，返回 (状态, 说明, 新算出的 core)。"""
    from conformance import run as run_mod

    kit = entry.get("kit", "")
    rel_input = entry.get("input", "")
    if not kit or not rel_input:
        return FAIL, ["--rerun 需要 kit 与 input（当前 kit=%r input=%r）" % (kit, rel_input)], None
    if not os.path.isfile(rel_input):
        return FAIL, ["锁里写的输入不存在：%s" % rel_input], None

    rel_receipt = entry.get("receipt") or "receipt.json"
    command = "python -m conformance.run --kit %s --input %s --receipt %s" % (
        kit, rel_input, rel_receipt
    )
    out_path = os.path.join(tmpdir, "rerun.json")
    try:
        receipt, _code = run_mod.run_kit(
            kit,
            rel_input,
            out_path,
            generated_at=FIXED_GENERATED_AT,
            command=command,
            cwd=".",
            quiet=True,
        )
    except Exception as exc:  # noqa: BLE001 —— 消费方的输入千奇百怪，这里要给出原因而不是崩
        return FAIL, ["重跑失败：%s: %s" % (type(exc).__name__, exc)], None

    got = receipt.get("core_sha256") or receipt_mod.sha_obj(receipt.get("core", {}))
    want = entry.get("core_sha256", "")
    if got != want:
        return FAIL, [
            "重跑得到 core_sha256=%s，锁里登记 %s" % (got[:16], str(want)[:16]),
            "输入或 kit 版本变了——要么更新锁，要么查清是谁动了输入",
        ], got
    return PASS, ["重跑 core_sha256=%s（与锁一致）" % got[:16]], got


def check_entry(entry: Dict[str, Any], rerun: bool, tmpdir: str) -> Tuple[str, List[str]]:
    status = PASS
    notes: List[str] = []
    want = entry.get("core_sha256", "")
    if not want or len(want) != 64:
        return FAIL, ["登记不完整：core_sha256=%r" % (want,)]

    receipt = entry.get("receipt")
    if receipt:
        sub, sub_notes = _check_receipt_file(receipt, want)
        notes.extend(sub_notes)
        if sub == FAIL:
            status = FAIL
        elif sub == NOT_VERIFIED and status == PASS:
            status = NOT_VERIFIED
    else:
        notes.append("没有登记回执文件，只核重跑结果（--rerun 时才有意义）")
        if not rerun:
            return NOT_VERIFIED, notes + ["既没有回执文件也没有 --rerun，无从核对"]

    if rerun:
        sub, sub_notes, _got = _rerun(entry, tmpdir)
        notes.extend(sub_notes)
        if sub == FAIL:
            status = FAIL
        elif sub == NOT_VERIFIED and status == PASS:
            status = NOT_VERIFIED

    return status, notes


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="核 conformance.lock.json（消费方的钉版门禁）")
    parser.add_argument("--lock", default=os.path.join(REPO_ROOT, "conformance.lock.json"),
                        help="锁文件（JSON）")
    parser.add_argument("--rerun", action="store_true", help="用锁里的 kit/input 重跑一遍再比")
    parser.add_argument("--strict", action="store_true", help="NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.lock):
        print("[lock] 找不到锁文件：%s" % args.lock, file=sys.stderr)
        return 2
    try:
        doc = _load(args.lock)
    except (ValueError, UnicodeDecodeError) as exc:
        print("[lock] 锁文件不是合法 JSON：%s" % exc, file=sys.stderr)
        return 2
    if doc.get("schema") != SCHEMA:
        print("[lock] schema 不符：%r" % doc.get("schema"), file=sys.stderr)
        return 2

    pin = doc.get("pin") or {}
    entries = doc.get("entries") or []
    counts = {PASS: 0, FAIL: 0, NOT_VERIFIED: 0}

    if not args.quiet and pin:
        print("[pin] %s @ %s（%s）" % (
            pin.get("repo", "?"), str(pin.get("commit", ""))[:12], pin.get("version", "?")))

    # 运行时版本与锁里的版本不一致时给出提示：这不是错，但哈希一定会不同。
    hint = ""
    if pin.get("version"):
        import conformance as pkg

        if pkg.__version__ != pin["version"]:
            hint = "（注意：当前运行的是 %s，锁里是 %s；core 含版本字段，哈希必然不同）" % (
                pkg.__version__, pin["version"])

    with tempfile.TemporaryDirectory() as tmpdir:
        for entry in entries:
            status, notes = check_entry(entry, args.rerun, tmpdir)
            counts[status] += 1
            if not args.quiet:
                label = entry.get("kit", "?")
                if entry.get("input"):
                    label += " / " + entry["input"]
                print("[%s] %s" % (status, label))
                for note in notes:
                    print("      - %s" % note)

    print(
        "[lock] entries=%d pass=%d fail=%d not_verified=%d%s"
        % (len(entries), counts[PASS], counts[FAIL], counts[NOT_VERIFIED], hint)
    )
    if counts[FAIL]:
        return 1
    if args.strict and counts[NOT_VERIFIED]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
