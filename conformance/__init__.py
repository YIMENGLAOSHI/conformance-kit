"""conformance-kit —— 跨领域「标准即代码」符合性工具包。

零第三方依赖（仅 Python 标准库）。入口：``python -m conformance.run``。

边界：本工具包不是认证机构，不给出法律或认证结论；只有已核到公开原文的条款
（``verification = verified``）才允许产出 PASS/FAIL，其余一律 NOT_VERIFIED。
"""

from __future__ import annotations

from .console import harden_streams as _harden_streams

# 所有入口（CLI、tools/、kits/*/check.py）都会导入本包，在这里统一兜住
# Windows 非 UTF-8 标准输出导致的 UnicodeEncodeError（详见 conformance/console.py）。
_harden_streams()

__version__ = "0.1.0"
ENGINE_NAME = "conformance-kit"
RECEIPT_SCHEMA = "conformance-kit/receipt/1"
CATALOG_SCHEMA = "conformance-kit/catalog/1"

BOUNDARY = (
    "本回执由 conformance-kit 自动生成，只记录本工具对所列条款可机器检查子集的判定；"
    "不构成认证、不构成审计结论、不构成法律意见。"
)

__all__ = [
    "__version__",
    "ENGINE_NAME",
    "RECEIPT_SCHEMA",
    "CATALOG_SCHEMA",
    "BOUNDARY",
]
