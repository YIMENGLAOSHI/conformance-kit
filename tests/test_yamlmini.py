"""yamlmini —— 受限 YAML 子集解析器的单元测试，以及与 PyYAML 的交叉校验。"""

from __future__ import annotations

import os

import pytest

from conformance import yamlmini

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(REPO_ROOT, "standards", "catalog.yaml")


def test_scalars_and_collections():
    text = """
# 注释行
a: "双引号 \\"引号\\" 与 \\\\ 反斜杠"
b: '单引号 '' 转义'
c: 42
d: true
e: false
f: null
g: ~
h: []
i: {}
j: 普通标量
list:
  - 1
  - "two"
  - key: value
    other: 3
nested:
  deep:
    deeper: "x"
"""
    data = yamlmini.loads(text)
    assert data["a"] == '双引号 "引号" 与 \\ 反斜杠'
    assert data["b"] == "单引号 ' 转义"
    assert data["c"] == 42
    assert data["d"] is True
    assert data["e"] is False
    assert data["f"] is None
    assert data["g"] is None
    assert data["h"] == []
    assert data["i"] == {}
    assert data["j"] == "普通标量"
    assert data["list"] == [1, "two", {"key": "value", "other": 3}]
    assert data["nested"]["deep"]["deeper"] == "x"


def test_sequence_of_mappings_at_same_indent():
    data = yamlmini.loads("items:\n- id: a\n  v: 1\n- id: b\n  v: 2\n")
    assert data == {"items": [{"id": "a", "v": 1}, {"id": "b", "v": 2}]}


@pytest.mark.parametrize(
    "text,needle",
    [
        ("a: 1\na: 2\n", "duplicate key"),
        ("a:\n\tb: 1\n", "tab"),
        ("a: &anchor 1\n", "unsupported YAML construct"),
        ("a: [1, 2]\n", "unsupported YAML construct"),
        ("a: |\n  block\n", "unsupported YAML construct"),
        ("a: b: c\n", "must not contain"),
    ],
)
def test_rejects_unsupported(text, needle):
    with pytest.raises(yamlmini.YamlError) as exc:
        yamlmini.loads(text)
    assert needle in str(exc.value)


def test_catalog_parses_with_yamlmini():
    data = yamlmini.load(CATALOG_PATH)
    assert data["schema"] == "conformance-kit/catalog/1"
    assert len(data["domains"]) == 3


def test_catalog_matches_pyyaml():
    yaml = pytest.importorskip("yaml", reason="NOT_VERIFIED: 未安装 PyYAML，无法交叉校验 yamlmini")
    with open(CATALOG_PATH, "r", encoding="utf-8") as fh:
        text = fh.read()
    mine = yamlmini.loads(text)
    theirs = yaml.safe_load(text)
    assert mine == theirs, "yamlmini 与 PyYAML 的解析结果不一致"
