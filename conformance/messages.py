"""messages —— 失败信息模板加载与渲染。

模板文件：``kits/<domain>/messages.json``，结构为::

    {
      "defaults": {"PASS": "...", "FAIL": "...", "NOT_VERIFIED": "..."},
      "manual_review": {"NOT_VERIFIED": "..."},
      "checks": {"<check_id>": {"PASS": "...", "FAIL": "...", "NOT_VERIFIED": "..."}}
    }

渲染是严格的：模板里出现的占位符必须由调用方提供，缺一个就抛 ``MessageError``，
不允许出现「模板没填满也照样输出」的静默降级。渲染结果必须是单行。
"""

from __future__ import annotations

import json
import string
from typing import Any, Dict, Set

__all__ = [
    "MessageError",
    "COMMON_FIELDS",
    "load_messages",
    "render",
    "render_section",
    "placeholders",
    "template_for",
    "section_template",
]

COMMON_FIELDS = frozenset(
    {
        "check_id",
        "clause_id",
        "clause_locator",
        "standard_id",
        "standard_version",
        "kit_id",
        "input_name",
        "status",
        "reason",
        "detail",
    }
)


class MessageError(ValueError):
    """模板缺失或占位符未提供。"""


def load_messages(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "defaults" not in data:
        raise MessageError("%s: messages file must contain 'defaults'" % path)
    return data


def template_for(templates: Dict[str, Any], check_id: str, status: str) -> str:
    checks = templates.get("checks") or {}
    entry = checks.get(check_id) or {}
    if status in entry:
        return entry[status]
    defaults = templates.get("defaults") or {}
    if status in defaults:
        return defaults[status]
    raise MessageError("no %s template for check %r" % (status, check_id))


def section_template(templates: Dict[str, Any], section: str, status: str) -> str:
    entry = templates.get(section) or {}
    if status in entry:
        return entry[status]
    raise MessageError("no %s template in section %r" % (status, section))


def placeholders(template: str) -> Set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(template) if field}


def _format(template: str, fields: Dict[str, Any], label: str) -> str:
    try:
        text = template.format_map(fields)
    except KeyError as exc:  # 模板占位符没被提供
        raise MessageError("%s: missing template field %s" % (label, exc)) from exc
    except (IndexError, ValueError) as exc:
        raise MessageError("%s: bad template (%s)" % (label, exc)) from exc
    if "\n" in text:
        raise MessageError("%s: rendered message must be single-line" % label)
    return text


def render(templates: Dict[str, Any], check_id: str, status: str, fields: Dict[str, Any]) -> str:
    template = template_for(templates, check_id, status)
    return _format(template, fields, "check %r status %s" % (check_id, status))


def render_section(templates: Dict[str, Any], section: str, status: str, fields: Dict[str, Any]) -> str:
    template = section_template(templates, section, status)
    return _format(template, fields, "section %r status %s" % (section, status))
