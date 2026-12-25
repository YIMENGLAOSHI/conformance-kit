#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从钉版的 IFC4 ADD2 TC1 EXPRESS 模式生成「实体结构索引」。

生成物：``kits/ifc-iso19650/schema/ifc4_add2_tc1_entities.json``

只提取**结构性事实**：实体名、是否抽象、直接超类型、属性顺序（可选属性标 ``?``，
派生属性标 ``*``）、WHERE / UNIQUE 规则名。**不复制 EXPRESS 原文**，因此生成物可以
随本仓分发；EXPRESS 源文件的版权归 buildingSMART International（见 NOTICE.md）。

用法::

    python tools/extract_ifc_schema.py --from-file /path/to/IFC4.exp --out kits/ifc-iso19650/schema/ifc4_add2_tc1_entities.json
    python tools/extract_ifc_schema.py --url <钉版 URL> --out ...
    python tools/extract_ifc_schema.py --from-file IFC4.exp --check     # 只比对，不写盘

退出码：0 成功；1 比对不一致；2 用法或 I/O 错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from typing import Any, Dict, List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(
    REPO_ROOT, "kits", "ifc-iso19650", "schema", "ifc4_add2_tc1_entities.json"
)
PINNED_URL = (
    "https://raw.githubusercontent.com/buildingSMART/Standards-builds/main/"
    "IFC/RELEASE/IFC4/ADD2_TC1/EXPRESS/IFC4.exp"
)
PINNED_BLOB_SHA = "c455f1cc48997c4d672228d58ec41d12504cb685"
PINNED_SHA256 = "a3e46d39a85c2b683e7167572165d74b4ff6f8ef7e7c1e7f314a4980a63c9edb"

_ENTITY_RE = re.compile(r"^ENTITY\s+(\w+)\s*(.*?)$", re.S)
_SUBTYPE_RE = re.compile(r"SUBTYPE\s+OF\s*\(([^)]*)\)", re.S)
_ATTR_RE = re.compile(r"^\s*(\w+)\s*:\s*(OPTIONAL\s+)?([^;]+);", re.M)
_SELF_ATTR_RE = re.compile(r"SELF\\(\w+)\.(\w+)\s*:")
_RULE_RE = re.compile(r"^\s*(\w+)\s*:", re.M)
_ISSUE_RE = re.compile(r"Issue date:\s*(.+)")
_SCHEMA_RE = re.compile(r"^SCHEMA\s+(\w+);", re.M)

_SECTION_WORDS = ("INVERSE", "DERIVE", "WHERE", "UNIQUE")


def split_sections(body: str) -> Dict[str, str]:
    """把实体体切成 explicit / INVERSE / DERIVE / WHERE / UNIQUE 段。"""
    positions: List[tuple] = []
    for word in _SECTION_WORDS:
        for match in re.finditer(r"^\s*%s\s*$" % word, body, re.M):
            positions.append((match.start(), word))
    positions.sort()
    sections: Dict[str, str] = {}
    if not positions:
        sections["explicit"] = body
        return sections
    sections["explicit"] = body[: positions[0][0]]
    for idx, (start, word) in enumerate(positions):
        end = positions[idx + 1][0] if idx + 1 < len(positions) else len(body)
        sections[word] = body[start:end]
    return sections


def parse_entity(name: str, header: str, body: str) -> Dict[str, Any]:
    abstract = bool(re.search(r"\bABSTRACT\b", header))
    sub = _SUBTYPE_RE.search(header)
    supertypes: List[str] = []
    if sub:
        supertypes = [s.strip() for s in sub.group(1).replace("\n", " ").split(",") if s.strip()]
    sections = split_sections(body)
    explicit = sections.get("explicit", "")
    attrs: List[str] = []
    for match in _ATTR_RE.finditer(explicit):
        attr_name = match.group(1)
        optional = bool(match.group(2))
        attrs.append(attr_name + ("?" if optional else ""))
    derived: List[str] = []
    for match in _SELF_ATTR_RE.finditer(sections.get("DERIVE", "")):
        derived.append(match.group(2))
    where_names = [m.group(1) for m in _RULE_RE.finditer(sections.get("WHERE", ""))]
    unique_names = [m.group(1) for m in _RULE_RE.finditer(sections.get("UNIQUE", ""))]
    return {
        "name": name,
        "abstract": abstract,
        "supertypes": supertypes,
        "own_attrs": attrs,
        "derived": derived,
        "where": where_names,
        "unique": unique_names,
    }


def parse_exp(text: str) -> Dict[str, Dict[str, Any]]:
    entities: Dict[str, Dict[str, Any]] = {}
    for match in re.finditer(r"^ENTITY\s+(\w+)\s*([\s\S]*?)^END_ENTITY;", text, re.M):
        name = match.group(1)
        block = match.group(2)
        # 头部分（到第一个属性或段标记之前）
        head_match = re.search(r"^(.*?);", block, re.S)
        header = head_match.group(1) if head_match else ""
        body = block[head_match.end():] if head_match else block
        entities[name.upper()] = parse_entity(name, header, body)
    return entities


def flatten(entities: Dict[str, Dict[str, Any]], key: str, stack: Optional[List[str]] = None) -> List[str]:
    """按继承链展开属性顺序（父类型在前），并标记派生属性。"""
    stack = stack or []
    if key in stack:
        raise ValueError("inheritance cycle at %s" % key)
    entity = entities[key]
    out: List[str] = []
    seen = set()
    for sup in entity["supertypes"]:
        sup_key = sup.upper()
        if sup_key not in entities:
            continue
        for attr in flatten(entities, sup_key, stack + [key]):
            base = attr.rstrip("?*")
            if base in seen:
                continue
            seen.add(base)
            out.append(attr)
    for attr in entity["own_attrs"]:
        base = attr.rstrip("?*")
        if base in seen:
            continue
        seen.add(base)
        out.append(attr)
    derived = set(entity["derived"])
    if derived:
        out = [
            (attr.rstrip("?*") + "*") if attr.rstrip("?*") in derived else attr
            for attr in out
        ]
    return out


def build_table(text: str, source_url: str, sha256: str) -> Dict[str, Any]:
    entities = parse_exp(text)
    schema_match = _SCHEMA_RE.search(text)
    issue_match = _ISSUE_RE.search(text)
    out_entities: Dict[str, Any] = {}
    for key in sorted(entities):
        entity = entities[key]
        out_entities[key] = {
            "name": entity["name"],
            "abstract": entity["abstract"],
            "supertypes": entity["supertypes"],
            "attrs": flatten(entities, key),
            "where": entity["where"],
            "unique": entity["unique"],
        }
    return {
        "schema": "conformance-kit/ifc-entity-table/1",
        "source": {
            "standard_id": "ifc4-add2-tc1",
            "url": source_url,
            "sha256": sha256,
            "blob_sha": PINNED_BLOB_SHA,
            "schema_name": schema_match.group(1) if schema_match else None,
            "issue_date": issue_match.group(1).strip() if issue_match else None,
        },
        "generated_by": "tools/extract_ifc_schema.py",
        "note": (
            "只提取实体名、抽象标志、直接超类型、属性顺序（可选标 ?，派生标 *）、"
            "WHERE / UNIQUE 规则名；不复制 EXPRESS 原文。EXPRESS 源文件版权归 "
            "buildingSMART International（见 NOTICE.md）。"
        ),
        "entity_count": len(out_entities),
        "entities": out_entities,
    }


def render(table: Dict[str, Any]) -> str:
    return json.dumps(table, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="从 IFC4 ADD2 TC1 EXPRESS 生成实体结构索引")
    parser.add_argument("--from-file", help="本地 EXPRESS 文件路径（离线）")
    parser.add_argument("--url", default=PINNED_URL, help="钉版 EXPRESS URL（默认使用内置钉版）")
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="只与已提交文件比对，不写盘")
    args = parser.parse_args(argv)

    if args.from_file:
        with open(args.from_file, "rb") as fh:
            blob = fh.read()
        source_url = args.url
    else:
        try:
            with urllib.request.urlopen(args.url, timeout=60) as resp:
                blob = resp.read()
        except Exception as exc:  # noqa: BLE001 - 网络失败一律按不可达处理
            print("ERROR 无法取得 EXPRESS 源文件：%s" % exc, file=sys.stderr)
            return 2
        source_url = args.url

    sha = hashlib.sha256(blob).hexdigest()
    if sha != PINNED_SHA256:
        print(
            "ERROR EXPRESS 源文件 sha256 与钉版不符：期望 %s，实际 %s"
            % (PINNED_SHA256[:12], sha[:12]),
            file=sys.stderr,
        )
        return 2

    table = build_table(blob.decode("utf-8", errors="replace"), source_url, sha)
    text = render(table)

    if args.check:
        try:
            with open(args.out, "r", encoding="utf-8") as fh:
                current = fh.read()
        except OSError as exc:
            print("ERROR 无法读取已提交文件：%s" % exc, file=sys.stderr)
            return 2
        if current != text:
            print("DRIFT 已提交的实体索引与重新生成结果不一致：%s" % args.out, file=sys.stderr)
            return 1
        print("OK 实体索引与钉版 EXPRESS 一致（%d 个实体）" % table["entity_count"])
        return 0

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("OK 写入 %s（%d 个实体）" % (args.out, table["entity_count"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
