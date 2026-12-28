#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验已发布标签的指向：`releases.json` 说 `v0.1.1` 在哪，就必须在哪。

为什么需要它：整个仓库都在教人"钉 40 位 sha，不要钉 tag，因为 tag 会移动"——
`v0.1.0` 就真的移动过一次（`442598d` → `c64241e`，Windows 作业红了之后修的）。
但"tag 会移动"这句话本身此前没有任何机器在守：移动之后，README、`docs/INTEGRATE.md`、
release 正文里写下的 sha 就静默过期，而所有测试仍然是绿的。

本工具核四件事（对 `releases.json` 里每条登记）：

1. 远端确实有这个标签；
2. 标签**剥出来的提交**（`refs/tags/<tag>^{}`）等于登记的 `commit`；
3. 登记的 `annotated` 与实际形态一致——轻量标签不会产生 `^{}` 行，
   而文档里让人执行的 `git ls-remote 'refs/tags/<tag>^{}'` 在轻量标签上返回空。
   （这个坑本项目真踩过：`v0.1.1` 一开始用 API 建成轻量标签，那条命令空手而归。）
4. 登记的 `named_in` 与仓库里的 Markdown **双向**对得上：登记的文件必须真的把
   "标签名 + 40 位提交"写在一起；反过来，任何 Markdown 里写着某条登记的提交，
   就必须出现在那条的 `named_in` 里。

第 4 条是后来补的，之前 `named_in` 只被要求"非空"。它当时的写法是"哪些文档提到这个标签"，
于是 `CHANGELOG.md`（三条都提到、还把 `v0.1.0` 的完整 sha 写在一起）一篇都没登记，
而登记了的 `README.md` 对 `v0.1.1` 只提到名字、没写 sha——**字段的意思没人钉住，就没人能核它**。
现在把意思钉成可核的那一种：`named_in` = "标签移动时，这些文件里的 sha 必须跟着改"。
只提到名字的文件（比如模板 README 顺嘴说起 `v0.1.0`/`v0.1.1`/`v0.1.2`）不算——名字不会因为移动而变。


标签移动不是罪：只要同步改 `releases.json` 与文档，本工具就是绿的。它的作用是把
"移动了但没同步"变成一次红灯，而不是一次静默过期。

退出码：0 全对得上；1 有对不上的；2 用法或 I/O 错误；3 仅 ``--strict`` 且存在
``NOT_VERIFIED``（例如取不到远端）。

用法::

    python tools/verify_releases.py --check                 # 问远端（默认 origin）
    python tools/verify_releases.py --check --offline       # 只看本地标签（未 fetch 则 NOT_VERIFIED）
    python tools/verify_releases.py --check --remote https://github.com/YIMENGLAOSHI/conformance-kit
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from typing import Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASES_PATH = os.path.join(REPO_ROOT, "releases.json")

# 输出是中文；Windows 控制台代码页下打中文会 UnicodeEncodeError（同一处根因修过多次）。
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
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

SCHEMA = "conformance-kit/releases/1"
PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

HEX40 = re.compile(r"^[0-9a-f]{40}$")


def _ls_remote(remote: str, pattern: str) -> Optional[Dict[str, str]]:
    """``git ls-remote <remote> <pattern>`` → {ref: sha}；取不到（无网络/无远端）返回 None。

    会重试三次：实测里这个调用偶尔会超时一次（同一秒再跑就好）。一次网络抖动
    不该被记成"标签对不上"，但重试完仍取不到就必须老实说 ``NOT_VERIFIED``。
    """
    last_failed = False
    for attempt in range(3):
        try:
            proc = subprocess.run(
                ["git", "ls-remote", remote, pattern],
                cwd=REPO_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=90,
            )
        except (OSError, subprocess.SubprocessError):
            last_failed = True
            time.sleep(2 + attempt * 2)
            continue
        if proc.returncode != 0:
            last_failed = True
            time.sleep(2 + attempt * 2)
            continue
        refs: Dict[str, str] = {}
        for line in proc.stdout.decode("utf-8", "replace").splitlines():
            parts = line.split()
            if len(parts) == 2:
                refs[parts[1]] = parts[0]
        return refs
    if not last_failed:  # 理论上不可达：三次都成功就会 return
        return {}
    return None


def _local_tag(tag: str) -> Optional[Tuple[str, str, str]]:
    """本地标签 → (对象类型 tag/commit, 标签对象或提交的 sha, 剥出来的提交 sha)。

    ``git ls-remote`` 只给 ``^{}`` 行来表示"这是附注标签"；本地则要看对象类型，
    否则轻量标签会被当成附注标签放过去（离线模式就会假绿）。
    """
    def run(*args: str) -> Optional[str]:
        try:
            proc = subprocess.run(
                ["git"] + list(args), cwd=REPO_ROOT,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if proc.returncode != 0:
            return None
        return proc.stdout.decode("utf-8", "replace").strip() or None

    kind = run("cat-file", "-t", "refs/tags/%s" % tag)
    direct = run("rev-parse", "refs/tags/%s" % tag)
    peeled = run("rev-parse", "refs/tags/%s^{}" % tag)
    if direct is None:
        return None
    return kind or "commit", direct, peeled or ""


def _md_files(root: str = REPO_ROOT) -> List[str]:
    """仓里手写的 Markdown（``reports/`` 是生成物，不算——它由生成器重写，不靠人改）。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".pytest_cache", "reports")]
        for name in filenames:
            if name.endswith(".md"):
                path = os.path.join(dirpath, name)
                out.append(os.path.relpath(path, root).replace(os.sep, "/"))
    return sorted(out)


def read_docs(root: str = REPO_ROOT) -> Dict[str, str]:
    """``{相对路径: 全文}``；一次读好，供 ``named_in`` 的双向核对用。"""
    docs = {}
    for rel in _md_files(root):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as fh:
            docs[rel] = fh.read()
    return docs


def check_named_in(release: Dict[str, str], docs: Dict[str, str]) -> Tuple[str, List[str]]:
    """``named_in`` 与 Markdown 双向对齐。返回 (状态, 说明)。

    正向：登记了的文件必须**同时**出现标签名与 40 位提交——只出现标签名不算"写着这个 sha"。
    反向：任何 Markdown 里写着这条登记的完整提交，就必须登记进来——否则标签移动时，
    这篇文档也会过期，而登记表假装没它。

    两边都要核，是因为单核一边都能被"少登记几篇"绕过去：只核正向，漏登记的那篇永远不查；
    只核反向，登记一篇空文件也过。
    """
    notes: List[str] = []
    status = PASS
    tag = release.get("tag", "")
    commit = release.get("commit", "")
    listed = list(release.get("named_in") or [])

    for rel in listed:
        text = docs.get(rel)
        if text is None:
            notes.append("named_in 里的 %s 不在仓里" % rel)
            status = FAIL
            continue
        if commit not in text:
            notes.append("named_in 说 %s 写着 %s 的提交，可那篇里没有这串 40 位 sha（只提名字不算）"
                         % (rel, tag))
            status = FAIL
        elif tag not in text:
            notes.append("named_in 说 %s 提到 %s，可那篇里没有这个标签名" % (rel, tag))
            status = FAIL

    unlisted = sorted(rel for rel, text in docs.items() if commit and commit in text and rel not in listed)
    for rel in unlisted:
        notes.append("%s 里写着 %s 的提交，但没登记进 named_in（标签移动时它也会过期）" % (rel, tag))
        status = FAIL

    if status == PASS:
        notes.append("named_in %d 篇与仓里实际提及一致（%s）" % (len(listed), "、".join(listed) or "无"))
    return status, notes


def check_release(release: Dict[str, str], remote: Optional[str], offline: bool,
                  docs: Optional[Dict[str, str]] = None) -> Tuple[str, List[str]]:
    notes: List[str] = []
    status = PASS
    tag = release.get("tag", "")
    want_commit = release.get("commit", "")
    want_annotated = bool(release.get("annotated", True))
    want_object = release.get("tag_object") or ""

    if not tag or not HEX40.match(want_commit or ""):
        return FAIL, ["登记不完整：tag=%r commit=%r" % (tag, want_commit)]

    # 先把纯本地的 ``named_in`` 核对做掉：它不依赖网络，红就是真红，不该因为取不到远端而被盖成 NOT_VERIFIED。
    named_notes: List[str] = []
    if docs is not None:
        ni_status, named_notes = check_named_in(release, docs)
        if ni_status == FAIL:
            return FAIL, named_notes

    if offline:
        local = _local_tag(tag)
        if local is None:
            return NOT_VERIFIED, ["本地没有标签 %s（git fetch --tags 可补齐）" % tag]
        kind, direct, peeled = local
        if want_annotated and kind != "tag":
            notes.append("标签 %s 是轻量的（对象类型 %s），不是登记的附注标签" % (tag, kind))
            notes.append("git ls-remote 'refs/tags/%s^{}' 会返回空——要么改成附注标签，要么改文档" % tag)
            return FAIL, notes
        peeled = peeled or ""
    else:
        # 用通配符问：只匹配精确 ref 时 git 不会附上 ^{} 那一行，形态就看不出来。
        refs = _ls_remote(remote or "origin", "refs/tags/%s*" % tag)
        if refs is None:
            return NOT_VERIFIED, ["取不到远端 %r（无网络或无权限），未核" % (remote or "origin")]
        direct = refs.get("refs/tags/%s" % tag, "")
        peeled = refs.get("refs/tags/%s^{}" % tag, "")
        if not direct:
            return FAIL, ["远端没有标签 %s（登记表说有）" % tag]

    if want_annotated and not peeled:
        notes.append("标签 %s 是轻量的：refs/tags/%s^{} 取不到提交" % (tag, tag))
        notes.append("文档里那条 git ls-remote 'refs/tags/%s^{}' 会返回空——要么改成附注标签，要么改文档" % tag)
        return FAIL, notes

    actual_commit = peeled or direct
    if actual_commit != want_commit:
        notes.append("标签 %s 指向 %s，登记值是 %s" % (tag, actual_commit[:12], want_commit[:12]))
        notes.append("标签被移动过：同步 releases.json 与文档后再提交，否则所有写着这个 sha 的地方都已过期")
        return FAIL, notes

    if want_object and want_object != direct:
        notes.append("标签对象已更换：%s → %s（提交没变）" % (want_object[:12], direct[:12]))
        notes.append("同一提交重打过标签：release 正文与文档里的说明可能过期，确认后更新 tag_object")
        return FAIL, notes

    notes.append("%s → %s（%s）" % (tag, want_commit[:12], "附注" if peeled else "轻量"))
    notes.extend(named_notes)
    return status, notes


def load(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    parser = argparse.ArgumentParser(description="校验已发布标签的指向")
    parser.add_argument("--check", action="store_true", help="执行校验（默认动作）")
    parser.add_argument("--releases", default=RELEASES_PATH, help="发布登记文件（JSON）")
    parser.add_argument("--remote", default="origin", help="询问哪个远端（默认 origin）")
    parser.add_argument("--offline", action="store_true", help="只核本地标签，不问远端")
    parser.add_argument("--strict", action="store_true", help="NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--no-named-in", action="store_true",
                        help="跳过 named_in 的双向核对（把工具单独拷进别的仓时用：那边的文档不是这里的")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args()

    if not os.path.isfile(args.releases):
        print("[releases] 找不到登记文件：%s" % args.releases, file=sys.stderr)
        return 2
    doc = load(args.releases)
    if doc.get("schema") != SCHEMA:
        print("[releases] schema 不符：%r" % doc.get("schema"), file=sys.stderr)
        return 2

    entries = doc.get("releases", [])
    docs = None if args.no_named_in else read_docs()
    counts = {PASS: 0, FAIL: 0, NOT_VERIFIED: 0}
    for release in entries:
        status, notes = check_release(release, args.remote, args.offline, docs=docs)
        counts[status] += 1
        if not args.quiet:
            print("[%s] %s" % (status, release.get("tag", "<no tag>")))
            for note in notes:
                print("      - %s" % note)

    print(
        "[releases] tags=%d pass=%d fail=%d not_verified=%d"
        % (len(entries), counts[PASS], counts[FAIL], counts[NOT_VERIFIED])
    )
    if counts[FAIL]:
        return 1
    if args.strict and counts[NOT_VERIFIED]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
