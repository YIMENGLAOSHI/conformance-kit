"""step —— ISO 10303-21（STEP）明文编码的零依赖解析器。

**能力边界**：本解析器按公开示例与团队产物实现的明文编码假设工作，ISO 10303-21 正文
在本环境未取得（见 ``standards/catalog.yaml`` 的 ``iso-10303-21`` 条目），因此解析成功
**不等于**符合 ISO 10303-21；该假设会写进每份回执的 ``disclosures``。

支持：``ISO-10303-21;`` / ``HEADER;`` / ``DATA;`` / ``ENDSEC;`` / ``END-ISO-10303-21;``
段标记、``#id=ENTITY(args);`` 实例、``/* ... */`` 注释、字符串（含 ``''`` 转义）、
引用 ``#n``、空值 ``$``、派生值 ``*``、枚举 ``.NAME.``、嵌套列表、类型化值
``NAME(...)``。数字保留原始文本，避免浮点误差影响确定性。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

__all__ = [
    "StepError",
    "StepFile",
    "StepInstance",
    "StepRef",
    "StepEnum",
    "StepDerived",
    "StepTyped",
    "parse_step",
    "decode_step_string",
]


class StepError(ValueError):
    """STEP 文本无法解析。"""


class StepRef(int):
    """实体引用 ``#n``。"""

    __slots__ = ()


class StepEnum(str):
    """枚举值 ``.NAME.``（不含点）。"""

    __slots__ = ()


class StepDerived(str):
    """派生属性占位 ``*``。"""

    __slots__ = ()


@dataclass(frozen=True)
class StepTyped:
    name: str
    args: List[Any]


@dataclass
class StepInstance:
    id: int
    type: str
    args: List[Any]
    raw: str = ""

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return "#%d=%s(%s)" % (self.id, self.type, ",".join(map(str, self.args)))


@dataclass
class StepFile:
    encoding_declared: bool = False
    end_marker: bool = False
    section_order: List[str] = field(default_factory=list)
    header: List[Tuple[str, List[Any]]] = field(default_factory=list)
    instances: dict = field(default_factory=dict)
    order: List[int] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def header_names(self) -> List[str]:
        return [name for name, _ in self.header]

    def header_value(self, name: str) -> Optional[List[Any]]:
        for hname, args in self.header:
            if hname == name.upper():
                return args
        return None

    def file_schema(self) -> List[str]:
        args = self.header_value("FILE_SCHEMA")
        if not args:
            return []
        first = args[0]
        if isinstance(first, list):
            return [str(v) for v in first]
        return [str(first)]

    def get(self, ref: Any) -> Optional[StepInstance]:
        if isinstance(ref, StepRef):
            return self.instances.get(int(ref))
        return None


_SECTION_WORDS = {"HEADER", "DATA", "ENDSEC"}
_ID_RE = re.compile(r"#(\d+)\s*=\s*")
_NUM_RE = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_X2_RE = re.compile(r"\\X2\\((?:[0-9A-Fa-f]{4})+)\\X0\\")
_X4_RE = re.compile(r"\\X4\\((?:[0-9A-Fa-f]{8})+)\\X0\\")
_X_RE = re.compile(r"\\X\\([0-9A-Fa-f]{2})")


def decode_step_string(raw: str) -> str:
    """把 STEP 字符串里的 ``\\X2\\..\\X0\\`` 等转义解码成可读文本（仅用于展示）。"""

    def _x2(match: "re.Match[str]") -> str:
        hexstr = match.group(1)
        return bytes.fromhex(hexstr).decode("utf-16-be", errors="replace")

    def _x4(match: "re.Match[str]") -> str:
        hexstr = match.group(1)
        return bytes.fromhex(hexstr).decode("utf-32-be", errors="replace")

    def _x(match: "re.Match[str]") -> str:
        return bytes.fromhex(match.group(1)).decode("latin-1")

    out = _X2_RE.sub(_x2, raw)
    out = _X4_RE.sub(_x4, out)
    out = _X_RE.sub(_x, out)
    return out


def parse_step(text: str) -> StepFile:
    result = StepFile()
    section: Optional[str] = None
    for raw_statement in _iter_statements(text):
        statement = raw_statement.strip()
        if not statement:
            continue
        upper = statement.upper()
        if upper == "ISO-10303-21":
            result.encoding_declared = True
            continue
        if upper == "END-ISO-10303-21":
            result.end_marker = True
            continue
        if upper in _SECTION_WORDS:
            if upper == "ENDSEC":
                section = None
            else:
                section = upper
                result.section_order.append(upper)
            continue
        if section == "HEADER":
            try:
                value, _ = _parse_value(statement, 0)
            except StepError as exc:
                result.warnings.append("header: %s" % exc)
                continue
            if isinstance(value, StepTyped):
                result.header.append((value.name.upper(), value.args))
            else:
                result.warnings.append("header: unexpected statement %r" % statement[:60])
            continue
        if section == "DATA":
            match = _ID_RE.match(statement)
            if not match:
                result.warnings.append("data: statement without #id: %r" % statement[:60])
                continue
            ident = int(match.group(1))
            try:
                value, _ = _parse_value(statement, match.end())
            except StepError as exc:
                result.warnings.append("data #%d: %s" % (ident, exc))
                continue
            if isinstance(value, StepTyped):
                inst = StepInstance(ident, value.name.upper(), value.args, statement)
            elif isinstance(value, list):
                inst = StepInstance(ident, "__COMPLEX__", [value], statement)
            else:
                result.warnings.append("data #%d: unexpected value" % ident)
                continue
            if ident in result.instances:
                result.warnings.append("data: duplicate instance id #%d" % ident)
            result.instances[ident] = inst
            result.order.append(ident)
            continue
        result.warnings.append("statement outside any section: %r" % statement[:60])
    return result


def _iter_statements(text: str):
    buf: List[str] = []
    i = 0
    n = len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_string = False
            i += 1
            continue
        if ch == "'":
            in_string = True
            buf.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                raise StepError("unterminated comment")
            i = end + 2
            continue
        if ch == ";":
            yield "".join(buf)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        yield tail


def _skip_ws(s: str, i: int) -> int:
    while i < len(s) and s[i] in " \t\r\n":
        i += 1
    return i


def _parse_value(s: str, i: int) -> Tuple[Any, int]:
    i = _skip_ws(s, i)
    if i >= len(s):
        raise StepError("unexpected end of statement")
    ch = s[i]
    if ch == "(":
        return _parse_list(s, i)
    if ch == "'":
        return _parse_string(s, i)
    if ch == "#":
        j = i + 1
        while j < len(s) and s[j].isdigit():
            j += 1
        if j == i + 1:
            raise StepError("malformed reference")
        return StepRef(int(s[i + 1:j])), j
    if ch == "$":
        return None, i + 1
    if ch == "*":
        return StepDerived("*"), i + 1
    if ch == ".":
        j = s.find(".", i + 1)
        if j < 0:
            raise StepError("unterminated enumeration")
        return StepEnum(s[i + 1:j]), j + 1
    match = _NAME_RE.match(s, i)
    if match:
        name = match.group(0)
        j = _skip_ws(s, match.end())
        if j < len(s) and s[j] == "(":
            args, k = _parse_list(s, j)
            return StepTyped(name, args), k
        return name, match.end()
    num = _NUM_RE.match(s, i)
    if num:
        return num.group(0), num.end()
    raise StepError("unexpected character %r" % ch)


def _parse_list(s: str, i: int) -> Tuple[List[Any], int]:
    assert s[i] == "("
    out: List[Any] = []
    i = _skip_ws(s, i + 1)
    if i < len(s) and s[i] == ")":
        return out, i + 1
    while True:
        value, i = _parse_value(s, i)
        out.append(value)
        i = _skip_ws(s, i)
        if i >= len(s):
            raise StepError("unterminated list")
        if s[i] == ",":
            i = _skip_ws(s, i + 1)
            continue
        if s[i] == ")":
            return out, i + 1
        raise StepError("unexpected character in list: %r" % s[i])


def _parse_string(s: str, i: int) -> Tuple[str, int]:
    assert s[i] == "'"
    out: List[str] = []
    i += 1
    while i < len(s):
        ch = s[i]
        if ch == "'":
            if i + 1 < len(s) and s[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            return "".join(out), i + 1
        out.append(ch)
        i += 1
    raise StepError("unterminated string")
