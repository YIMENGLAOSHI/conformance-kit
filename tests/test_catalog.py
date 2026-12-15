"""目录完整性：条款引用、覆盖、硬边界与预注册一致性。"""

from __future__ import annotations

import os
import re

from conformance import result as R
from conformance.kits import kit_ids

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = os.path.join(REPO_ROOT, "prereg", "0001-conformance-kit.md")
CATALOG = os.path.join(REPO_ROOT, "standards", "catalog.yaml")

CLAUSE_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:IFC4|ISO10303-21|ISO19650-[12]|P11|P211|A11|FDA-DI|MXML|SMF)"
    r"-[A-Za-z0-9][A-Za-z0-9.\-]*[A-Za-z0-9](?![A-Za-z0-9])"
)


def test_catalog_shape(catalog):
    counts = catalog.counts()
    assert counts["domains"] == 3
    assert counts["standards"] >= 10
    assert counts["machine_clauses"] > 0
    assert counts["manual_clauses"] > 0
    assert set(catalog.policy) >= {
        "only_verified_clauses_may_produce_pass_or_fail",
        "manual_clauses_always_not_verified",
    }


def test_every_domain_maps_to_known_kit(catalog):
    for domain in catalog.domains.values():
        assert domain.kit in kit_ids()


def test_verified_clauses_have_quote_and_source(catalog):
    for clause in catalog.clauses.values():
        assert clause.source_url.startswith("http"), clause.id
        if clause.is_verified:
            assert clause.quote, clause.id
            assert clause.retrieved, clause.id
            assert "待核" not in clause.locator, clause.id
        else:
            assert "待核" in clause.locator, "%s 未核却没写待核" % clause.id


def test_checks_reference_existing_clauses_and_never_manual(catalog):
    for kit_id in kit_ids():
        for spec in R.registered_checks(kit_id):
            clause = catalog.clause(spec.clause_id)
            assert clause.kind == "machine", "%s 绑到了人工核查条款" % spec.check_id
            assert clause.domain_id == catalog.domain_for_kit(kit_id).id


def test_no_orphan_machine_clauses(catalog):
    covered = {spec.clause_id for kit_id in kit_ids() for spec in R.registered_checks(kit_id)}
    for clause in catalog.clauses.values():
        if clause.kind == "machine":
            assert clause.id in covered, "可机器检查条款 %s 没有任何检查项" % clause.id


def test_clause_ids_are_unique_and_prefixed(catalog):
    ids = list(catalog.clauses)
    assert len(ids) == len(set(ids))
    for clause in catalog.clauses.values():
        assert clause.id.isupper() or clause.id.startswith(("P11", "P211", "A11", "FDA-DI")), clause.id


def test_prereg_lists_every_check_and_clause(catalog):
    with open(PREREG, "r", encoding="utf-8") as fh:
        text = fh.read()
    registered = {spec.check_id for kit_id in kit_ids() for spec in R.registered_checks(kit_id)}
    for check_id in registered:
        assert check_id in text, "预注册没有登记检查项 %s" % check_id
    mentioned = set(CLAUSE_ID_RE.findall(text))
    for clause_id in mentioned:
        assert clause_id in catalog.clauses, "预注册提到的条款 %s 不在目录里" % clause_id
    for clause in catalog.clauses.values():
        if clause.kind == "machine":
            assert clause.id in text, "预注册没有登记机器条款 %s" % clause.id


def test_known_unverified_clauses_stay_unverified(catalog):
    """已知核不到原文的条款必须保持 unverified（升级为 verified 需要补 quote 与来源）。"""
    unverified = {c.id for c in catalog.clauses.values() if not c.is_verified}
    must_stay = {
        "IFC4-GUID-CHARSET",
        "ISO10303-21-CLEAR-TEXT",
        "ISO19650-1-M-FRAMEWORK",
        "ISO19650-2-M-PROCESS",
        "SMF-HEADER-CHUNK",
        "SMF-TRACK-CHUNK",
        "SMF-END-OF-TRACK",
        "SMF-DIVISION",
        "MXML-M-XSD-VALIDATION",
    }
    assert must_stay <= unverified, "这些条款本环境核不到原文，不应标为 verified：%s" % sorted(must_stay - unverified)


def test_catalog_file_is_parseable_and_stable(catalog):
    with open(CATALOG, "rb") as fh:
        blob = fh.read()
    import hashlib

    assert hashlib.sha256(blob).hexdigest() == catalog.sha256
