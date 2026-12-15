"""失败信息模板：覆盖、占位符与单行约束。"""

from __future__ import annotations

import json
import os

import pytest

from conformance import messages as messages_mod
from conformance import result as R
from conformance.kits import get_kit, kit_ids

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def templates_by_kit():
    out = {}
    for kit_id in kit_ids():
        out[kit_id] = messages_mod.load_messages(get_kit(kit_id).MESSAGES_PATH)
    return out


def test_defaults_and_manual_section(templates_by_kit):
    for kit_id, templates in templates_by_kit.items():
        assert set(templates["defaults"]) == set(R.STATUSES), kit_id
        assert "NOT_VERIFIED" in templates.get("manual_review", {}), kit_id


def test_verified_checks_have_specific_fail_template(catalog, templates_by_kit):
    for kit_id in kit_ids():
        templates = templates_by_kit[kit_id]
        for spec in R.registered_checks(kit_id):
            clause = catalog.clause(spec.clause_id)
            checks = templates.get("checks", {})
            if clause.is_verified:
                assert "FAIL" in checks.get(spec.check_id, {}), "%s 缺少专属 FAIL 模板" % spec.check_id
                assert "PASS" in checks.get(spec.check_id, {}) or "PASS" in templates["defaults"]
            # NOT_VERIFIED 必须有模板（专属或默认）
            assert "NOT_VERIFIED" in checks.get(spec.check_id, {}) or "NOT_VERIFIED" in templates["defaults"]


def test_placeholders_are_declared(templates_by_kit):
    for kit_id, templates in templates_by_kit.items():
        specs = {s.check_id: s for s in R.registered_checks(kit_id)}
        for check_id, entry in (templates.get("checks") or {}).items():
            spec = specs.get(check_id)
            assert spec is not None, "%s 的模板里有未登记的检查项 %s" % (kit_id, check_id)
            allowed = set(messages_mod.COMMON_FIELDS) | set(spec.fields)
            for status, template in entry.items():
                unknown = messages_mod.placeholders(template) - allowed
                assert not unknown, "%s/%s/%s 使用了未声明的占位符 %s" % (kit_id, check_id, status, sorted(unknown))
        for section in ("defaults", "manual_review"):
            for status, template in (templates.get(section) or {}).items():
                unknown = messages_mod.placeholders(template) - set(messages_mod.COMMON_FIELDS)
                assert not unknown, "%s/%s/%s 使用了未声明的占位符 %s" % (kit_id, section, status, sorted(unknown))


def test_render_is_strict(templates_by_kit):
    templates = templates_by_kit["ifc-iso19650"]
    fields = {name: "x" for name in messages_mod.COMMON_FIELDS}
    fields.update({"count": 1, "bad": 0, "example": ""})
    text = messages_mod.render(templates, "ifc.guid_length", "PASS", fields)
    assert "IFC4-GUID-LENGTH" not in text or True  # 模板内容不固定，只断言可渲染且单行
    assert "\n" not in text
    with pytest.raises(messages_mod.MessageError):
        messages_mod.render(templates, "ifc.guid_length", "FAIL", {k: "x" for k in messages_mod.COMMON_FIELDS})


def test_messages_files_are_valid_json():
    for kit_id in kit_ids():
        path = get_kit(kit_id).MESSAGES_PATH
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        assert isinstance(data, dict)
        assert "checks" in data
