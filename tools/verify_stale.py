#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核"上一版的 core 还在不在仓里"：升级钉版之后，最容易被漏掉的那一处。

升级时会同时变 `pin`、回执里的 `core.engine.version`、以及每串 `core_sha256`。
锁和回执有设备守着（`verify_lock` / 本仓 `receipt --check`），但**文档里抄着的那几串值**
没有：`verify_citations --scan` 只要求"这串值被登记过"，不要求"它还是当前的真值"。
于是升级完、锁和回执都对，文档还写着旧值，而所有闸门都是绿的——直到某天有人照着文档复算。

这个工具补的就是这一格：拿**上一版锁**里的 core 与当前锁比对，把"已经被换掉的那些值"
在整个工作树里搜一遍，逐条报 `文件:行号`。

    python tools/verify_stale.py --lock conformance.lock.json
    python tools/verify_stale.py --lock conformance.lock.json --previous-lock /tmp/old.lock.json
    python tools/verify_stale.py --lock conformance.lock.json --strict

上一版锁默认从 git 取：`git show HEAD:<lock 的相对路径>`。所以它有一个天然前提——
**你已经在同一个仓里提交过一版锁**。第一次生成锁时没有可比对象，此时报 `NOT_VERIFIED`
（不是 PASS）："没得比"和"比过了没问题"是两件事。

退出码：0 没有残留；1 有残留；2 用法或 I/O 错误；3 仅 ``--strict`` 且 `NOT_VERIFIED`。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

SCHEMA = "conformance-kit/lock/1"
PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

HEX64 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")
TEXT_SUFFIXES = {
    ".md", ".markdown", ".txt", ".json", ".jsonl", ".yml", ".yaml",
    ".toml", ".ini", ".cfg", ".py", ".csv", ".html", ".xml", ".rst",
}


def _load_json(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _cores(doc: Optional[Dict[str, Any]]) -> Set[str]:
    if not isinstance(doc, dict):
        return set()
    out = set()
    for entry in doc.get("entries") or []:
        core = str((entry or {}).get("core_sha256") or "")
        if len(core) == 64:
            out.add(core)
    return out


def _git(args: List[str], cwd: str) -> Tuple[int, bytes]:
    try:
        proc = subprocess.run(
            ["git"] + args, cwd=cwd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return 127, b""
    return proc.returncode, proc.stdout


def _previous_lock_from_git(lock_path: str, cwd: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """从 HEAD 取上一版锁；返回 (文档, 说明)。"""
    rel = os.path.relpath(os.path.abspath(lock_path), os.path.abspath(cwd)).replace(os.sep, "/")
    code, out = _git(["show", "HEAD:%s" % rel], cwd)
    if code != 0:
        return None, "git 里没有上一版（HEAD 中没有 %s）——第一次生成锁时属于正常情况" % rel
    try:
        return json.loads(out.decode("utf-8")), "取自 HEAD:%s" % rel
    except (ValueError, UnicodeDecodeError):
        return None, "HEAD:%s 不是合法 JSON" % rel


def _tracked_files(cwd: str) -> List[str]:
    code, out = _git(["ls-files", "-z"], cwd)
    if code == 0 and out:
        return [p for p in out.decode("utf-8", "replace").split("\0") if p]
    # 不是 git 仓（或 git 不可用）：退化成走目录，跳过常见的大块非文本目录
    found: List[str] = []
    for root, dirs, files in os.walk(cwd):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "__pycache__", ".venv", "venv"}]
        for name in files:
            found.append(os.path.relpath(os.path.join(root, name), cwd).replace(os.sep, "/"))
    return found


def scan(root: str, needles: Set[str], skip: Iterable[str]) -> List[Tuple[str, int, str]]:
    """在工作树里找这些 64 位值，返回 [(相对路径, 行号, 值)]。"""
    skip_set = {s.replace(os.sep, "/") for s in skip}
    hits: List[Tuple[str, int, str]] = []
    for rel in _tracked_files(root):
        if rel in skip_set:
            continue
        if os.path.splitext(rel)[1].lower() not in TEXT_SUFFIXES:
            continue
        try:
            with open(os.path.join(root, rel), "r", encoding="utf-8", errors="replace") as fh:
                for lineno, line in enumerate(fh, 1):
                    for value in HEX64.findall(line):
                        if value in needles:
                            hits.append((rel, lineno, value))
        except OSError:
            continue
    return hits


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="核上一版的 core 有没有残留在仓里（升级钉版后的收尾检查）"
    )
    parser.add_argument("--lock", default="conformance.lock.json", help="当前锁文件")
    parser.add_argument("--previous-lock", default="",
                        help="上一版锁文件；不给就从 git 的 HEAD 取同路径文件")
    parser.add_argument("--root", default=".", help="在哪个工作树里搜（默认当前目录）")
    parser.add_argument("--skip", action="append", default=[],
                        help="额外跳过的文件（相对路径，可重复）；锁文件本身总是跳过")
    parser.add_argument("--strict", action="store_true", help="NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    current = _load_json(args.lock)
    if current is None:
        print("[stale] 读不到当前锁：%s" % args.lock, file=sys.stderr)
        return 2
    if current.get("schema") != SCHEMA:
        print("[stale] 当前锁 schema 不符：%r" % current.get("schema"), file=sys.stderr)
        return 2

    note = ""
    if args.previous_lock:
        previous = _load_json(args.previous_lock)
        if previous is None:
            print("[stale] 读不到 --previous-lock：%s" % args.previous_lock, file=sys.stderr)
            return 2
        note = "取自 %s" % args.previous_lock
    else:
        previous, note = _previous_lock_from_git(args.lock, args.root)

    if previous is None:
        print("[stale] NOT_VERIFIED：%s" % note)
        return 3 if args.strict else 0

    old_cores = _cores(previous)
    new_cores = _cores(current)
    retired = old_cores - new_cores
    if not note:
        note = "上一版锁"
    if not args.quiet:
        print("[stale] 上一版 %d 条 / 当前 %d 条；被换掉 %d 串（%s）"
              % (len(old_cores), len(new_cores), len(retired), note))

    if not retired:
        print("[stale] OK 没有 core 被换掉，无需搜残留（entries=%d）" % len(new_cores))
        return 0

    skip = [os.path.relpath(os.path.abspath(args.lock), os.path.abspath(args.root))] + args.skip
    hits = scan(args.root, retired, skip)
    for rel, lineno, value in hits:
        print("  %s:%d  %s…（上一版的值）" % (rel, lineno, value[:12]))
    print("[stale] retired=%d hits=%d" % (len(retired), len(hits)))
    if hits:
        print("        这些位置还写着升级前的值。要么改成当前值，要么改成'见锁文件'——"
              "别让读者照着旧值复算。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
