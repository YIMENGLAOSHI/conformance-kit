"""ifc-iso19650 kit：实体索引完整性与三个样例 + 团队产物上的判定。"""

from __future__ import annotations

import json
import os

from conftest import sample_path

from conformance import run as run_mod

KIT = "ifc-iso19650"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE_PATH = os.path.join(REPO_ROOT, "kits", KIT, "schema", "ifc4_add2_tc1_entities.json")
PINNED_EXP_SHA = "a3e46d39a85c2b683e7167572165d74b4ff6f8ef7e7c1e7f314a4980a63c9edb"


def run(name):
    receipt, code = run_mod.run_kit(
        KIT, sample_path(KIT, name), None, generated_at="1970-01-01T00:00:00Z", quiet=True
    )
    return receipt, code


def statuses(receipt):
    return {entry["check_id"]: entry["status"] for entry in receipt["core"]["checks"]}


def reasons(receipt):
    return {entry["check_id"]: entry.get("reason") for entry in receipt["core"]["checks"]}


def test_entity_table_integrity():
    with open(TABLE_PATH, "r", encoding="utf-8") as fh:
        table = json.load(fh)
    assert table["source"]["sha256"] == PINNED_EXP_SHA
    assert table["source"]["schema_name"] == "IFC4"
    assert table["entity_count"] == len(table["entities"])
    entities = table["entities"]
    assert entities["IFCPROJECT"]["attrs"] == [
        "GlobalId",
        "OwnerHistory?",
        "Name?",
        "Description?",
        "ObjectType?",
        "LongName?",
        "Phase?",
        "RepresentationContexts?",
        "UnitsInContext?",
    ]
    assert entities["IFCRELAGGREGATES"]["attrs"][4:] == ["RelatingObject", "RelatedObjects"]
    assert entities["IFCGEOMETRICREPRESENTATIONCONTEXT"]["attrs"][2:] == [
        "CoordinateSpaceDimension",
        "Precision?",
        "WorldCoordinateSystem",
        "TrueNorth?",
    ]
    assert entities["IFCSIUNIT"]["attrs"] == ["Dimensions*", "UnitType", "Prefix?", "Name"]
    assert entities["IFCDIRECTION"]["attrs"] == ["DirectionRatios"]
    assert entities["IFCROOT"]["abstract"] is True
    assert entities["IFCROOT"]["unique"] == ["UR1"]


def test_minimal_sample_all_machine_checks_pass():
    receipt, code = run("minimal_ok.ifc")
    st = statuses(receipt)
    assert code == 0
    assert receipt["core"]["summary"]["fail"] == 0
    for check_id, status in st.items():
        if check_id in ("ifc.step_encoding", "ifc.guid_charset"):
            assert status == "NOT_VERIFIED", check_id
        elif check_id.startswith("ifc."):
            assert status == "PASS", check_id
    assert reasons(receipt)["ifc.step_encoding"] == "clause_unverified"
    assert receipt["core"]["evidence"]["level"] == "executed"  # 合成夹具上限


def test_violations_sample_fails_exactly_the_intended_checks():
    receipt, code = run("violations.ifc")
    st = statuses(receipt)
    failed = sorted(cid for cid, status in st.items() if status == "FAIL")
    assert code == 1
    assert failed == [
        "ifc.aggregate_no_self_reference",
        "ifc.context_north2d",
        "ifc.guid_length",
        "ifc.guid_unique",
        "ifc.project_correct_context",
        "ifc.project_has_name",
        "ifc.project_no_decomposition",
        "ifc.single_project",
        "ifc.spatial_decomposition",
        "ifc.unit_assignment",
    ]
    assert st["ifc.context_same_wcs"] == "PASS"


def test_team_artifact_reports_two_real_gaps():
    receipt, code = run("team_ai_revit_mecha_room.ifc")
    st = statuses(receipt)
    failed = sorted(cid for cid, status in st.items() if status == "FAIL")
    assert code == 1
    assert failed == ["ifc.context_north2d", "ifc.spatial_decomposition"]
    assert receipt["core"]["input"]["synthetic"] is False
    assert receipt["core"]["evidence"]["level"] == "machine_checked"
    assert st["ifc.guid_length"] == "PASS"
    assert st["ifc.guid_unique"] == "PASS"


def test_unsupported_schema_is_never_decided():
    receipt, code = run("unsupported_ifc4x3.ifc")
    st = statuses(receipt)
    assert code == 0
    assert set(st.values()) == {"NOT_VERIFIED"}
    machine = {cid: reason for cid, reason in reasons(receipt).items() if cid.startswith("ifc.")}
    # 已核条款的检查项必须全部是 unsupported；未核条款的观测项仍是 clause_unverified
    assert machine["ifc.guid_length"] == "unsupported"
    assert machine["ifc.unit_assignment"] == "unsupported"
    assert machine["ifc.step_encoding"] == "clause_unverified"
    assert machine["ifc.guid_charset"] == "unsupported"
    assert set(machine.values()) <= {"unsupported", "clause_unverified"}


def test_receipt_records_standard_and_clause_provenance():
    receipt, _ = run("minimal_ok.ifc")
    core = receipt["core"]
    standard_ids = {s["id"] for s in core["standards"]}
    assert {"ifc4-add2-tc1", "iso-10303-21", "iso-19650-1-2018", "iso-19650-2-2018"} <= standard_ids
    clause_ids = {c["id"] for c in core["clauses"]}
    assert "IFC4-GUID-LENGTH" in clause_ids
    assert "ISO19650-2-M-PROCESS" in clause_ids
    assert core["catalog"]["schema"] == "conformance-kit/catalog/1"
    assert any("ISO 10303-21" in d for d in core["disclosures"])
