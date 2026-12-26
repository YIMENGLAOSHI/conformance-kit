"""kits —— 三个域的可执行 kit 注册表。

每个 kit 模块暴露：``KIT_ID`` / ``KIT_VERSION`` / ``ARTIFACT_KIND`` / ``MESSAGES_PATH`` /
``DISCLOSURES``，并用 ``conformance.result.check`` 登记机器检查项。
"""

from __future__ import annotations

from types import ModuleType
from typing import Dict, List

from . import deed_quota, gxp_data_integrity, ifc_iso19650, midi_musicxml

KITS: Dict[str, ModuleType] = {
    mod.KIT_ID: mod for mod in (ifc_iso19650, gxp_data_integrity, midi_musicxml, deed_quota)
}

__all__ = ["KITS", "get_kit", "kit_ids"]


def kit_ids() -> List[str]:
    return sorted(KITS)


def get_kit(kit_id: str) -> ModuleType:
    try:
        return KITS[kit_id]
    except KeyError as exc:
        raise KeyError("unknown kit %r (known: %s)" % (kit_id, ", ".join(kit_ids()))) from exc
