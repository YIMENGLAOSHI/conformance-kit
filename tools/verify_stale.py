#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核"旧值还留在仓里没有"：升级钉版之后最容易被漏掉的那一处。

升级时会同时变 `pin`、回执里的 `core.engine.version`、以及每串 `core_sha256`。
锁和回执有设备守着（`verify_lock` / 本仓 `receipt --check`），但**文档里抄着的那几串值**
没有：`verify_citations --scan` 只要求"这串值被登记过"，不要求"它还是当前的真值"。
于是升级完、锁和回执都对，文档还写着旧值，而所有闸门都是绿的——直到某天有人照着文档复算。

两种找法，对应两个时刻：

1. **`--lock`（默认）**：沿这个锁文件**自己的提交历史**往回走，取最近一版 core 与当前不同的锁，
   把"已经被换掉的那些值"在整棵工作树里搜一遍。升级前、升级后都成立——这一点是改过的：
   最初只取 `HEAD:<锁>`，于是升级一提交就瞎了（HEAD 的锁成了新锁，旧值再也无从知道），
   而那之后才是文档被反复阅读的时间。走历史对消费方同样成立，且不需要任何登记表。
2. **`--retired retired.json`**：拿 kit 的**退役登记表**算，它累积了所有发布版本里的样例 core，
   所以连"两个版本以前的旧值还留在文档里"也抓得到——历史里只回看一版，抓不到那么远。
   注意这张表只包含 **kit 自己样例**的 core：消费方的 core 由它自己的输入决定，kit 不可能知道，
   消费方用第 1 种（看自己的历史）而不是这一种。

    python tools/verify_stale.py --lock conformance.lock.json
    python tools/verify_stale.py --lock conformance.lock.json --previous-lock /tmp/old.lock.json
    python tools/verify_stale.py --retired <kit>/retired.json --pin-version 0.1.1
    python tools/verify_stale.py --retired <kit>/retired.json --pin-version 0.1.1 --allow retired-allow.json

`--pin-version` 很重要：消费方钉的是 0.1.0 时，0.1.1 才退役的那些值对它**仍是当前值**，
不算残留；只把"在你钉的这个版本上已经作废"（`retired_in <= pin`）的值当残留。
写错了会把正常引用报成红。

有些旧值是要**故意留在文档里**的（比如"两个版本差在哪"的对照表）。那种地方登记在
`--allow` 表里，每条必须写理由；工具会打印"豁免了 N 处"，不让它悄悄变绿。
登记了却**已不再命中**的条目（值改成新的了、文件删了）也会逐条打印——它是"这张表和仓里的
现实脱钩了"的证据，不是无事可做；`--strict` 下让退出码变 1。否则豁免会慢慢变成永久占位：
下一次真需要豁免的东西混在一堆死条目里，没人看得出哪条还算数。

上一版锁默认从 git 历史取（这个文件最近一版 core 与当前不同的提交）。第一次生成锁时没有可比对象，
此时报 `NOT_VERIFIED`（不是 PASS）："没得比"和"比过了没问题"是两件事。
浅克隆（CI 默认 `fetch-depth: 1`）下同样报 `NOT_VERIFIED`——只看得到一条提交就不是"历史"，
说"每一版都相同"会是假话。

退出码：0 没有残留；1 有残留，或 ``--strict`` 下豁免表里有失效条目；2 用法或 I/O 错误；
3 仅 ``--strict`` 且 `NOT_VERIFIED`。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# 本工具的输出是中文。Windows 上 sys.stdout 默认是控制台代码页，重定向到管道时
# 打中文会 UnicodeEncodeError 直接崩——和 build_tables、build_retired 同一处根因。
try:
    from conformance.console import harden_streams as _harden_streams  # noqa: E402
except ImportError:  # 只有把本文件单独拷进别的仓时才会发生
    def _harden_streams() -> None:  # type: ignore[misc]
        for _stream in (sys.stdout, sys.stderr):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, ValueError, OSError):
                pass

_harden_streams()

SCHEMA = "conformance-kit/lock/1"
RETIRED_SCHEMA = "conformance-kit/retired/1"
PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

HEX64 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")
VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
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


def _vtuple(version: str) -> Optional[Tuple[int, int, int]]:
    m = VERSION_RE.match((version or "").strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def _git(args: List[str], cwd: str) -> Tuple[int, bytes]:
    try:
        proc = subprocess.run(
            ["git"] + args, cwd=cwd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return 127, b""
    return proc.returncode, proc.stdout


def _is_shallow(cwd: str) -> bool:
    code, out = _git(["rev-parse", "--is-shallow-repository"], cwd)
    if code != 0:
        return False
    return out.decode("utf-8", "replace").strip() == "true"


def _toplevel(cwd: str) -> Optional[str]:
    code, out = _git(["rev-parse", "--show-toplevel"], cwd)
    if code != 0:
        return None
    top = out.decode("utf-8", "replace").strip()
    return top or None


def _previous_lock_from_git(lock_path: str, cwd: str, limit: int = 50) -> Tuple[Optional[Dict[str, Any]], str]:
    """往回找"最近一版与当前不同的锁"；返回 (文档, 说明)。

    曾经这里只取 `HEAD:<锁>`。那样有一个洞：**升级一提交，洞就出现**——HEAD 的锁成了新锁，
    "被换掉的值"再也无从知道。而那之后才是文档被反复阅读的时间。
    所以改成沿这个文件自己的提交历史往回走，取第一版 core 与当前不同的。

    顺带的好处：它对消费方也成立，不需要任何登记表——消费方的 core 由它自己的输入决定，
    kit 不可能知道。

    路径一律按**仓库根**算：`git show <rev>:<path>` 与 `rev-list -- <path>` 都只认根相对路径，
    而 `--root` 可能指向子目录（比如只核模板目录）。按 `--root` 的相对路径去取会被判成"没有历史"。
    """
    top = _toplevel(cwd) or cwd
    rel = os.path.relpath(os.path.abspath(lock_path), os.path.abspath(top)).replace(os.sep, "/")
    code, out = _git(["rev-list", "--max-count=%d" % limit, "HEAD", "--", rel], top)
    if code != 0:
        return None, "git 里查不到 %s 的历史（还没提交过？）——第一次生成锁时属于正常情况" % rel
    revs = [r for r in out.decode("utf-8", "replace").splitlines() if r.strip()]
    if not revs:
        return None, "git 里没有 %s 的历史（HEAD 中没有它）——第一次生成锁时属于正常情况" % rel

    try:
        with open(lock_path, "r", encoding="utf-8") as fh:
            current_cores = _cores(json.load(fh))
    except (OSError, ValueError, UnicodeDecodeError):
        current_cores = set()

    head_code, head_out = _git(["rev-parse", "HEAD"], cwd)
    head = head_out.decode("utf-8", "replace").strip() if head_code == 0 else ""

    last_doc: Optional[Dict[str, Any]] = None
    last_rev = ""
    for rev in revs:
        code, blob = _git(["show", "%s:%s" % (rev, rel)], top)
        if code != 0:
            continue
        try:
            doc = json.loads(blob.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        last_doc, last_rev = doc, rev
        if _cores(doc) != current_cores:
            if rev == head:
                return doc, "取自 HEAD:%s" % rel
            return doc, "取自 %s:%s（往回找到的第一版与当前不同的锁）" % (rev[:8], rel)
    # 历史里每一版都与当前相同：这是"查过了、没有换过版"，不是"没得比"。
    # 但浅克隆下"历史"只有一条提交，说"每一版都相同"就是假话——那时报 NOT_VERIFIED。
    if _is_shallow(cwd):
        return None, ("%s 在浅克隆里只看得到 %d 条提交，无法确认有没有上一版；"
                      "CI 里给 fetch-depth: 0" % (rel, len(revs)))
    return last_doc, "历史里 %s 的每一版都与当前相同（取自 %s，没有换过版）" % (rel, last_rev[:8])


def _retired_needles(doc: Dict[str, Any], pin_version: str) -> Tuple[Dict[str, Dict[str, Any]], str]:
    """从退役登记表里挑出"对当前钉版而言已经作废"的值。"""
    pin = _vtuple(pin_version) if pin_version else None
    out: Dict[str, Dict[str, Any]] = {}
    for entry in doc.get("entries") or []:
        core = str((entry or {}).get("core_sha256") or "")
        if len(core) != 64:
            continue
        retired_in = str(entry.get("retired_in") or "")
        rt = _vtuple(retired_in)
        if pin is not None and rt is not None and rt > pin:
            continue  # 比你钉的版本更晚才作废：对你来说它还是当前值，不算残留
        out[core] = entry
    scope = "pin=%s，只算在它上面已作废的" % pin_version if pin else "未给 pin，按整表算"
    return out, scope


def _load_allow(path: str) -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], str]:
    doc = _load_json(path)
    if not isinstance(doc, dict):
        return {}, "读不到豁免表 %s" % path
    out: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for item in doc.get("allow") or []:
        rel = str((item or {}).get("path") or "").replace(os.sep, "/")
        core = str((item or {}).get("core_sha256") or "")
        if rel and len(core) == 64:
            out[(rel, core)] = item
    return out, ""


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


def _rel(root: str, path: str) -> str:
    return os.path.relpath(os.path.abspath(path), os.path.abspath(root)).replace(os.sep, "/")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="核旧 core 有没有残留在仓里（升级钉版后的收尾检查）"
    )
    parser.add_argument("--lock", default="conformance.lock.json", help="当前锁文件")
    parser.add_argument("--previous-lock", default="",
                        help="上一版锁文件；不给就从 git 的 HEAD 取同路径文件")
    parser.add_argument("--retired", default="",
                        help="已退役 core 登记表（retired.json）；给了它就不看上一版锁，"
                             "适合升级已经提交之后")
    parser.add_argument("--pin-version", default="",
                        help="钉的版本；只把'晚于它退役'的值算作残留")
    parser.add_argument("--allow", default="",
                        help="豁免登记表：有些旧值是要故意留在文档里的，每条必须写理由")
    parser.add_argument("--root", default=".", help="在哪个工作树里搜（默认当前目录）")
    parser.add_argument("--skip", action="append", default=[],
                        help="额外跳过的文件（相对路径，可重复）；锁文件本身总是跳过")
    parser.add_argument("--strict", action="store_true",
                        help="NOT_VERIFIED 时退出码为 3；豁免表里有已不再命中的条目时退出码为 1")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    skip: List[str] = []
    retired_meta: Dict[str, Dict[str, Any]] = {}
    allow: Dict[Tuple[str, str], Dict[str, Any]] = {}

    if args.retired:
        doc = _load_json(args.retired)
        if doc is None:
            print("[stale] 读不到退役登记表：%s" % args.retired, file=sys.stderr)
            return 2
        if doc.get("schema") != RETIRED_SCHEMA:
            print("[stale] 退役登记表 schema 不符：%r" % doc.get("schema"), file=sys.stderr)
            return 2
        if args.pin_version and _vtuple(args.pin_version) is None:
            print("[stale] --pin-version 不是 x.y.z：%r" % args.pin_version, file=sys.stderr)
            return 2
        retired_meta, scope = _retired_needles(doc, args.pin_version)
        needles = set(retired_meta)
        tags = ", ".join(str(t) for t in (doc.get("tags") or []))
        note = "取自 %s（tags=%s，%s）" % (args.retired, tags, scope)
        skip.append(_rel(args.root, args.retired))
        if not args.quiet:
            print("[stale] 登记表里对当前钉版已作废的 %d 串（%s）" % (len(needles), note))
    else:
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
        needles = old_cores - new_cores
        if not note:
            note = "上一版锁"
        if not args.quiet:
            print("[stale] 上一版 %d 条 / 当前 %d 条；被换掉 %d 串（%s）"
                  % (len(old_cores), len(new_cores), len(needles), note))
        if not needles:
            print("[stale] OK 没有 core 被换掉，无需搜残留（entries=%d）" % len(new_cores))
            return 0
        skip.append(_rel(args.root, args.lock))

    if args.allow:
        allow, err = _load_allow(args.allow)
        if err:
            print("[stale] %s" % err, file=sys.stderr)
            return 2
        skip.append(_rel(args.root, args.allow))

    skip.extend(args.skip)
    hits = scan(args.root, needles, skip)

    suppressed = 0
    kept: List[Tuple[str, int, str]] = []
    used_allow: Set[Tuple[str, str]] = set()
    for rel, lineno, value in hits:
        key = (rel, value)
        if key in allow:
            suppressed += 1
            used_allow.add(key)
            continue
        kept.append((rel, lineno, value))

    for rel, lineno, value in kept:
        extra = ""
        meta = retired_meta.get(value)
        if meta:
            extra = "  （%s/%s 的 %s，%s 起作废）" % (
                meta.get("kit"), meta.get("sample"), meta.get("last_version"),
                meta.get("retired_in"))
        print("  %s:%d  %s…%s" % (rel, lineno, value[:12], extra))
    if suppressed and not args.quiet:
        print("[stale] 豁免了 %d 处（按 %s；每条都该有理由）" % (suppressed, args.allow))

    # 失效条目：豁免表里写了、但已经没有任何命中。
    # 它不是"没什么可做的"，而是"这张表已经和仓里的现实脱钩了"——
    # 旧值被改成新值了（该删条目），或者值变了（条目指向了不存在的东西）。
    # 上一版只在"发生过豁免"时才提一句提示、且退出码仍是 0：整张表死掉时反而一声不响。
    dangling = [k for k in allow if k not in used_allow]
    if dangling:
        for rel, value in dangling:
            why = (allow.get((rel, value)) or {}).get("why", "")
            print("[stale] 失效豁免：%s 里登记的 %s… 已不再命中（理由：%s）"
                  % (rel, value[:12], why or "未写"), file=sys.stderr)
        if args.strict:
            print("[stale] --strict：豁免表里有 %d 条失效条目，请删掉或改准；"
                  "豁免是用来留痕的，不是用来一直占位的" % len(dangling), file=sys.stderr)
        elif not args.quiet:
            print("[stale] 提示：豁免表里有 %d 条已不再命中，可以删掉" % len(dangling))

    print("[stale] retired=%d hits=%d" % (len(needles), len(kept)))
    if kept:
        print("        这些位置还写着升级前的值。要么改成当前值，要么改成'见锁文件'——"
              "别让读者照着旧值复算。", file=sys.stderr)
        return 1
    if dangling and args.strict:
        # 放在汇总之后判：日志里要先看到数字，再看到为什么红
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
