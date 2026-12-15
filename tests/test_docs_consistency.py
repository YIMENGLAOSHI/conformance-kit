"""文档与代码/目录的一致性（防止映射表漂移）。"""

from __future__ import annotations

import os
import re
import subprocess
import sys

from conformance import result as R
from conformance.kits import kit_ids

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP_PATH = os.path.join(REPO_ROOT, "docs", "STANDARDS-MAP.md")
README_PATH = os.path.join(REPO_ROOT, "README.md")
PREREG_PATH = os.path.join(REPO_ROOT, "prereg", "0001-conformance-kit.md")
CLAUSE_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:IFC4|ISO10303-21|ISO19650-[12]|P11|P211|A11|FDA-DI|MXML|SMF)"
    r"-[A-Za-z0-9][A-Za-z0-9.\-]*[A-Za-z0-9](?![A-Za-z0-9])"
)


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def test_standards_map_exists_and_states_the_boundary():
    text = _read(MAP_PATH)
    assert "不构成认证" in text
    for keyword in ("IFC", "MIDI", "ADMET", "Lean"):
        assert keyword in text, "映射表缺少产物类型 %s" % keyword
    for repo in (
        "ai-revit-refactored",
        "score-universal-ir",
        "drug-line",
        "TOE-SYLVA",
    ):
        assert repo in text, "映射表缺少团队仓库 %s" % repo


def test_standards_map_covers_every_check_and_machine_clause(catalog):
    text = _read(MAP_PATH)
    for kit_id in kit_ids():
        for spec in R.registered_checks(kit_id):
            assert spec.check_id in text, "映射表缺少检查项 %s" % spec.check_id
    for clause in catalog.clauses.values():
        if clause.kind == "machine":
            assert clause.id in text, "映射表缺少机器条款 %s" % clause.id


def test_standards_map_clause_ids_exist(catalog):
    text = _read(MAP_PATH)
    for clause_id in set(CLAUSE_ID_RE.findall(text)):
        assert clause_id in catalog.clauses, "映射表提到的条款 %s 不在目录里" % clause_id


def test_readme_documents_the_cli():
    text = _read(README_PATH)
    assert "python -m conformance.run --kit" in text
    assert "--receipt" in text
    assert "不构成认证" in text


def test_prereg_states_exit_codes():
    text = _read(PREREG_PATH)
    for needle in ("NOT_VERIFIED", "clause_unverified", "manual_review", "--strict"):
        assert needle in text


def test_reports_are_in_sync_with_generator():
    proc = subprocess.run(
        [sys.executable, os.path.join("tools", "build_tables.py"), "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_each_kit_has_check_entry_and_readme():
    for kit_id in kit_ids():
        kit_dir = os.path.join(REPO_ROOT, "kits", kit_id)
        check_py = os.path.join(kit_dir, "check.py")
        readme = os.path.join(kit_dir, "README.md")
        assert os.path.exists(check_py), "%s 缺少 check.py" % kit_id
        assert os.path.exists(readme), "%s 缺少 README.md" % kit_id
        assert kit_id in _read(check_py)
        assert "NOT_VERIFIED" in _read(readme)
