"""catalog —— 读取并查询 ``standards/catalog.yaml``。

目录是条款的唯一事实源：检查项只能引用目录里已登记的条款 id；条款的核验级别
（``verified`` / ``title_only`` / ``unverified``）决定该检查项允许产出什么结果。
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from . import CATALOG_SCHEMA
from . import yamlmini

__all__ = ["Catalog", "CatalogError", "load_catalog", "DEFAULT_CATALOG_PATH"]

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CATALOG_PATH = os.path.join(REPO_ROOT, "standards", "catalog.yaml")

VERIFICATION_LEVELS = ("verified", "title_only", "unverified")
CLAUSE_KINDS = ("machine", "manual")


class CatalogError(ValueError):
    """目录结构不合法或条款引用不存在。"""


@dataclass(frozen=True)
class Clause:
    id: str
    domain_id: str
    standard_id: str
    kind: str  # machine | manual
    title: str
    locator: str
    source_url: str
    verification: str
    quote: Optional[str] = None
    quote_status: Optional[str] = None
    retrieved: Optional[str] = None
    note: Optional[str] = None
    checklist: Optional[str] = None

    @property
    def is_verified(self) -> bool:
        return self.verification == "verified"

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "id": self.id,
            "domain_id": self.domain_id,
            "standard_id": self.standard_id,
            "kind": self.kind,
            "title": self.title,
            "locator": self.locator,
            "source_url": self.source_url,
            "verification": self.verification,
        }
        if self.quote is not None:
            out["quote"] = self.quote
        if self.quote_status is not None:
            out["quote_status"] = self.quote_status
        if self.retrieved is not None:
            out["retrieved"] = self.retrieved
        if self.note is not None:
            out["note"] = self.note
        if self.checklist is not None:
            out["checklist"] = self.checklist
        return out


@dataclass(frozen=True)
class Standard:
    id: str
    domain_id: str
    name: str
    version: str
    publisher: str
    status: str
    scope: str
    verification: str
    source_urls: Tuple[str, ...] = ()
    retrieved: Optional[str] = None
    normative_status: Optional[str] = None
    superseded_by: Optional[str] = None
    notes: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "id": self.id,
            "domain_id": self.domain_id,
            "name": self.name,
            "version": self.version,
            "publisher": self.publisher,
            "status": self.status,
            "scope": self.scope,
            "verification": self.verification,
            "source_urls": list(self.source_urls),
        }
        if self.retrieved is not None:
            out["retrieved"] = self.retrieved
        if self.normative_status is not None:
            out["normative_status"] = self.normative_status
        if self.superseded_by is not None:
            out["superseded_by"] = self.superseded_by
        if self.notes:
            out["notes"] = list(self.notes)
        return out


@dataclass(frozen=True)
class Domain:
    id: str
    name: str
    kit: str
    artifact_kinds: Tuple[str, ...] = ()


class Catalog:
    def __init__(self, data: Dict[str, Any], sha256: str) -> None:
        self.raw = data
        self.sha256 = sha256
        if data.get("schema") != CATALOG_SCHEMA:
            raise CatalogError("unexpected catalog schema: %r" % data.get("schema"))
        self.catalog_version = str(data.get("catalog_version", ""))
        self.updated = str(data.get("updated", ""))
        self.boundary = str(data.get("boundary", ""))
        self.policy = dict(data.get("policy") or {})
        self.domains: Dict[str, Domain] = {}
        self.standards: Dict[str, Standard] = {}
        self.clauses: Dict[str, Clause] = {}
        for dom in data.get("domains") or []:
            domain = Domain(
                id=dom["id"],
                name=dom.get("name", ""),
                kit=dom.get("kit", ""),
                artifact_kinds=tuple(dom.get("artifact_kinds") or ()),
            )
            if domain.id in self.domains:
                raise CatalogError("duplicate domain id %r" % domain.id)
            self.domains[domain.id] = domain
            for std in dom.get("standards") or []:
                standard = Standard(
                    id=std["id"],
                    domain_id=domain.id,
                    name=std.get("name", ""),
                    version=std.get("version", ""),
                    publisher=std.get("publisher", ""),
                    status=std.get("status", ""),
                    scope=std.get("scope", ""),
                    verification=std.get("verification", "unverified"),
                    source_urls=tuple(std.get("source_urls") or ()),
                    retrieved=std.get("retrieved"),
                    normative_status=std.get("normative_status"),
                    superseded_by=std.get("superseded_by"),
                    notes=tuple(std.get("notes") or ()),
                )
                if standard.id in self.standards:
                    raise CatalogError("duplicate standard id %r" % standard.id)
                if standard.verification not in VERIFICATION_LEVELS:
                    raise CatalogError("unknown verification %r" % standard.verification)
                self.standards[standard.id] = standard
                for kind, key in (("machine", "machine_checkable_clauses"), ("manual", "manual_clauses")):
                    for cl in std.get(key) or []:
                        clause = Clause(
                            id=cl["id"],
                            domain_id=domain.id,
                            standard_id=standard.id,
                            kind=kind,
                            title=cl.get("title", ""),
                            locator=cl.get("locator", ""),
                            source_url=cl.get("source_url", ""),
                            verification=cl.get("verification", "unverified"),
                            quote=cl.get("quote"),
                            quote_status=cl.get("quote_status"),
                            retrieved=cl.get("retrieved"),
                            note=cl.get("note"),
                            checklist=cl.get("checklist"),
                        )
                        if clause.id in self.clauses:
                            raise CatalogError("duplicate clause id %r" % clause.id)
                        if clause.verification not in VERIFICATION_LEVELS:
                            raise CatalogError("unknown verification %r" % clause.verification)
                        if clause.verification == "verified" and not clause.quote:
                            raise CatalogError(
                                "clause %r is verified but has no quote" % clause.id
                            )
                        if kind == "manual" and not clause.checklist:
                            raise CatalogError(
                                "manual clause %r has no checklist" % clause.id
                            )
                        self.clauses[clause.id] = clause

    # ------------------------------------------------------------------ 查询
    def domain_for_kit(self, kit_id: str) -> Domain:
        for domain in self.domains.values():
            if domain.kit == kit_id:
                return domain
        raise CatalogError("no domain registered for kit %r" % kit_id)

    def clause(self, clause_id: str) -> Clause:
        try:
            return self.clauses[clause_id]
        except KeyError as exc:
            raise CatalogError("unknown clause id %r" % clause_id) from exc

    def standard(self, standard_id: str) -> Standard:
        try:
            return self.standards[standard_id]
        except KeyError as exc:
            raise CatalogError("unknown standard id %r" % standard_id) from exc

    def clauses_of_domain(self, domain_id: str, kind: Optional[str] = None) -> List[Clause]:
        out = [c for c in self.clauses.values() if c.domain_id == domain_id]
        if kind is not None:
            out = [c for c in out if c.kind == kind]
        return sorted(out, key=lambda c: c.id)

    def standards_of_domain(self, domain_id: str) -> List[Standard]:
        return sorted(
            (s for s in self.standards.values() if s.domain_id == domain_id),
            key=lambda s: s.id,
        )

    def counts(self) -> Dict[str, int]:
        machine = [c for c in self.clauses.values() if c.kind == "machine"]
        manual = [c for c in self.clauses.values() if c.kind == "manual"]
        return {
            "domains": len(self.domains),
            "standards": len(self.standards),
            "clauses": len(self.clauses),
            "machine_clauses": len(machine),
            "manual_clauses": len(manual),
            "machine_clauses_verified": sum(1 for c in machine if c.is_verified),
            "machine_clauses_unverified": sum(1 for c in machine if not c.is_verified),
        }


def load_catalog(path: Optional[str] = None) -> Catalog:
    resolved = path or os.environ.get("CONFORMANCE_KIT_CATALOG") or DEFAULT_CATALOG_PATH
    with open(resolved, "rb") as fh:
        blob = fh.read()
    sha = hashlib.sha256(blob).hexdigest()
    try:
        data = yamlmini.loads(blob.decode("utf-8"))
    except yamlmini.YamlError as exc:
        raise CatalogError("%s: %s" % (resolved, exc)) from exc
    if not isinstance(data, dict):
        raise CatalogError("%s: catalog root must be a mapping" % resolved)
    return Catalog(data, sha)
