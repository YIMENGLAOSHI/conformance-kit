#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把"曾经发布过、现在不再是当前值"的 core 登记成一份可核的表。

为什么需要这份表：`verify_stale` 原来靠"HEAD 里的锁 vs 工作树的锁"找残留，
它只在**升级还没提交**那段时间里有眼睛。一旦升级提交完，HEAD 的锁就是新锁，
被换掉的旧值再也无从知道——而那之后才是文档被反复阅读的时间。

这份表把"哪些值退役了、在哪个版本退役的"从 git 标签里算出来，固化成 `retired.json`。
有了它，残留检查在**提交之后任何时刻**都能做，消费方也不必自己保存上一版锁。

    python tools/build_retired.py            # 重新生成 retired.json
    python tools/build_retired.py --check    # 只核对，与文件不一致就退出 1

数据来源只有两处，都是不可变的：`releases.json` 里登记的标签，以及那些标签里的
`kits/*/expected/*.receipt.json`。标签在本地取不到时报 `NOT_VERIFIED`（不是 PASS）——
"没法算"和"算过了没问题"是两件事。

退出码：0 成功/一致；1 漂移（仅 --check）；2 用法或 I/O 错误；3 NOT_VERIFIED。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# 本工具的输出是中文。Windows 上 sys.stdout 默认是控制台代码页，重定向到管道时
# 打中文会 UnicodeEncodeError 直接崩（CI 的 windows-latest 上就撞过一次，
# 于是"登记表一致"被误判成失败）。这里用共享的兜底，和 build_tables 等工具同一处根因。
try:
    from conformance.console import harden_streams as _harden_streams  # noqa: E402
except ImportError:  # 只有把本文件单独拷走时才会发生
    def _harden_streams() -> None:  # type: ignore[misc]
        for _stream in (sys.stdout, sys.stderr):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except (AttributeError, ValueError, OSError):
                pass

_harden_streams()

SCHEMA = "conformance-kit/retired/1"
NOT_VERIFIED = "NOT_VERIFIED"

VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def _git(args: List[str], cwd: str) -> Tuple[int, bytes]:
    try:
        proc = subprocess.run(
            ["git"] + args, cwd=cwd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return 127, b""
    return proc.returncode, proc.stdout


def _vtuple(version: str) -> Optional[Tuple[int, int, int]]:
    m = VERSION_RE.match((version or "").strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def _strip_v(tag: str) -> str:
    return tag[1:] if tag.startswith("v") else tag


def _tag_list(releases_path: str) -> List[str]:
    with open(releases_path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    tags = [str(item.get("tag") or "") for item in (doc.get("releases") or [])]
    tags = [t for t in tags if _vtuple(_strip_v(t))]
    return sorted(tags, key=lambda t: _vtuple(_strip_v(t)) or (0, 0, 0))


def _cores_in_tree(root: str) -> Dict[str, Tuple[str, str]]:
    """工作树里 `kits/*/expected/*.receipt.json` 的 {core: (kit, sample)}。"""
    out: Dict[str, Tuple[str, str]] = {}
    kits_dir = os.path.join(root, "kits")
    if not os.path.isdir(kits_dir):
        return out
    for kit in sorted(os.listdir(kits_dir)):
        exp = os.path.join(kits_dir, kit, "expected")
        if not os.path.isdir(exp):
            continue
        for name in sorted(os.listdir(exp)):
            if not name.endswith(".receipt.json"):
                continue
            try:
                with open(os.path.join(exp, name), "r", encoding="utf-8") as fh:
                    doc = json.load(fh)
            except (OSError, ValueError, UnicodeDecodeError):
                continue
            core = str(doc.get("core_sha256") or "")
            if len(core) == 64:
                out[core] = (kit, name[: -len(".receipt.json")])
    return out


def _cores_at_tag(root: str, tag: str) -> Optional[Dict[str, Tuple[str, str]]]:
    """某个标签里的 {core: (kit, sample)}；标签取不到时返回 None。"""
    code, _ = _git(["rev-parse", "--verify", "%s^{commit}" % tag], root)
    if code != 0:
        return None
    code, out = _git(["ls-tree", "-r", "--name-only", tag], root)
    if code != 0:
        return None
    out_map: Dict[str, Tuple[str, str]] = {}
    for rel in out.decode("utf-8", "replace").splitlines():
        parts = rel.split("/")
        if len(parts) != 4 or parts[0] != "kits" or parts[2] != "expected":
            continue
        if not parts[3].endswith(".receipt.json"):
            continue
        code, raw = _git(["show", "%s:%s" % (tag, rel)], root)
        if code != 0:
            continue
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        core = str(doc.get("core_sha256") or "")
        if len(core) == 64:
            out_map[core] = (parts[1], parts[3][: -len(".receipt.json")])
    return out_map


def build(root: str, releases_path: str) -> Tuple[Optional[Dict[str, Any]], str]:
    tags = _tag_list(releases_path)
    if not tags:
        return None, "releases.json 里没有可用标签"

    per_tag: Dict[str, Dict[str, Tuple[str, str]]] = {}
    for tag in tags:
        cores = _cores_at_tag(root, tag)
        if cores is None:
            return None, "本地取不到标签 %s（浅克隆？先 git fetch --tags）" % tag
        per_tag[tag] = cores

    current = _cores_in_tree(root)
    order = [(t, _strip_v(t), per_tag[t]) for t in tags]

    entries: List[Dict[str, Any]] = []
    ever: Dict[str, Tuple[str, str]] = {}
    for tag in tags:
        for core, where in per_tag[tag].items():
            ever.setdefault(core, where)

    for core, (kit, sample) in sorted(ever.items(), key=lambda kv: (kv[1][0], kv[1][1], kv[0])):
        present = [ver for (_tag, ver, cores) in order if core in cores]
        if not present:
            continue
        last_version = present[-1]
        retired_in = ""
        for _tag, ver, cores in order:
            if _vtuple(ver) and _vtuple(ver) > (_vtuple(last_version) or (0, 0, 0)) and core not in cores:
                retired_in = ver
                break
        if not retired_in:
            continue  # 还是当前值
        entries.append({
            "kit": kit,
            "sample": sample,
            "core_sha256": core,
            "last_version": last_version,
            "retired_in": retired_in,
        })

    live = sorted(set(current) - {e["core_sha256"] for e in entries})
    doc = {
        "schema": SCHEMA,
        "note": ("已退役 core 的登记表。由 tools/build_retired.py 从 releases.json 登记的标签算出："
                 "某个 core 在哪些版本里是期望值、从哪个版本起不再是。用途是让残留检查在提交之后"
                 "任何时刻都能做——不必依赖'上一版锁'。它与标签内容必须一致，CI 会重新生成并比对。"),
        "tags": tags,
        "current_version": _strip_v(tags[-1]) if tags else "",
        "live_count": len(live),
        "entries": entries,
    }
    return doc, "tags=%d entries=%d（当前仍在用的 %d 串）" % (len(tags), len(entries), len(live))


def _render(doc: Dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="从发布标签算出已退役的 core，写/核 retired.json")
    parser.add_argument("--root", default=".", help="仓根（默认当前目录）")
    parser.add_argument("--releases", default="releases.json", help="发布登记表")
    parser.add_argument("--out", default="retired.json", help="登记表输出路径")
    parser.add_argument("--check", action="store_true", help="只核对，不写盘；不一致退出 1")
    parser.add_argument("--quiet", action="store_true", help="只打印结论")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    releases_path = args.releases if os.path.isabs(args.releases) else os.path.join(root, args.releases)
    out_path = args.out if os.path.isabs(args.out) else os.path.join(root, args.out)

    if not os.path.isfile(releases_path):
        print("[retired] 读不到 %s" % releases_path, file=sys.stderr)
        return 2
    try:
        doc, note = build(root, releases_path)
    except (OSError, ValueError) as exc:
        print("[retired] 生成失败：%s" % exc, file=sys.stderr)
        return 2

    text = _render(doc) if doc else ""
    if doc is None:
        print("[retired] %s：%s" % (NOT_VERIFIED, note))
        return 3

    if args.check:
        try:
            with open(out_path, "r", encoding="utf-8", newline="") as fh:
                existing = fh.read()
        except OSError:
            print("[retired] 缺少 %s，先跑一次不带 --check 的生成" % args.out, file=sys.stderr)
            return 1
        if existing != text:
            print("[retired] 漂移：%s 与标签算出的不一致（%s）" % (args.out, note), file=sys.stderr)
            return 1
        if not args.quiet:
            print("[retired] OK %s（%s）" % (args.out, note))
        return 0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    if not args.quiet:
        print("[retired] 已写 %s（%s）" % (args.out, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
