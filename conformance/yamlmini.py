"""yamlmini —— 零依赖 YAML 子集解析器。

本仓的 ``standards/catalog.yaml`` 只使用下列语法子集，因此不需要第三方 YAML 库：

* 缩进块映射（``key: value`` / ``key:`` + 更深缩进的块）
* 缩进块序列（``- scalar`` / ``- key: value`` + 后续同项缩进的键）
* 标量：双引号字符串（支持 ``\\"`` ``\\\\`` ``\\n`` ``\\t`` ``\\r`` ``\\uXXXX``）、
  单引号字符串（``''`` 表示一个单引号）、整数、``true`` / ``false``、
  ``null`` / ``~``、普通标量
* 空集合字面量 ``[]`` 与 ``{}``
* 整行注释（``#`` 开头）与空行

**不支持**（遇到即报错，不做静默猜测）：锚点/别名、流式集合、块标量（``|`` / ``>``）、
多行标量、制表符缩进、行内注释、重复键。

``tests/test_yamlmini.py`` 会在 PyYAML 可用时逐键比对两者解析结果；不可用时该用例
skip 并记 NOT_VERIFIED。
"""

from __future__ import annotations

import re
from typing import Any, List, Tuple

__all__ = ["YamlError", "loads", "load", "SUPPORTED_SUBSET"]

SUPPORTED_SUBSET = (
    "block mappings, block sequences, double/single-quoted scalars, integers, "
    "true/false, null/~, [] and {}, whole-line comments"
)

_INT_RE = re.compile(r"^[+-]?\d+$")
_KEY_RE = re.compile(r"^(?P<key>\"(?:[^\"\\]|\\.)*\"|'(?:[^']|'')*'|[A-Za-z_][\w.\-/]*)\s*:(?:\s(?P<rest>.*))?$")


class YamlError(ValueError):
    """YAML 子集解析失败（带行号）。"""

    def __init__(self, message: str, lineno: int) -> None:
        super().__init__("line %d: %s" % (lineno, message))
        self.lineno = lineno


class _Line:
    __slots__ = ("indent", "content", "lineno")

    def __init__(self, indent: int, content: str, lineno: int) -> None:
        self.indent = indent
        self.content = content
        self.lineno = lineno


def load(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as fh:
        return loads(fh.read())


def loads(text: str) -> Any:
    lines = _preprocess(text)
    if not lines:
        return None
    value, idx = _parse_block(lines, 0, lines[0].indent)
    if idx != len(lines):
        raise YamlError("unexpected indentation", lines[idx].lineno)
    return value


def _preprocess(text: str) -> List[_Line]:
    out: List[_Line] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if "\t" in raw:
            raise YamlError("tab characters are not supported", lineno)
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        out.append(_Line(indent, stripped, lineno))
    return out


def _is_seq_item(line: _Line) -> bool:
    return line.content == "-" or line.content.startswith("- ")


def _parse_block(lines: List[_Line], idx: int, indent: int) -> Tuple[Any, int]:
    if _is_seq_item(lines[idx]):
        return _parse_sequence(lines, idx, indent)
    return _parse_mapping(lines, idx, indent)


def _parse_mapping(lines: List[_Line], idx: int, indent: int) -> Tuple[dict, int]:
    result: dict = {}
    while idx < len(lines):
        line = lines[idx]
        if line.indent < indent:
            break
        if line.indent > indent:
            raise YamlError("unexpected indentation in mapping", line.lineno)
        if _is_seq_item(line):
            raise YamlError("sequence item inside a mapping block", line.lineno)
        match = _KEY_RE.match(line.content)
        if not match:
            raise YamlError("expected 'key: value'", line.lineno)
        key = _parse_scalar(match.group("key"), line.lineno)
        if not isinstance(key, str):
            raise YamlError("mapping keys must be strings", line.lineno)
        if key in result:
            raise YamlError("duplicate key %r" % key, line.lineno)
        rest = match.group("rest")
        idx += 1
        if rest is None or rest == "":
            value, idx = _parse_nested(lines, idx, indent, line.lineno)
        else:
            value = _parse_scalar(rest, line.lineno)
        result[key] = value
    return result, idx


def _parse_nested(lines: List[_Line], idx: int, indent: int, lineno: int) -> Tuple[Any, int]:
    """解析 ``key:`` 之后的块：更深缩进的块，或同缩进的序列。"""
    if idx >= len(lines):
        return None, idx
    nxt = lines[idx]
    if nxt.indent > indent:
        return _parse_block(lines, idx, nxt.indent)
    if nxt.indent == indent and _is_seq_item(nxt):
        return _parse_sequence(lines, idx, indent)
    return None, idx


def _parse_sequence(lines: List[_Line], idx: int, indent: int) -> Tuple[list, int]:
    result: list = []
    while idx < len(lines):
        line = lines[idx]
        if line.indent < indent:
            break
        if line.indent > indent:
            raise YamlError("unexpected indentation in sequence", line.lineno)
        if not _is_seq_item(line):
            break
        item_content = line.content[1:].strip()
        idx += 1
        if not item_content:
            if idx < len(lines) and lines[idx].indent > indent:
                value, idx = _parse_block(lines, idx, lines[idx].indent)
            else:
                value = None
            result.append(value)
            continue
        if _KEY_RE.match(item_content):
            # ``- key: value``：把该行改写成缩进 +2 的映射首行，再解析整块映射。
            synthetic = _Line(indent + 2, item_content, line.lineno)
            sub = [synthetic] + lines[idx:]
            value, consumed = _parse_mapping(sub, 0, indent + 2)
            idx += consumed - 1
            result.append(value)
            continue
        result.append(_parse_scalar(item_content, line.lineno))
    return result, idx


def _parse_scalar(token: str, lineno: int) -> Any:
    token = token.strip()
    if token == "[]":
        return []
    if token == "{}":
        return {}
    if token.startswith('"'):
        return _parse_double_quoted(token, lineno)
    if token.startswith("'"):
        return _parse_single_quoted(token, lineno)
    if token in ("null", "~"):
        return None
    if token == "true":
        return True
    if token == "false":
        return False
    if _INT_RE.match(token):
        return int(token)
    if token.startswith(("&", "*", "|", ">", "{", "[", "@", "`")):
        raise YamlError("unsupported YAML construct %r" % token[:16], lineno)
    if ": " in token:
        raise YamlError("plain scalar must not contain ': ' (quote it)", lineno)
    return token


def _parse_double_quoted(token: str, lineno: int) -> str:
    if len(token) < 2 or not token.endswith('"'):
        raise YamlError("unterminated double-quoted scalar", lineno)
    body = token[1:-1]
    out: List[str] = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch != "\\":
            if ch == '"':
                raise YamlError("unescaped double quote inside scalar", lineno)
            out.append(ch)
            i += 1
            continue
        i += 1
        if i >= len(body):
            raise YamlError("dangling escape in scalar", lineno)
        esc = body[i]
        i += 1
        if esc == "n":
            out.append("\n")
        elif esc == "t":
            out.append("\t")
        elif esc == "r":
            out.append("\r")
        elif esc in ('"', "\\", "/"):
            out.append(esc)
        elif esc == "u":
            hexpart = body[i:i + 4]
            if len(hexpart) != 4:
                raise YamlError("truncated \\u escape", lineno)
            try:
                out.append(chr(int(hexpart, 16)))
            except ValueError as exc:
                raise YamlError("invalid \\u escape", lineno) from exc
            i += 4
        else:
            raise YamlError("unsupported escape \\%s" % esc, lineno)
    return "".join(out)


def _parse_single_quoted(token: str, lineno: int) -> str:
    if len(token) < 2 or not token.endswith("'"):
        raise YamlError("unterminated single-quoted scalar", lineno)
    body = token[1:-1]
    if body.endswith("'"):
        raise YamlError("unterminated single-quoted scalar", lineno)
    return body.replace("''", "'")
