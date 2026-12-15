"""回执：规范化哈希、确定性、篡改检测。"""

from __future__ import annotations

import json

from conformance import receipt as receipt_mod


def test_canonical_json_is_sorted_and_compact():
    blob = receipt_mod.canonical_json({"b": 1, "a": [2, {"d": 4, "c": 3}]})
    assert blob == '{"a":[2,{"c":3,"d":4}],"b":1}'


def test_sha_obj_known_vector():
    # 与 ria-lint 的 sha_obj 同算法：sort_keys + ensure_ascii=False + 紧凑分隔符 + UTF-8
    assert receipt_mod.sha_obj({"k": "值"}) == receipt_mod.sha256_bytes(
        '{"k":"值"}'.encode("utf-8")
    )


def test_build_and_verify_roundtrip():
    core = {"engine": {"name": "conformance-kit", "version": "0.1.0"}, "checks": []}
    receipt = receipt_mod.build_receipt(
        core, generated_at="1970-01-01T00:00:00Z", input_path="x.ifc", command="cmd", cwd="."
    )
    assert receipt["schema"] == "conformance-kit/receipt/1"
    assert receipt["core_sha256"] == receipt_mod.sha_obj(core)
    assert receipt_mod.verify_receipt(receipt)["ok"]


def test_tamper_is_detected():
    core = {"checks": [{"check_id": "x", "status": "PASS"}]}
    receipt = receipt_mod.build_receipt(
        core, generated_at="1970-01-01T00:00:00Z", input_path="x", command="cmd", cwd="."
    )
    receipt["core"]["checks"][0]["status"] = "FAIL"
    result = receipt_mod.verify_receipt(receipt)
    assert not result["ok"]
    assert any("TAMPER" in issue for issue in result["issues"])


def test_envelope_fields_are_outside_core():
    core = {"a": 1}
    r1 = receipt_mod.build_receipt(core, generated_at="1970-01-01T00:00:00Z", input_path="x", command="c1", cwd=".")
    r2 = receipt_mod.build_receipt(core, generated_at="2026-12-15T00:00:00Z", input_path="y", command="c2", cwd="/tmp")
    assert r1["core_sha256"] == r2["core_sha256"]
    assert r1 != r2


def test_dump_is_deterministic(tmp_path):
    core = {"b": 2, "a": 1}
    receipt = receipt_mod.build_receipt(
        core, generated_at="1970-01-01T00:00:00Z", input_path="x", command="cmd", cwd="."
    )
    first = tmp_path / "a.json"
    second = tmp_path / "b.json"
    receipt_mod.dump_receipt(receipt, str(first))
    receipt_mod.dump_receipt(receipt, str(second))
    assert first.read_bytes() == second.read_bytes()
    loaded = json.loads(first.read_text(encoding="utf-8"))
    assert receipt_mod.verify_receipt(loaded)["ok"]
