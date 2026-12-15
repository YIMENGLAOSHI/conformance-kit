#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gxp-data-integrity kit 的可执行入口（不构成认证）。

等价于统一 CLI::

    python -m conformance.run --kit gxp-data-integrity --input <path> --receipt <out.json>

本文件只做参数转发；判定逻辑在 ``conformance/kits/gxp_data_integrity.py``，
条款来源在 ``standards/catalog.yaml``。退出码：0 没有 FAIL；1 至少一项 FAIL；
2 用法或 I/O 错误；3 仅在 ``--strict`` 下（没有 FAIL 但存在 NOT_VERIFIED）。
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from conformance import run as run_mod  # noqa: E402

KIT_ID = "gxp-data-integrity"


def main(argv: Optional[List[str]] = None) -> int:
    args_list = list(argv) if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(
        prog="python kits/%s/check.py" % KIT_ID,
        description="%s kit 检查入口（只判条款可机器检查子集，不构成认证）" % KIT_ID,
    )
    parser.add_argument("--input", required=True, help="被检查的输入文件")
    parser.add_argument("--receipt", help="回执输出路径（JSON）")
    parser.add_argument("--generated-at", help="固定回执时间戳（ISO-8601）")
    parser.add_argument("--strict", action="store_true", help="存在 NOT_VERIFIED 时退出码为 3")
    parser.add_argument("--quiet", action="store_true", help="只写回执，不打印逐项结果")
    args = parser.parse_args(args_list)
    command = "python kits/%s/check.py %s" % (KIT_ID, " ".join(args_list))
    try:
        _receipt, code = run_mod.run_kit(
            KIT_ID,
            args.input,
            args.receipt,
            generated_at=args.generated_at,
            strict=args.strict,
            command=command,
            quiet=args.quiet,
        )
    except (OSError, ValueError, KeyError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
