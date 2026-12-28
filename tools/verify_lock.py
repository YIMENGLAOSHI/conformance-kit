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

加 ``--check-pin`` 核第三件事：**跑的是不是钉的那个提交**。``--rerun`` 只能证明"这套代码能算出
锁里的值"；如果 CI 里 clone 的提交和锁里写的不一样、而两者行为恰好一致，``--rerun`` 仍会绿。
这一步判三条，因为它们是三种不同的错：`pin.commit` 必须是 40 位完整 sha（短 sha 与标签钉不住
东西）、那个提交必须**还在**（force-push 之后"钉版"就是一句空话）、锁里自称的 `version` 必须
等于钉住那份代码的版本（版本号进 core 哈希，对不上就是锁写错了）。
消费方 CI 应当同时给 ``--rerun`` 与 ``--check-pin``；在 kit 仓内自验模板时不要加 ``--check-pin``
（HEAD 已经往前走，模板钉的是历史提交）。

退出码：0 全部一致；1 存在不一致；2 用法或 I/O 错误；3 仅 ``--strict`` 且存在 ``NOT_VERIFIED``。

用法::

    python tools/verify_lock.py --lock conformance.lock.json
    python tools/verify_lock.py --lock conformance.lock.json --rerun
    python tools/verify_lock.py --lock conformance.lock.json --rerun --strict
    python tools/verify_lock.py --lock conformance.lock.json --rerun --strict --check-pin
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# ``--kit-root`` 会把它改掉：本仓的 cross-repo 作业要用"消费方钉的那个提交"去重算，
# 而不是用自己 HEAD 的代码（否则核的就不是人家钉的东西）。
KIT_ROOT = REPO_ROOT

# 输出是中文；Windows 控制台代码页下打中文会 UnicodeEncodeError（同一处根因修过多次）。
#
# 这里**故意不 import conformance**，只地把流改成 utf-8。原因不是怕重复代码，是怕导入时序：
# `--kit-root` 要等到 main() 里解析参数才知道指向哪份代码，而模块级 `from conformance...`
# 会在那一刻之前就把**本文件所在仓**的 conformance 塞进 sys.modules；之后无论怎么往
# sys.path 前面插 kit_root，拿到的都还是原来那份。于是"用钉住的版本重算"会静默变成
# "用我手边的版本重算"，core 全不同——方向随缘：可能是缺德的假红，也可能是更糟的假绿。
# `tests/test_kit_root_isolation.py` 盯的就是这条：导入本模块不得加载任何 conformance 包。
def _harden_streams() -> None:
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


_harden_streams()
_REEXEC_ENV = "VERIFY_LOCK_KIT_ROOT"

SCHEMA = "conformance-kit/lock/1"
PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

FIXED_GENERATED_AT = "1970-01-01T00:00:00Z"


def _load(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _receipt_mod():
    """懒导入：``--kit-root`` 生效之后再解析，才能保证用的是被钉版本的规范化实现。"""
    from conformance import receipt as mod

    return mod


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
    recomputed = _receipt_mod().sha_obj(core)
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

    got = receipt.get("core_sha256") or _receipt_mod().sha_obj(receipt.get("core", {}))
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


def _running_head(root: Optional[str] = None) -> Optional[str]:
    """当前这套 kit 代码的提交 sha；不是 git 检出（比如 pip 装的）就返回 None。"""
    try:
        proc = subprocess.run(
            ["git", "-C", root or KIT_ROOT, "rev-parse", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", "replace").strip() or None


def _commit_exists(commit: str, root: Optional[str] = None) -> bool:
    """钉住的那个提交，在这份检出里还在不在。

    force-push、删分支、写错一位都会让"钉版"变成一句空话；这时如果只比字符串，
    报出来的会是"当前检出 A，锁里钉 B"——读起来像"你 clone 错了"，真相是"那个提交没了"。
    """
    try:
        proc = subprocess.run(
            ["git", "-C", root or KIT_ROOT, "cat-file", "-e", commit + "^{commit}"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


PIN_SHA = re.compile(r"^[0-9a-f]{40}$")


def check_pin(pin: Dict[str, Any]) -> Tuple[str, List[str]]:
    """钉的是哪个提交，跑的就必须是哪个提交。

    ``--rerun`` 只证明"这套代码能算出锁里的值"；如果 CI 里 clone 的提交和锁里写的不一样，
    但两者行为恰好一致，``--rerun`` 仍会绿——那这条门禁就漏了"跑错版本"这一种。

    ``--check-pin`` 判三件事，都要判，因为它们是三种不同的错：
    1. 锁里写的**是**一个提交（40 位完整 sha）——短 sha 比字符串会得到"两个一样的串不相等"
       这种自相矛盾的话，标签还会被移动，等于没钉；
    2. 这个提交**还在**（force-push 掉之后"钉版"就是空话）；
    3. 当前跑的**就是**它，且锁里自称的版本对得上钉住的代码。
    """
    want = str((pin or {}).get("commit", ""))
    if not want:
        return FAIL, ["锁里没有 pin.commit"]
    if not PIN_SHA.match(want):
        return FAIL, [
            "pin.commit 必须是 40 位完整 sha，现在是 %r（%d 个字符）" % (want, len(want)),
            "短 sha 与标签名都钉不住东西：标签会被移动，短 sha 没法证明'就是它'",
        ]

    running = _running_head()
    if running is None:
        return NOT_VERIFIED, ["取不到当前 kit 的提交（非 git 检出），无法证明跑的是钉的那个版本"]
    if not _commit_exists(want):
        return FAIL, [
            "锁里钉的提交 %s 在这份 kit 检出里不存在" % want[:12],
            "要么 sha 写错了，要么那个提交已经被 force-push/删除；"
            "浅克隆也可能是没 fetch 到——先把钉住的提交取下来再核",
        ]
    if running != want:
        return FAIL, [
            "当前 kit 检出 %s，锁里钉 %s" % (running[:12], want[:12]),
            "core 一致只能说明行为一致，不能说明跑的就是钉住的提交",
        ]

    notes = ["kit 检出 %s（与锁一致）" % running[:12]]
    declared = (pin or {}).get("version")
    if declared:
        import conformance as pkg  # --kit-root 生效后导入的就是钉住那份代码

        if pkg.__version__ != declared:
            return FAIL, notes + [
                "锁里写 version=%s，钉住的这份代码是 %s" % (declared, pkg.__version__),
                "版本号是锁自己写下的断言（它也进 core 哈希）：对不上就是锁写错了，不是代码错了",
            ]
    return PASS, notes


def _reexec_with_kit_root(kit_root: str, argv: List[str]) -> int:
    """换一份 kit 代码重跑本工具：在子进程里做，免得把 ``conformance`` 模块换成别人的。

    同一进程里删 ``sys.modules['conformance']`` 再导入，会把这个进程里其他人手里的模块对象
    变成"另一个仓库的代码"，调试起来极难。子进程干干净净。

    参数原样带过去（**不删** ``--kit-root``）：子进程要靠它把 ``sys.path`` 指到那份代码，
    递归只由环境变量 ``VERIFY_LOCK_KIT_ROOT`` 掐断。上一版把 ``--kit-root`` 删掉了，
    结果子进程里 ``KIT_ROOT`` 又变回本仓、静默用错代码——正是这个开关最不该犯的错。
    """
    tool = os.path.join(kit_root, "tools", "verify_lock.py")
    script = tool if os.path.isfile(tool) else os.path.abspath(__file__)
    env = dict(os.environ)
    env[_REEXEC_ENV] = kit_root
    env["PYTHONPATH"] = os.pathsep.join(
        [p for p in (kit_root, env.get("PYTHONPATH", "")) if p]
    )
    return subprocess.call([sys.executable, script] + list(argv), env=env)


def main(argv: Optional[List[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description="核 conformance.lock.json（消费方的钉版门禁）")
    parser.add_argument("--lock", default=os.path.join(REPO_ROOT, "conformance.lock.json"),
                        help="锁文件（JSON）")
    parser.add_argument("--rerun", action="store_true", help="用锁里的 kit/input 重跑一遍再比")
    parser.add_argument("--strict", action="store_true", help="NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--check-pin", action="store_true",
                        help="要求当前 kit 检出的提交等于锁里的 pin.commit（消费方 CI 用）")
    parser.add_argument("--kit-root", default="",
                        help="用哪份 kit 代码重跑/判 pin（默认本文件所在仓；cross-repo 作业用它指向钉住的检出）")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    global KIT_ROOT
    if args.kit_root:
        kit_root = os.path.abspath(args.kit_root)
        if not os.path.isdir(os.path.join(kit_root, "conformance")):
            print("[lock] --kit-root 下没有 conformance/ 包：%s" % kit_root, file=sys.stderr)
            return 2
        if kit_root != REPO_ROOT and os.environ.get(_REEXEC_ENV) != kit_root:
            return _reexec_with_kit_root(kit_root, raw_argv)
        KIT_ROOT = kit_root
        if kit_root not in sys.path:
            sys.path.insert(0, kit_root)
    elif REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)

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

    # 加了 --check-pin 时，版本不一致是**失败**（由 check_pin 判），别再重复打一条提示；
    # 没加时只提示：那时工具并没有被要求判 pin 这件事。
    hint = ""
    if pin.get("version") and not args.check_pin:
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

    if args.check_pin:
        status, notes = check_pin(pin)
        counts[status] += 1
        if not args.quiet:
            print("[%s] pin %s" % (status, str(pin.get("commit", ""))[:12]))
            for note in notes:
                print("      - %s" % note)

    total = len(entries)
    if args.check_pin:
        total += 1
    print(
        "[lock] entries=%d pass=%d fail=%d not_verified=%d%s%s"
        % (
            total,
            counts[PASS],
            counts[FAIL],
            counts[NOT_VERIFIED],
            "（含 pin）" if args.check_pin else "",
            hint,
        )
    )
    if counts[FAIL]:
        return 1
    if args.strict and counts[NOT_VERIFIED]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
