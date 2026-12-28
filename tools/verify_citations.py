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
   与登记值比对。产物可自带 ``commit`` 覆盖条目级 ``cited_commit``——同一个样例在
   两个版本下有两串哈希，只有这样才能把两串都登记、都核。

只用 ``git cat-file``，**不联网**：被引用方若不是本地检出，就报 ``NOT_VERIFIED``，
不猜、不降级成通过。

用法::

    python tools/verify_citations.py --check
    python tools/verify_citations.py --check --repos-root ..        # 兄弟仓检出所在目录
    python tools/verify_citations.py --check --strict               # NOT_VERIFIED 也视为失败
    python tools/verify_citations.py --scan                         # 扫文档，找没登记的哈希
    python tools/verify_citations.py --scan --strict-scan           # 有未登记的就报错

``--scan`` 补的是另一半短板：登记表靠人维护，**没登记的引用等于看不见**。扫描把
``*.md`` 里所有 64 位十六进制串挑出来，减去已登记值与 ``external`` 白名单，剩下的
就是"有人写下一串哈希、却没有任何东西在核它"。白名单只对仓内确实无法复算的外部
输入开放（上游标准源文件等），且必须写明理由；``status=UNRESOLVED`` 的另算一类，
因为它连"是什么"都还没弄清。

射程只有 ``*.md``——这是有意的：md 里是人手写下的断言，而 ``kits/*/expected/`` 那种
**生成**出来的回执，核它的方式是重算并逐字节比对，不该靠扫描。非 md 文件里的哈希由
``tests/test_hash_coverage.py`` 逐一认领：每个带哈希的非 md 文件要么登记进本表，要么在
那张归属表里写清归哪个工具核；孤儿回执（没有对应样例）另判。这样"新加一个带哈希的 json"
不会悄悄滑过去。

退出码：0 无 FAIL；1 存在 FAIL；2 用法或 I/O 错误；3 仅 ``--strict`` 且存在 NOT_VERIFIED，
或仅 ``--strict-scan`` 且存在未登记哈希。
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

from conformance import receipt as receipt_mod  # noqa: E402

CITATIONS_PATH = os.path.join(REPO_ROOT, "citations.json")
SCHEMA = "conformance-kit/citations/1"

PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"

HEX64 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")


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


def _is_shallow(repo_dir: str) -> bool:
    code, out = _git(repo_dir, "rev-parse", "--is-shallow-repository")
    return code == 0 and out.strip() == b"true"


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
        for artifact in entry.get("artifacts", []):
            # 一条引用里的产物可以来自不同提交：同一个样例在两个版本下有两串哈希，
            # 想同时登记就得让每个产物自带 commit。没写的退回条目级 cited_commit。
            commit = artifact.get("commit") or cited_commit
            if not commit:
                notes.append(
                    "%s 既没有条目级 cited_commit，也没有产物级 commit → 无从核对"
                    % artifact.get("path", "")
                )
                status = FAIL
                continue
            code, _ = _git(cited_dir, "cat-file", "-t", commit)
            if code != 0:
                if _is_shallow(cited_dir):
                    # 浅克隆里老提交本来就不在：这是本地取样不全，不是引用写错。
                    # 报 NOT_VERIFIED 并给出补齐命令，别让人以为引用坏了。
                    notes.append(
                        "被引用提交不在浅克隆里：%s（git fetch origin %s 可补齐）"
                        % (commit[:12], commit)
                    )
                    if status == PASS:
                        status = NOT_VERIFIED
                else:
                    notes.append("被引用提交不存在：%s" % commit[:12])
                    status = FAIL
                continue

            sub_status, note = _check_artifact(cited_dir, commit, artifact)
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


def _known_hashes(doc: Dict[str, Any]) -> Tuple[Set[str], Set[str], Set[str]]:
    """收集三类已知哈希：已登记、外部白名单、外部未解决。"""
    registered: Set[str] = set()
    for entry in doc.get("citations", []):
        needle = entry.get("consumer_must_contain")
        if needle:
            registered.add(needle.lower())
        for artifact in entry.get("artifacts", []):
            for key in ("sha256", "core_sha256"):
                value = artifact.get(key)
                if value:
                    registered.add(value.lower())

    external: Set[str] = set()
    unresolved: Set[str] = set()
    for item in doc.get("external", []):
        value = (item.get("sha256") or "").lower()
        if not value:
            continue
        if item.get("status") == "UNRESOLVED":
            unresolved.add(value)
        else:
            external.add(value)
    return registered, external, unresolved


def _iter_markdown(roots: Iterable[str]) -> Iterable[str]:
    for root in roots:
        if os.path.isfile(root) and root.lower().endswith(".md"):
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "__pycache__"}]
            for name in sorted(filenames):
                if name.lower().endswith(".md"):
                    yield os.path.join(dirpath, name)


def scan(doc: Dict[str, Any], roots: List[str], quiet: bool) -> int:
    """扫文档里的 64 位哈希，报出既没登记、也不在白名单里的那些。"""
    registered, external, unresolved = _known_hashes(doc)
    files = 0
    seen: Set[str] = set()
    unregistered: List[Tuple[str, str]] = []
    hit_registered = 0
    hit_external = 0
    hit_unresolved = 0

    for path in _iter_markdown(roots):
        files += 1
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", "replace")
        for match in HEX64.finditer(text):
            value = match.group(0).lower()
            seen.add(value)
            if value in registered:
                hit_registered += 1
            elif value in external:
                hit_external += 1
            elif value in unresolved:
                hit_unresolved += 1
            else:
                try:
                    rel = os.path.relpath(path, REPO_ROOT)
                except ValueError:
                    # Windows 上跨盘符（C: 与 D:）时 relpath 会抛 ValueError；
                    # 扫描根可以在别处，这不是错误，退回绝对路径即可。
                    rel = path
                rel = rel.replace(os.sep, "/")
                unregistered.append((rel, value))

    if not quiet:
        for rel, value in unregistered:
            print("[scan] %s: 未登记 %s" % (rel, value))
    print(
        "[scan] files=%d hashes=%d registered=%d external=%d unresolved=%d unregistered=%d"
        % (
            files,
            len(seen),
            hit_registered,
            hit_external,
            hit_unresolved,
            len(unregistered),
        )
    )
    return 1 if unregistered else 0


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
    parser.add_argument(
        "--scan",
        action="store_true",
        help="扫文档里的 64 位哈希，报出没登记的那些（补'看不见的引用'这半边）",
    )
    parser.add_argument(
        "--scan-path",
        action="append",
        default=None,
        help="扫描根目录（可重复；默认本仓）",
    )
    parser.add_argument(
        "--strict-scan",
        action="store_true",
        help="存在未登记哈希时退出码为 3（配合 --scan）",
    )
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

    if args.scan:
        roots = args.scan_path or [REPO_ROOT]
        code = scan(doc, roots, args.quiet)
        if code and not args.strict_scan:
            return 0
        return 3 if code else 0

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
