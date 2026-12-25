"""receipt —— 确定性符合性回执。

约定（对齐 ria-lint 的做法）：

* ``core`` 只包含可复算的内容（工具版本、目录哈希、标准与条款、输入哈希、逐项结果、
  汇总、证据等级、披露项），**不含时间戳与路径**；
* ``core_sha256`` = sha256(canonical_json(core))，canonical_json 与 ria-lint 的
  ``sha_obj`` 同算法（``sort_keys=True``、``ensure_ascii=False``、紧凑分隔符、UTF-8）；
* 时间戳、输入路径、命令行与工作目录放在 core 之外，写进外层信封。

因此同一输入重跑必然得到同一个 ``core_sha256``；固定 ``generated_at`` 后整份回执
逐字节一致。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from . import BOUNDARY, RECEIPT_SCHEMA

__all__ = [
    "canonical_json",
    "sha_obj",
    "sha256_bytes",
    "build_receipt",
    "verify_receipt",
    "dump_receipt",
]


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha_obj(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_receipt(
    core: Dict[str, Any],
    *,
    generated_at: str,
    input_path: str,
    command: str,
    cwd: str,
) -> Dict[str, Any]:
    return {
        "schema": RECEIPT_SCHEMA,
        "core": core,
        "core_sha256": sha_obj(core),
        "generated_at": generated_at,
        "input_path": input_path,
        "command": command,
        "cwd": cwd,
        "boundary": BOUNDARY,
    }


def verify_receipt(receipt: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(receipt, dict) or "core" not in receipt or "core_sha256" not in receipt:
        return {"ok": False, "issues": ["not a conformance-kit receipt"]}
    issues = []
    if receipt.get("schema") != RECEIPT_SCHEMA:
        issues.append("unexpected receipt schema %r" % receipt.get("schema"))
    actual = sha_obj(receipt["core"])
    claimed = receipt.get("core_sha256")
    if actual != claimed:
        issues.append(
            "RECEIPT TAMPER: core hashes to %s, receipt claims %s"
            % (actual[:12], str(claimed)[:12])
        )
    return {"ok": not issues, "expected": claimed, "actual": actual, "issues": issues}


def dump_receipt(receipt: Dict[str, Any], path: str) -> None:
    # newline="\n"：默认文本模式在 Windows 会把 \n 翻成 \r\n，使同一份回执在两个平台
    # 写出不同字节，"逐字节一致"就不成立了。回执是字节级产物，写入必须与平台无关。
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True))
        fh.write("\n")
