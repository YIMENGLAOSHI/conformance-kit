"""STEP（ISO 10303-21 明文编码）解析器单元测试。

注意：解析成功不等于符合 ISO 10303-21；该标准正文未核（见目录 iso-10303-21 条目）。
"""

from __future__ import annotations

from conformance.step import (
    StepDerived,
    StepEnum,
    StepRef,
    StepTyped,
    decode_step_string,
    parse_step,
)

MINIMAL = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('t.ifc','2026-01-01T00:00:00',(''),(''),'x','y','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((0.,0.,0.));
#2=IFCDIRECTION((0.,1.));
#3=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#4=IFCPROJECT('0123456789012345678901',$,'it''s a name',$,$,$,$,(#1),#3);
ENDSEC;
END-ISO-10303-21;
"""


def test_parses_header_and_instances():
    step = parse_step(MINIMAL)
    assert step.encoding_declared
    assert step.end_marker
    assert step.section_order == ["HEADER", "DATA"]
    assert step.header_names() == ["FILE_DESCRIPTION", "FILE_NAME", "FILE_SCHEMA"]
    assert step.file_schema() == ["IFC4"]
    assert sorted(step.instances) == [1, 2, 3, 4]


def test_value_kinds():
    step = parse_step(MINIMAL)
    point = step.instances[1]
    assert point.type == "IFCCARTESIANPOINT"
    assert point.args[0] == ["0.", "0.", "0."]
    direction = step.instances[2]
    assert len(direction.args[0]) == 2
    unit = step.instances[3]
    assert isinstance(unit.args[0], StepDerived)
    assert isinstance(unit.args[1], StepEnum) and unit.args[1] == "LENGTHUNIT"
    assert unit.args[2] is None
    project = step.instances[4]
    assert len(project.args[0]) == 22
    assert project.args[2] == "it's a name"
    assert isinstance(project.args[7], list)
    assert isinstance(project.args[7][0], StepRef)


def test_comments_are_skipped():
    text = MINIMAL.replace("#1=IFCCARTESIANPOINT((0.,0.,0.));", "/* 注释 ; 里有分号 */\n#1=IFCCARTESIANPOINT((0.,0.,0.));")
    step = parse_step(text)
    assert 1 in step.instances
    assert step.warnings == []


def test_typed_value_and_nested_lists():
    step = parse_step(
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCMEASUREWITHUNIT(IFCLENGTHMEASURE(1.0),#2);\nENDSEC;\nEND-ISO-10303-21;\n"
    )
    value = step.instances[1].args[0]
    assert isinstance(value, StepTyped)
    assert value.name == "IFCLENGTHMEASURE"
    assert value.args == ["1.0"]


def test_unterminated_string_is_recorded_as_warning():
    """解析器对单条语句的语法错误保持宽容：记 warning，不抛异常（保证仍能产出回执）。"""
    step = parse_step("ISO-10303-21;\nDATA;\n#1=IFCX('abc);\n")
    assert 1 not in step.instances
    assert any("unterminated string" in w or "unexpected end" in w for w in step.warnings)


def test_decode_step_string():
    assert decode_step_string("\\X2\\673A7535\\X0\\") == "机电"
    assert decode_step_string("plain") == "plain"
