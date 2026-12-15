"""pytest 公共夹具。

约定：需要外部依赖（如 PyYAML）的用例在依赖缺失时 **skip**，并在 skip 原因里写
``NOT_VERIFIED``——跳过不等于通过。
"""

from __future__ import annotations

import os
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

KITS_DIR = os.path.join(REPO_ROOT, "kits")


@pytest.fixture(scope="session")
def repo_root() -> str:
    return REPO_ROOT


@pytest.fixture(scope="session")
def catalog():
    from conformance import catalog as catalog_mod

    return catalog_mod.load_catalog()


def sample_path(kit_id: str, name: str) -> str:
    return os.path.join(KITS_DIR, kit_id, "samples", name)


def expected_path(kit_id: str, name: str) -> str:
    return os.path.join(KITS_DIR, kit_id, "expected", name + ".receipt.json")
