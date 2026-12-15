"""gxp-data-integrity kit：合规 / 违规 / 缺证据 / 团队产物投影四类样例。"""

from __future__ import annotations

from conftest import sample_path

from conformance import run as run_mod

KIT = "gxp-data-integrity"


def run(name):
    receipt, code = run_mod.run_kit(
        KIT, sample_path(KIT, name), None, generated_at="1970-01-01T00:00:00Z", quiet=True
    )
    return receipt, code


def statuses(receipt):
    return {entry["check_id"]: entry["status"] for entry in receipt["core"]["checks"]}


def reasons(receipt):
    return {entry["check_id"]: entry.get("reason") for entry in receipt["core"]["checks"]}


def test_ok_card_passes_every_machine_check():
    receipt, code = run("card_ok.json")
    st = statuses(receipt)
    machine = {cid: status for cid, status in st.items() if cid.startswith("gxp.")}
    assert code == 0
    assert len(machine) == 30
    assert set(machine.values()) == {"PASS"}
    manual = [cid for cid in st if not cid.startswith("gxp.")]
    assert len(manual) == 16
    assert all(st[cid] == "NOT_VERIFIED" for cid in manual)


def test_violations_card_fails_every_machine_check():
    receipt, code = run("card_violations.json")
    st = statuses(receipt)
    machine = {cid: status for cid, status in st.items() if cid.startswith("gxp.")}
    assert code == 1
    assert set(machine.values()) == {"FAIL"}
    assert receipt["core"]["summary"]["fail"] == 30


def test_missing_evidence_is_not_verified_not_fail():
    receipt, code = run("card_missing_evidence.json")
    st = statuses(receipt)
    rs = reasons(receipt)
    assert code == 0
    assert set(st.values()) == {"NOT_VERIFIED"}
    assert rs["gxp.a11_builtin_checks"] == "not_applicable"
    assert rs["gxp.p11_audit_trail"] == "input_missing"
    assert rs["gxp.p11_sig_name"] == "input_missing"


def test_team_projection_is_a_gap_report():
    receipt, code = run("card_team_drug_line_projection.json")
    core = receipt["core"]
    assert code == 0
    assert core["summary"]["pass"] == 0
    assert core["summary"]["fail"] == 0
    assert core["input"]["meta"]["source"]["repo"] == "yimeng2026/drug-line"
    assert core["input"]["synthetic"] is True
    assert core["evidence"]["level"] == "executed"


def test_receipt_records_regulatory_provenance():
    receipt, _ = run("card_ok.json")
    core = receipt["core"]
    standard_ids = {s["id"] for s in core["standards"]}
    assert standard_ids == {"us-21cfr11", "us-21cfr211", "eu-gmp-annex11", "fda-di-guidance-2018"}
    clause = next(c for c in core["clauses"] if c["id"] == "P11-11.10e-AUDIT-TRAIL")
    assert clause["verification"] == "verified"
    assert clause["quote"].startswith("Use of secure, computer-generated, time-stamped audit trails")
    assert any("nonbinding" in d for d in core["disclosures"])
