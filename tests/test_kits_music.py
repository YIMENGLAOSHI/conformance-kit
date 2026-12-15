"""midi-musicxml kit：MusicXML 4.0 XSD 子集检查与 SMF 观测。"""

from __future__ import annotations

from conftest import sample_path

from conformance import run as run_mod

KIT = "midi-musicxml"


def run(name):
    receipt, code = run_mod.run_kit(
        KIT, sample_path(KIT, name), None, generated_at="1970-01-01T00:00:00Z", quiet=True
    )
    return receipt, code


def statuses(receipt):
    return {entry["check_id"]: entry["status"] for entry in receipt["core"]["checks"]}


def reasons(receipt):
    return {entry["check_id"]: entry.get("reason") for entry in receipt["core"]["checks"]}


def entries(receipt):
    return {entry["check_id"]: entry for entry in receipt["core"]["checks"]}


def test_minimal_partwise_passes_all_musicxml_checks():
    receipt, code = run("minimal_ok.musicxml")
    st = statuses(receipt)
    assert code == 0
    musicxml = {cid: s for cid, s in st.items() if cid.startswith("music.") and not cid.startswith("music.smf")}
    assert len(musicxml) == 12
    assert set(musicxml.values()) == {"PASS"}
    assert all(reasons(receipt)[cid] == "not_applicable" for cid in st if cid.startswith("music.smf"))


def test_timewise_passes():
    receipt, code = run("timewise.musicxml")
    st = statuses(receipt)
    assert code == 0
    assert st["music.root_element"] == "PASS"
    assert st["music.part_measures"] == "PASS"
    assert receipt["core"]["summary"]["fail"] == 0


def test_violations_fail_the_intended_checks():
    receipt, code = run("violations.musicxml")
    st = statuses(receipt)
    failed = sorted(cid for cid, status in st.items() if status == "FAIL")
    assert code == 1
    assert failed == [
        "music.duration_positive",
        "music.header_order",
        "music.measure_number",
        "music.no_namespace",
        "music.note_duration",
        "music.note_order",
        "music.part_id_reference",
        "music.part_list",
        "music.part_measures",
        "music.score_part_name",
    ]


def test_bad_root_only_fails_root_element():
    receipt, code = run("bad_root.xml")
    st = statuses(receipt)
    assert code == 1
    assert st["music.root_element"] == "FAIL"
    assert [cid for cid, s in st.items() if s == "FAIL"] == ["music.root_element"]
    assert reasons(receipt)["music.part_list"] == "input_missing"


def test_smf_checks_never_decide_and_report_observations():
    receipt, code = run("team_score_bian.mid")
    core = receipt["core"]
    st = statuses(receipt)
    assert code == 0
    assert set(st.values()) == {"NOT_VERIFIED"}
    for cid in ("music.smf_header", "music.smf_tracks", "music.smf_end_of_track", "music.smf_division"):
        assert reasons(receipt)[cid] == "clause_unverified"
    header = entries(receipt)["music.smf_header"]["evidence"]["observed"]
    tracks = entries(receipt)["music.smf_tracks"]["evidence"]["observed"]
    eot = entries(receipt)["music.smf_end_of_track"]["evidence"]["observed"]
    division = entries(receipt)["music.smf_division"]["evidence"]["observed"]
    assert header["header_length"] == 6
    assert header["format"] in (0, 1, 2)
    assert header["ntrks"] == tracks["track_chunk_count"] == len(header["chunk_ids"])
    assert all(eot["ended_with_end_of_track"])
    assert eot["parse_errors"] == []
    assert division["division"] > 0
    assert core["input"]["synthetic"] is False
    assert core["evidence"]["level"] == "executed"
    assert any("RP-001" in d for d in core["disclosures"])


def test_musicxml_receipt_records_xsd_provenance():
    receipt, _ = run("minimal_ok.musicxml")
    core = receipt["core"]
    standard_ids = {s["id"] for s in core["standards"]}
    assert standard_ids == {"musicxml-4.0", "midi-smf-1.0"}
    clause = next(c for c in core["clauses"] if c["id"] == "MXML-MEASURE-NUMBER")
    assert clause["verification"] == "verified"
    assert "required number attribute" in clause["quote"]
