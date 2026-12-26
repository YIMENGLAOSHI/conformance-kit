# -*- coding: utf-8 -*-
"""deed-quota kit 的单元判例：合成卡片的三条款状态逐一钉死。"""

from __future__ import annotations

import os

from conformance import run as run_mod
from conformance.result import FAIL, NOT_VERIFIED, PASS

KITS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kits", "deed-quota"
)


def _statuses(sample: str):
    path = os.path.join(KITS_DIR, "samples", sample)
    receipt, _code = run_mod.run_kit(
        "deed-quota", path, None,
        generated_at="1970-01-01T00:00:00Z", command="pytest", quiet=True,
    )
    return {
        f["check_id"]: f["status"]
        for f in receipt["core"]["checks"]
        if f["check_id"].startswith("dq.")
    }


def test_card_ok_all_pass():
    st = _statuses("card_ok.json")
    assert st["dq.ground_field"] == PASS
    assert st["dq.ground_lossless"] == PASS
    assert st["dq.r4_claim"] == PASS


def test_card_no_subject_vacuous():
    st = _statuses("card_no_subject.json")
    assert st["dq.ground_field"] == PASS
    assert st["dq.ground_lossless"] == PASS
    assert st["dq.r4_claim"] == PASS


def test_card_missing_ground_fails():
    st = _statuses("card_missing_ground.json")
    assert st["dq.ground_field"] == FAIL
    assert st["dq.ground_lossless"] == PASS
    assert st["dq.r4_claim"] == PASS


def test_card_r4_claim_fails_only_r4():
    st = _statuses("card_r4_claim.json")
    assert st["dq.ground_field"] == PASS
    assert st["dq.ground_lossless"] == PASS
    assert st["dq.r4_claim"] == FAIL


def test_broken_input_not_verified():
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        fh.write("{not json")
        path = fh.name
    try:
        receipt, code = run_mod.run_kit(
            "deed-quota", path, None,
            generated_at="1970-01-01T00:00:00Z", command="pytest", quiet=True,
        )
        st = {
            f["check_id"]: f["status"]
            for f in receipt["core"]["checks"]
            if f["check_id"].startswith("dq.")
        }
        assert all(v == NOT_VERIFIED for v in st.values())
        assert code == 0
    finally:
        os.unlink(path)
