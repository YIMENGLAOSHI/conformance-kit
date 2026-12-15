"""样例复算、回执确定性与团队产物副本的完整性。"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

from conftest import expected_path, sample_path

from conformance import run as run_mod
from conformance.kits import kit_ids

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KITS_DIR = os.path.join(REPO_ROOT, "kits")


def _samples(kit_id):
    sample_dir = os.path.join(KITS_DIR, kit_id, "samples")
    return sorted(
        name
        for name in os.listdir(sample_dir)
        if not name.endswith(".meta.json") and os.path.isfile(os.path.join(sample_dir, name))
    )


def test_verify_samples_script_passes():
    proc = subprocess.run(
        [sys.executable, os.path.join("tools", "verify_samples.py")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "OK samples=" in proc.stdout


def test_every_sample_has_expected_receipt():
    for kit_id in kit_ids():
        for name in _samples(kit_id):
            assert os.path.exists(expected_path(kit_id, name)), "%s/%s 缺少期望输出" % (kit_id, name)


def test_receipt_bytes_are_identical_across_runs(tmp_path):
    kit_id = "ifc-iso19650"
    name = "minimal_ok.ifc"
    outs = []
    for idx in range(2):
        out = tmp_path / ("r%d.json" % idx)
        run_mod.run_kit(
            kit_id,
            sample_path(kit_id, name),
            str(out),
            generated_at="1970-01-01T00:00:00Z",
            command="python -m conformance.run --kit %s --input %s --receipt out.json" % (kit_id, name),
            cwd=".",
            quiet=True,
        )
        outs.append(out.read_bytes())
    assert outs[0] == outs[1]


def test_core_hash_is_stable_without_fixed_timestamp():
    kit_id = "gxp-data-integrity"
    name = "card_ok.json"
    hashes = set()
    for _ in range(2):
        receipt, _code = run_mod.run_kit(kit_id, sample_path(kit_id, name), None, quiet=True)
        hashes.add(receipt["core_sha256"])
    assert len(hashes) == 1


def test_team_artifact_copies_match_recorded_sha256():
    checked = 0
    for kit_id in kit_ids():
        for name in _samples(kit_id):
            meta_path = sample_path(kit_id, name) + ".meta.json"
            with open(meta_path, "r", encoding="utf-8") as fh:
                meta = json.load(fh)
            source = meta.get("source") or {}
            recorded = source.get("sha256")
            if not recorded:
                continue
            with open(sample_path(kit_id, name), "rb") as fh:
                actual = hashlib.sha256(fh.read()).hexdigest()
            assert actual == recorded, "%s/%s 与登记的源产物哈希不一致" % (kit_id, name)
            assert source.get("repo") and source.get("commit") and source.get("path")
            checked += 1
    assert checked >= 2, "至少应有 IFC 与 MIDI 两个团队产物副本"
