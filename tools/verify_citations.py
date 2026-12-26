#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验跨仓引用：谁引用了谁、引用了哪个提交、那串哈希是否真对得上。

背景：账号里有多处"引用别人的回执/文件哈希"的地方（例如某个仓把 kit 钉在某个
commit，并在文档里写下该 commit 里某个文件的 sha256）。这类引用**没有任何机器
在守**——写错了、或者被引用方后来改了字节，都不会有人发现，直到有人照着做才发现
复算不出来。

本工具按 ``citations.json`` 逐条核：

1. **引用方一侧**：若本地有引用方的检出，断言 ``consumer_file`` 里确实还写着
   ``consumer_must_contain``（防止"文档说钉 A，代码钉 B"）；
2. **被引用方一侧**：在 ``cited_commit`` 这个提交里取出 ``path`` 的字节，
   重算 sha256（``kind=file``）或重算回执的 ``core_sha256``（``kind=receipt_core``），
   与登记值比对。

只用 ``git cat-file``，**不联网**：被引用方若不是本地检出，就报 ``NOT_VERIFIED``，
不猜、不降级成通过。

用法::

    python tools/verify_citations.py --check
    python tools/verify_citations.py --check --repos-root ..        # 兄弟仓检出所在目录
    python tools/verify_citations.py --check --strict               # NOT_VERIFIED 也视为失败

退出码：0 无 FAIL；1 存在 FAIL；2 用法或 I/O 错误；3 仅 ``--strict`` 且存在 NOT_VERIFIED。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from conformance import receipt as receipt_mod  # noqa: E402

CITATIONS_PATH = os.path.join(REPO_ROOT, "citations.json")
SCHEMA = "conformance-kit/citations/1"

PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"


def _git(repo_dir: str, *args: str) -> Tuple[int, bytes]:
    proc = subprocess.run(
        ["git", "-C", repo_dir] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return proc.returncode, proc.stdout


def _repo_dir_for(entry_repo: str, repos_root: Optional[str]) -> Optional[str]:
    """把 ``owner/name`` 映射到本地目录：本仓直接返回 REPO_ROOT，其余找 ``repos_root/name``。

    找不到就返回 None——调用方据此报 ``NOT_VERIFIED``，绝不当成"没问题"。
    """
    name = entry_repo.split("/")[-1]
    if name == os.path.basename(REPO_ROOT):
        return REPO_ROOT
    if repos_root:
        candidate = os.path.join(repos_root, name)
        if os.path.isdir(candidate):
            return candidate
    return None


def _blob_bytes(repo_dir: str, commit: str, path: str) -> Tuple[Optional[bytes], str]:
    """取 ``commit:path`` 的字节；取不到时返回 (None, 原因)。"""
    code, _ = _git(repo_dir, "cat-file", "-e", "%s:%s" % (commit, path))
    if code != 0:
        return None, "提交或路径不存在：%s:%s" % (commit[:12], path)
    code, out = _git(repo_dir, "cat-file", "-p", "%s:%s" % (commit, path))
    if code != 0:
        return None, "读取失败：%s:%s" % (commit[:12], path)
    return out, ""


def _check_artifact(
    repo_dir: str, commit: str, artifact: Dict[str, Any]
) -> Tuple[str, str]:
    kind = artifact.get("kind")
    path = artifact.get("path", "")
    data, why = _blob_bytes(repo_dir, commit, path)
    if data is None:
        return NOT_VERIFIED, why

    if kind == "file":
        expected = artifact.get("sha256", "")
        actual = receipt_mod.sha256_bytes(data)
        if actual != expected:
            return FAIL, "%s sha256=%s ≠ 登记值 %s" % (path, actual[:16], expected[:16])
        return PASS, "%s sha256=%s" % (path, actual[:16])

    if kind == "receipt_core":
        expected = artifact.get("core_sha256", "")
        try:
            doc = json.loads(data.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            return FAIL, "%s 不是可解析的 JSON 回执：%s" % (path, exc)
        core = doc.get("core")
        if not isinstance(core, dict):
            return FAIL, "%s 缺 core 字段" % path
        actual = receipt_mod.sha_obj(core)
        if actual != expected:
            return FAIL, "%s core_sha256=%s ≠ 登记值 %s" % (path, actual[:16], expected[:16])
        declared = doc.get("core_sha256")
        if declared and declared != actual:
            return FAIL, "%s 自报 core_sha256 与重算不一致" % path
        return PASS, "%s core_sha256=%s" % (path, actual[:16])

    return FAIL, "未知 kind=%r（只支持 file / receipt_core）" % kind


def check_entry(entry: Dict[str, Any], repos_root: Optional[str]) -> Tuple[str, List[str]]:
    notes: List[str] = []
    status = PASS

    consumer_repo = entry.get("consumer_repo", "")
    consumer_file = entry.get("consumer_file")
    needle = entry.get("consumer_must_contain")
    if consumer_file and needle:
        consumer_dir = _repo_dir_for(consumer_repo, repos_root)
        if consumer_dir is None:
            notes.append("引用方检出不可用 → 该侧未核（%s）" % consumer_repo)
            status = NOT_VERIFIED if status == PASS else status
        else:
            target = os.path.join(consumer_dir, consumer_file)
            if not os.path.isfile(target):
                notes.append("引用方文件不存在：%s" % consumer_file)
                status = NOT_VERIFIED if status == PASS else status
            else:
                with open(target, "rb") as fh:
                    text = fh.read().decode("utf-8", "replace")
                if needle in text:
                    notes.append("%s 含 %s" % (consumer_file, needle[:12]))
                else:
                    notes.append("%s 已不再含 %s" % (consumer_file, needle[:12]))
                    status = FAIL

    cited_repo = entry.get("cited_repo", "")
    cited_commit = entry.get("cited_commit", "")
    cited_dir = _repo_dir_for(cited_repo, repos_root)
    if cited_dir is None:
        notes.append("被引用方检出不可用 → 未核（%s）" % cited_repo)
        if status == PASS:
            status = NOT_VERIFIED
    else:
        code, _ = _git(cited_dir, "cat-file", "-t", cited_commit)
        if code != 0:
            notes.append("被引用提交不存在：%s" % cited_commit[:12])
            status = FAIL
        else:
            for artifact in entry.get("artifacts", []):
                sub_status, note = _check_artifact(cited_dir, cited_commit, artifact)
                notes.append(note)
                if sub_status == FAIL:
                    status = FAIL
                elif sub_status == NOT_VERIFIED and status == PASS:
                    status = NOT_VERIFIED

    return status, notes


def _self_test(doc: Dict[str, Any], repos_root: Optional[str]) -> int:
    """负向自检：拿一条真能核通的引用，把登记哈希改坏，应当变 FAIL。

    只在"至少有一条能 Pass"时才有意义；一条都核不动，就老老实实报 NOT_VERIFIED。
    """
    for entry in doc.get("citations", []):
        status, _ = check_entry(entry, repos_root)
        if status != PASS:
            continue
        broken = json.loads(json.dumps(entry))
        target = None
        for artifact in broken.get("artifacts", []):
            if artifact.get("kind") == "receipt_core":
                artifact["core_sha256"] = "0" * 64
                target = artifact
                break
            if artifact.get("kind") == "file":
                artifact["sha256"] = "0" * 64
                target = artifact
                break
        if target is None:
            continue
        status2, notes2 = check_entry(broken, repos_root)
        if status2 != FAIL:
            print("[selftest] FAIL：篡改 %s 后仍报 %s" % (broken.get("id"), status2))
            return 1
        detail = next((n for n in notes2 if "≠" in n), notes2[-1] if notes2 else "")
        print(
            "[selftest] PASS：篡改 %s 的 %s 后按预期变红（%s）"
            % (broken.get("id"), target.get("path"), detail)
        )
        return 0
    print("[selftest] NOT_VERIFIED：没有一条引用能在本机核通，负向自检无法成立")
    return 3


def main() -> int:
    parser = argparse.ArgumentParser(description="校验跨仓引用（不回落到猜测）")
    parser.add_argument("--check", action="store_true", help="执行校验（默认动作）")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="负向自检：篡改一条登记的哈希，必须变红",
    )
    parser.add_argument("--citations", default=CITATIONS_PATH, help="引用登记文件（JSON）")
    parser.add_argument(
        "--repos-root",
        default=os.path.dirname(REPO_ROOT),
        help="其他仓的检出所在目录（默认本仓的上一级）；找不到就报 NOT_VERIFIED",
    )
    parser.add_argument("--strict", action="store_true", help="NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args()

    if not os.path.isfile(args.citations):
        print("[citations] 找不到登记文件：%s" % args.citations, file=sys.stderr)
        return 2
    with open(args.citations, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("schema") != SCHEMA:
        print("[citations] schema 不符：%r" % doc.get("schema"), file=sys.stderr)
        return 2

    if args.self_test:
        return _self_test(doc, args.repos_root)

    entries = doc.get("citations", [])
    counts = {PASS: 0, FAIL: 0, NOT_VERIFIED: 0}
    for entry in entries:
        status, notes = check_entry(entry, args.repos_root)
        counts[status] += 1
        if not args.quiet:
            print("[%s] %s" % (status, entry.get("id", "<no id>")))
            for note in notes:
                print("      - %s" % note)

    print(
        "[citations] entries=%d pass=%d fail=%d not_verified=%d"
        % (len(entries), counts[PASS], counts[FAIL], counts[NOT_VERIFIED])
    )
    if counts[FAIL]:
        return 1
    if args.strict and counts[NOT_VERIFIED]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
