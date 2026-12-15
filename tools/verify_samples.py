#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""复算三个 kit 的样例，并断言回执确定性。

做三件事（每个样例）：

1. 用固定时间戳跑两次，断言两份回执**逐字节一致**（确定性）；
2. 与已提交的 ``kits/<kit>/expected/<sample>.receipt.json`` 逐字节比对（可复算）；
3. 独立重算 ``core_sha256``（不依赖写入路径），并断言退出码与汇总一致。

用法::

    python tools/verify_samples.py            # 校验（CI 用）
    python tools/verify_samples.py --write    # 重新生成期望输出（作者用）

期望输出是**脚本生成物**，禁止手写表体。回执时间戳固定为 ``1970-01-01T00:00:00Z``，
``command`` 与 ``cwd`` 归一化为仓内相对形式，使期望文件与机器无关。

退出码：0 全部一致；1 存在不一致；2 用法或 I/O 错误。
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from conformance import receipt as receipt_mod  # noqa: E402
from conformance import run as run_mod  # noqa: E402
from conformance.kits import kit_ids  # noqa: E402

FIXED_GENERATED_AT = "1970-01-01T00:00:00Z"
KITS_DIR = os.path.join(REPO_ROOT, "kits")


def _samples(kit_id: str) -> List[str]:
    sample_dir = os.path.join(KITS_DIR, kit_id, "samples")
    if not os.path.isdir(sample_dir):
        return []
    out = []
    for name in sorted(os.listdir(sample_dir)):
        if name.endswith(".meta.json"):
            continue
        if os.path.isfile(os.path.join(sample_dir, name)):
            out.append(name)
    return out


def _expected_path(kit_id: str, sample: str) -> str:
    return os.path.join(KITS_DIR, kit_id, "expected", sample + ".receipt.json")


def _canonical_command(kit_id: str, rel_input: str, rel_receipt: str) -> str:
    return "python -m conformance.run --kit %s --input %s --receipt %s" % (kit_id, rel_input, rel_receipt)


def _run_once(kit_id: str, rel_input: str, out_path: str, rel_canonical_receipt: str) -> Tuple[Dict, int]:
    """跑一次样例。

    ``out_path`` 是本次实际写盘位置；回执里记录的 ``command`` 固定为指向期望输出的规范命令，
    这样两次运行的回执才能逐字节一致。
    """
    return run_mod.run_kit(
        kit_id,
        rel_input,
        out_path,
        generated_at=FIXED_GENERATED_AT,
        command=_canonical_command(kit_id, rel_input, rel_canonical_receipt),
        cwd=".",
        quiet=True,
    )


def _expected_exit_code(summary: Dict[str, int]) -> int:
    return 1 if summary["fail"] else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="复算样例并断言回执确定性")
    parser.add_argument("--write", action="store_true", help="重新生成期望输出")
    parser.add_argument("--kit", help="只处理某个 kit")
    args = parser.parse_args(argv)

    kits = [args.kit] if args.kit else kit_ids()
    problems: List[str] = []
    checked = 0

    os.chdir(REPO_ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        for kit_id in kits:
            for sample in _samples(kit_id):
                rel_input = os.path.join("kits", kit_id, "samples", sample).replace(os.sep, "/")
                rel_expected = os.path.relpath(_expected_path(kit_id, sample), REPO_ROOT).replace(os.sep, "/")
                checked += 1
                out_a = os.path.join(tmp, "a.json")
                out_b = os.path.join(tmp, "b.json")
                receipt_a, code_a = _run_once(kit_id, rel_input, out_a, rel_expected)
                receipt_b, code_b = _run_once(kit_id, rel_input, out_b, rel_expected)

                if not filecmp.cmp(out_a, out_b, shallow=False):
                    problems.append("%s/%s: 两次运行回执不逐字节一致（不具确定性）" % (kit_id, sample))
                if code_a != code_b:
                    problems.append("%s/%s: 两次运行退出码不一致（%d / %d）" % (kit_id, sample, code_a, code_b))

                verify = receipt_mod.verify_receipt(receipt_a)
                if not verify["ok"]:
                    problems.append("%s/%s: core_sha256 不可复算：%s" % (kit_id, sample, verify["issues"]))

                expected_code = _expected_exit_code(receipt_a["core"]["summary"])
                if code_a != expected_code:
                    problems.append(
                        "%s/%s: 退出码 %d 与汇总不符（FAIL=%d 应为 %d）"
                        % (kit_id, sample, code_a, receipt_a["core"]["summary"]["fail"], expected_code)
                    )

                if args.write:
                    os.makedirs(os.path.dirname(os.path.join(REPO_ROOT, rel_expected)), exist_ok=True)
                    with open(out_a, "rb") as src, open(os.path.join(REPO_ROOT, rel_expected), "wb") as dst:
                        dst.write(src.read())
                    print("wrote %s" % rel_expected)
                    continue

                expected_abs = os.path.join(REPO_ROOT, rel_expected)
                if not os.path.exists(expected_abs):
                    problems.append("%s/%s: 缺少期望输出 %s" % (kit_id, sample, rel_expected))
                    continue
                if not filecmp.cmp(out_a, expected_abs, shallow=False):
                    problems.append("%s/%s: 复算结果与期望输出不一致（%s）" % (kit_id, sample, rel_expected))
                    with open(expected_abs, "r", encoding="utf-8") as fh:
                        expected_receipt = json.load(fh)
                    if expected_receipt.get("core_sha256") != receipt_a["core_sha256"]:
                        problems.append(
                            "%s/%s: core_sha256 期望 %s，实际 %s"
                            % (kit_id, sample, str(expected_receipt.get("core_sha256"))[:12], receipt_a["core_sha256"][:12])
                        )

                summary = receipt_a["core"]["summary"]
                print(
                    "[verify_samples] %-20s %-36s PASS=%-3d FAIL=%-3d NOT_VERIFIED=%-3d core=%s"
                    % (
                        kit_id,
                        sample,
                        summary["pass"],
                        summary["fail"],
                        summary["not_verified"],
                        receipt_a["core_sha256"][:16],
                    )
                )

    if problems:
        for problem in problems:
            print("[verify_samples] FAIL %s" % problem)
        return 1
    print("[verify_samples] OK samples=%d%s" % (checked, "（已重写期望输出）" if args.write else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
