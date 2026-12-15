"""result —— 状态口径、检查项登记与运行期上下文。

状态与 reason 枚举在 ``prereg/0001-conformance-kit.md`` §2 预注册，事后不得放宽。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import messages as messages_mod

__all__ = [
    "PASS",
    "FAIL",
    "NOT_VERIFIED",
    "STATUSES",
    "REASONS",
    "Finding",
    "CheckSpec",
    "Context",
    "check",
    "registered_checks",
    "registered_functions",
    "run_registered_checks",
]

PASS = "PASS"
FAIL = "FAIL"
NOT_VERIFIED = "NOT_VERIFIED"
STATUSES = (PASS, FAIL, NOT_VERIFIED)

REASONS = (
    "clause_unverified",
    "manual_review",
    "input_missing",
    "not_applicable",
    "unsupported",
    "parse_error",
    "not_implemented",
)


@dataclass(frozen=True)
class Finding:
    check_id: str
    clause_id: str
    status: str
    message: str
    reason: Optional[str] = None
    evidence: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "check_id": self.check_id,
            "clause_id": self.clause_id,
            "status": self.status,
            "message": self.message,
        }
        if self.reason is not None:
            out["reason"] = self.reason
        if self.evidence:
            out["evidence"] = self.evidence
        return out


@dataclass(frozen=True)
class CheckSpec:
    check_id: str
    clause_id: str
    title: str
    fields: Tuple[str, ...] = ()


_SPECS: Dict[str, Dict[str, CheckSpec]] = {}
_FUNCS: Dict[str, Dict[str, Callable[["Context"], Finding]]] = {}


def check(kit_id: str, check_id: str, clause_id: str, title: str, fields: Tuple[str, ...] = ()):
    """登记一个机器检查项。"""

    def decorator(func: Callable[["Context"], Finding]) -> Callable[["Context"], Finding]:
        specs = _SPECS.setdefault(kit_id, {})
        if check_id in specs:
            raise ValueError("duplicate check id %r in kit %r" % (check_id, kit_id))
        specs[check_id] = CheckSpec(check_id, clause_id, title, tuple(fields))
        _FUNCS.setdefault(kit_id, {})[check_id] = func
        return func

    return decorator


def registered_checks(kit_id: str) -> List[CheckSpec]:
    return sorted(_SPECS.get(kit_id, {}).values(), key=lambda s: s.check_id)


def registered_functions(kit_id: str) -> Dict[str, Callable[["Context"], Finding]]:
    return dict(_FUNCS.get(kit_id, {}))


def run_registered_checks(kit_id: str, ctx: "Context") -> List[Finding]:
    funcs = registered_functions(kit_id)
    out: List[Finding] = []
    for spec in registered_checks(kit_id):
        out.append(funcs[spec.check_id](ctx))
    return out


class Context:
    """运行期上下文：输入、目录、模板渲染与 Finding 构造。"""

    def __init__(
        self,
        *,
        kit_id: str,
        kit_version: str,
        input_path: str,
        input_name: str,
        data: bytes,
        catalog,
        message_templates: Dict[str, Any],
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.kit_id = kit_id
        self.kit_version = kit_version
        self.input_path = input_path
        self.input_name = input_name
        self.data = data
        self.catalog = catalog
        self.templates = message_templates
        self.meta = meta or {}
        self._cache: Dict[str, Any] = {}

    # ---------------------------------------------------------------- 便捷
    @property
    def text(self) -> str:
        if "text" not in self._cache:
            self._cache["text"] = self.data.decode("utf-8", errors="replace")
        return self._cache["text"]

    def cached(self, key: str, builder: Callable[[], Any]) -> Any:
        if key not in self._cache:
            self._cache[key] = builder()
        return self._cache[key]

    # ---------------------------------------------------------------- Finding
    def clause(self, clause_id: str):
        return self.catalog.clause(clause_id)

    def common_fields(self, check_id: str, clause_id: str, status: str, reason: Optional[str]) -> Dict[str, Any]:
        clause = self.clause(clause_id)
        standard = self.catalog.standard(clause.standard_id)
        return {
            "check_id": check_id,
            "clause_id": clause_id,
            "clause_locator": clause.locator,
            "standard_id": standard.id,
            "standard_version": standard.version,
            "kit_id": self.kit_id,
            "input_name": self.input_name,
            "status": status,
            "reason": reason or "",
            "detail": "",
        }

    def finding(
        self,
        check_id: str,
        status: str,
        *,
        reason: Optional[str] = None,
        evidence: Optional[Dict[str, Any]] = None,
        detail: str = "",
        **fields: Any,
    ) -> Finding:
        if status not in STATUSES:
            raise ValueError("unknown status %r" % status)
        if status == NOT_VERIFIED and not reason:
            raise ValueError("NOT_VERIFIED requires a reason")
        if reason is not None and reason not in REASONS:
            raise ValueError("unknown reason %r" % reason)
        if status != NOT_VERIFIED and reason is not None:
            raise ValueError("reason is only allowed for NOT_VERIFIED")
        spec = _SPECS.get(self.kit_id, {}).get(check_id)
        if spec is None:
            raise ValueError("check %r is not registered in kit %r" % (check_id, self.kit_id))
        clause_id = spec.clause_id
        payload = self.common_fields(check_id, clause_id, status, reason)
        payload["detail"] = detail
        for key, value in fields.items():
            if key not in spec.fields:
                raise ValueError(
                    "check %r does not declare template field %r" % (check_id, key)
                )
            payload[key] = value
        message = messages_mod.render(self.templates, check_id, status, payload)
        return Finding(
            check_id=check_id,
            clause_id=clause_id,
            status=status,
            message=message,
            reason=reason,
            evidence=dict(evidence or {}),
        )
