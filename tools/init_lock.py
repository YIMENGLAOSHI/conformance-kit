#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给消费方生成 ``conformance.lock.json``：跑一遍、把哈希写进去，而不是手抄。

上一轮发出去的模板要人工做三件事：跑 kit、从回执里复制 64 位值、粘进 JSON。
手抄 64 位十六进制是最容易出错的一步（少一位、抄串行、抄成别的样例），
而错了的表现是"CI 红，但看不出为什么"。这个工具把那一步消掉：

    python tools/init_lock.py --entry midi-musicxml=data/music.xml
    python tools/init_lock.py --entry gxp-data-integrity=data/card.json --force

行为约定（都是为了不让人无意中改掉证据）：

- **已存在的锁不会被悄悄改写**：算出来的 core 与锁里不同、又没给 ``--force``，
  就报出差异并以 1 退出，锁文件一个字节都不动。
- **``--force`` 才写**：且会打印每一行"旧值 → 新值"，方便直接粘进提交信息。
- **``input`` 必须是相对路径**：绝对路径会泄露机器布局，也让锁换台机器就跑不了。
- **幂等**：算出来的值与锁完全一致时不重写文件（避免无意义的 mtime/空格变动）。
- **已提交的回执不被重写**：消费方的回执通常在库里，而回执的 ``generated_at`` 每次都不同。
  core 相同就保留原字节；core 变了才写新的——所以"跑一下看看"不会弄脏工作树。
- **工作树脏就不生成**：``conformance/``、``kits/``、``tools/`` 下有未提交改动时直接拒绝（退出码 2）。
  因为 ``pin.commit`` 的语义是"这串哈希是从这个提交算出来的"；脏的时候 core 来自"HEAD + 改动"，
  锁却会把 pin 写成 HEAD——之后干净检出上 ``--rerun`` 必然对不上，还会显示成"输入变了"。
  改文档/测试不算（不影响哈希），所以不拦。
- **被拒绝时工作树一个字节都不动**：所有计算先落在临时目录，只有决定要写了才落盘。

``pin`` 默认取当前 kit 检出：``git rev-parse HEAD`` 与 ``conformance.__version__``；
也可以 ``--pin-commit`` / ``--pin-version`` 手动指定。

退出码：0 成功（含"已是最新"）；1 有不一致且未加 ``--force``；2 用法或 I/O 错误。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import conformance as pkg  # noqa: E402
from conformance import receipt as receipt_mod  # noqa: E402
from conformance import run as run_mod  # noqa: E402

SCHEMA = "conformance-kit/lock/1"
DEFAULT_LOCK = "conformance.lock.json"
DEFAULT_RECEIPT_DIR = os.path.join("compliance", "receipts")


def _load_existing(path: str) -> Optional[Dict[str, Any]]:
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (ValueError, UnicodeDecodeError) as exc:
        print("[init-lock] 现有锁文件读不了（%s）；请先修好或换 --lock 路径" % exc, file=sys.stderr)
        raise SystemExit(2)


def _parse_entry(spec: str) -> Tuple[str, str]:
    if "=" not in spec:
        raise ValueError("--entry 需要 kit=input 形式，收到 %r" % spec)
    kit, path = spec.split("=", 1)
    kit, path = kit.strip(), path.strip()
    if not kit or not path:
        raise ValueError("--entry 的 kit 或 input 为空：%r" % spec)
    if os.path.isabs(path):
        raise ValueError(
            "--entry 的 input 必须是相对路径（绝对路径会泄露机器布局，换台机器也跑不了）：%r" % path
        )
    if not os.path.isfile(path):
        raise ValueError("input 不存在：%r" % path)
    return kit, path.replace(os.sep, "/")


def _default_receipt(kit: str, input_path: str, receipt_dir: str, pattern: str) -> str:
    """回执路径：``--receipt-pattern`` 里的 ``{kit}`` / ``{stem}`` 由这里填。

    模板默认 ``{kit}-{stem}.json``；但真实消费方的命名各不相同（实例：drug-line 用
    ``<stem>.receipt.json``，且回执早就提交在库里了）。硬编码一种命名会逼人家要么改历史、
    要么放弃锁，所以命名交给调用方。
    """
    stem = os.path.splitext(os.path.basename(input_path))[0]
    name = pattern.replace("{kit}", kit).replace("{stem}", stem)
    return os.path.join(receipt_dir, name).replace(os.sep, "/")


def _detect_pin() -> Tuple[str, str]:
    """当前 kit 检出的 sha 与版本；取不到 sha 就给空串（调用方决定是否报错）。"""
    sha = ""
    try:
        proc = subprocess.run(
            ["git", "-C", REPO_ROOT, "rev-parse", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        if proc.returncode == 0:
            sha = proc.stdout.decode().strip()
    except (OSError, subprocess.SubprocessError):
        sha = ""
    return sha, pkg.__version__


#: 决定 core 的那几个目录。改这些之外的（README、CHANGELOG、tests）不影响哈希。
CODE_DIRS = ("conformance", "kits", "tools")


def _dirty_code_paths(root: Optional[str] = None) -> List[str]:
    """工作树里**未提交的、会改 core 的**改动。

    为什么这不是洁癖：``pin.commit`` 的语义是"这串哈希是从这个提交算出来的"。工作树脏的时候，
    算出来的 core 来自"HEAD + 你的改动"，锁却会把 pin 写成 HEAD。之后任何人在干净检出上
    ``--rerun`` 都会对不上，而报出来的是"输入或 kit 版本变了"——**方向指错了**，查的人会去翻输入，
    翻很久才发现是生成锁那天没提交。

    只算 ``conformance/``、``kits/``、``tools/``：改文档不会改哈希，为这个拦人是噪音。
    未跟踪文件也算——新加的 ``kits/xxx/check.py`` 一样会进 core。
    """
    try:
        proc = subprocess.run(
            ["git", "-C", root or REPO_ROOT, "status", "--porcelain", "--untracked-files=all"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return []  # 不是 git 检出：这时 pin 本来就取不到，上面会先报错
    if proc.returncode != 0:
        return []
    paths = []
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        # 重命名是 "R  old -> new"，两侧都算
        for path in line[3:].strip().split(" -> "):
            path = path.strip().strip('"')
            if "__pycache__" in path or path.endswith(".pyc"):
                continue
            if path.split("/", 1)[0] in CODE_DIRS:
                paths.append(path)
    return paths


def _run_one(kit: str, input_path: str, receipt_path: str, tmpdir: str) -> Tuple[str, int, str]:
    """跑一次到**临时文件**，返回 (core_sha256, 退出码, 临时回执路径)。

    刻意不直接写 ``receipt_path``：消费方的回执通常已经提交在库里，
    而回执里的 ``generated_at`` 每次都不一样。先算、后决定要不要落盘，
    才能保证"被拒绝时工作树一个字节都没动"。
    """
    tmp_receipt = os.path.join(tmpdir, "receipt-%d.json" % (abs(hash((kit, input_path))) % 10**8))
    command = "python -m conformance.run --kit %s --input %s --receipt %s" % (
        kit, input_path, receipt_path
    )
    receipt, code = run_mod.run_kit(
        kit, input_path, tmp_receipt, command=command, quiet=True
    )
    core = receipt.get("core_sha256") or receipt_mod.sha_obj(receipt.get("core", {}))
    return core, code, tmp_receipt


def _existing_core(path: str) -> str:
    """已提交回执里写的 core_sha256；读不到就给空串。"""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return str(json.load(fh).get("core_sha256") or "")
    except (OSError, ValueError, UnicodeDecodeError):
        return ""


def _install_receipt(tmp_receipt: str, dest: str, core: str) -> bool:
    """把临时回执落到 dest；dest 已存在且 core 相同时一个字节都不动。"""
    if os.path.isfile(dest) and _existing_core(dest) == core:
        return False
    parent = os.path.dirname(dest)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(tmp_receipt, "rb") as src, open(dest, "wb") as dst:
        dst.write(src.read())
    return True


def _dumps(doc: Dict[str, Any]) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="生成/更新 conformance.lock.json（不手抄哈希）")
    parser.add_argument("--entry", action="append", required=True,
                        help="kit=input（可重复），input 用相对路径")
    parser.add_argument("--lock", default=DEFAULT_LOCK, help="锁文件路径（默认 conformance.lock.json）")
    parser.add_argument("--receipt-dir", default=DEFAULT_RECEIPT_DIR,
                        help="回执写到哪个目录（默认 compliance/receipts）")
    parser.add_argument("--receipt-pattern", default="{kit}-{stem}.json",
                        help="回执文件名模板，支持 {kit} 与 {stem}（默认 {kit}-{stem}.json）")
    parser.add_argument("--pin-commit", default="", help="钉的 kit 提交 sha（默认取当前检出 HEAD）")
    parser.add_argument("--pin-version", default="", help="钉的 kit 版本（默认取运行中的版本）")
    parser.add_argument("--repo", default="YIMENGLAOSHI/conformance-kit", help="kit 仓库 owner/name")
    parser.add_argument("--force", action="store_true", help="允许改写已有条目的 core（会打印旧值→新值）")
    parser.add_argument("--quiet", action="store_true", help="只打印总结")
    args = parser.parse_args(argv)

    try:
        pairs = [_parse_entry(spec) for spec in args.entry]
    except ValueError as exc:
        print("[init-lock] %s" % exc, file=sys.stderr)
        return 2

    existing = _load_existing(args.lock)
    if existing is not None and existing.get("schema") != SCHEMA:
        print("[init-lock] 现有锁的 schema 不符：%r" % existing.get("schema"), file=sys.stderr)
        return 2

    old_entries = {}
    if existing:
        for entry in existing.get("entries", []):
            old_entries[(entry.get("kit"), entry.get("input"))] = entry

    pin_commit = args.pin_commit or ""
    pin_version = args.pin_version or ""
    if not pin_commit or not pin_version:
        detected_sha, detected_version = _detect_pin()
        pin_commit = pin_commit or detected_sha
        pin_version = pin_version or detected_version
    if not pin_commit:
        print("[init-lock] 取不到当前检出 sha：请显式给 --pin-commit（钉 sha，不钉 tag）", file=sys.stderr)
        return 2
    if len(pin_commit) != 40:
        print("[init-lock] --pin-commit 必须是 40 位完整 sha，收到 %r" % pin_commit, file=sys.stderr)
        return 2

    dirty = _dirty_code_paths()
    if dirty:
        print("[init-lock] 拒绝生成锁：kit 工作树里有未提交的改动，且落在 %s/ 下："
              % "/、".join(CODE_DIRS), file=sys.stderr)
        for path in dirty[:10]:
            print("      - %s" % path, file=sys.stderr)
        if len(dirty) > 10:
            print("      - …共 %d 处" % len(dirty), file=sys.stderr)
        print("        这时算出的 core 来自「HEAD + 你的改动」，而锁会把 pin 写成 %s；"
              % pin_commit[:12], file=sys.stderr)
        print("        之后在干净检出上 --rerun 必然对不上，且会显示成'输入或 kit 版本变了'——"
              "方向是错的。", file=sys.stderr)
        print("        先提交，或 `git worktree add <目录> %s` 开一份干净检出再跑。" % pin_commit,
              file=sys.stderr)
        return 2

    computed: List[Dict[str, Any]] = []
    pending: List[Tuple[str, str, str]] = []  # (临时回执, 目标路径, core)
    changed: List[Tuple[str, str, str]] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for kit, input_path in pairs:
            old = old_entries.get((kit, input_path))
            receipt_path = (old or {}).get("receipt") or _default_receipt(
                kit, input_path, args.receipt_dir, args.receipt_pattern
            )
            core, code, tmp_receipt = _run_one(kit, input_path, receipt_path, tmpdir)
            entry = {
                "kit": kit,
                "input": input_path,
                "receipt": receipt_path,
                "core_sha256": core,
            }
            if old and old.get("note"):
                entry["note"] = old["note"]
            computed.append(entry)
            pending.append((tmp_receipt, receipt_path, core))
            if old and old.get("core_sha256") != core:
                changed.append((kit, old.get("core_sha256", ""), core))
            if not args.quiet:
                print("[run] %-20s %-32s core=%s exit=%d" % (kit, input_path, core[:16], code))

        # 保留锁里本次没提到的条目（消费方可能有多个 kit 的输入，一次只跑其中几个）
        kept = [e for (k, i), e in old_entries.items() if (k, i) not in {(c["kit"], c["input"]) for c in computed}]
        entries = kept + computed

        if changed and not args.force:
            print("[init-lock] FAIL 以下条目的 core 与锁里不同（未加 --force，锁与回执都未改动）：")
            for kit, before, after in changed:
                print("      - %-20s %s → %s" % (kit, before[:16] or "(新增)", after[:16]))
            print("       理由说清后再跑 --force；不要为了让它绿而改锁。")
            return 1

        doc = {
            "schema": SCHEMA,
            "pin": {"repo": args.repo, "commit": pin_commit, "version": pin_version},
            "entries": entries,
        }
        text = _dumps(doc)

        written = 0
        if existing is not None:
            with open(args.lock, "r", encoding="utf-8") as fh:
                before_text = fh.read()
            if before_text == text:
                print("[init-lock] OK 锁已是最新（%d 条），未重写文件" % len(entries))
                return 0

        # 到这一步才落盘：先回执（已提交且 core 相同的，一个字节都不动），再锁。
        for tmp_receipt, dest, core in pending:
            if _install_receipt(tmp_receipt, dest, core):
                written += 1

        with open(args.lock, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    if changed:
        print("[init-lock] OK 已更新 %d 条（--force，新写回执 %d 份）：" % (len(changed), written))
        for kit, before, after in changed:
            print("      - %-20s %s → %s" % (kit, before[:16] or "(新增)", after[:16]))
    else:
        print("[init-lock] OK 写入 %s（%d 条，新写回执 %d 份）" % (args.lock, len(entries), written))
    print("[init-lock] pin %s @ %s（%s）" % (args.repo, pin_commit[:12], pin_version))
    return 0


if __name__ == "__main__":
    sys.exit(main())
