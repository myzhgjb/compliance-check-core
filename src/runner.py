"""检查执行器：逐项运行规则校验或人工确认，产出 CheckResult。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .evidence import EvidenceStore, STATUS_CN
from .framework import CheckItem


@dataclass
class CheckResult:
    """一个检查项的执行结果。"""

    item_id: str
    title: str
    passed: bool
    mode: str
    reason: str
    evidence_status: str
    mandatory: bool
    category: str

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "title": self.title,
            "passed": self.passed,
            "mode": self.mode,
            "reason": self.reason,
            "evidence_status": self.evidence_status,
            "mandatory": self.mandatory,
            "category": self.category,
        }


class CheckRunner:
    """按检查项的 rule 描述执行校验，支持 auto / manual 双模式。"""

    def __init__(self, store: EvidenceStore, today: date | None = None):
        self.store = store
        self.today = today

    def run(
        self,
        item: CheckItem,
        facts: dict,
        manual_decisions: dict | None = None,
        mode: str = "auto",
    ) -> CheckResult:
        if mode not in {"auto", "manual"}:
            raise ValueError(f"未知检查模式: {mode}")
        manual_decisions = manual_decisions or {}

        if mode == "manual" or item.rule.get("type") == "manual":
            passed, reason = self._manual(item, manual_decisions)
            used_mode = "manual"
        else:
            passed, reason = self._auto(item, facts)
            used_mode = "auto"

        return CheckResult(
            item_id=item.item_id,
            title=item.title,
            passed=passed,
            mode=used_mode,
            reason=reason,
            evidence_status=self._evidence_status(item),
            mandatory=item.mandatory,
            category=item.category,
        )

    def run_all(
        self,
        items: list[CheckItem],
        facts: dict,
        manual_decisions: dict | None = None,
    ) -> list[CheckResult]:
        return [self.run(item, facts, manual_decisions) for item in items]

    def _auto(self, item: CheckItem, facts: dict) -> tuple[bool, str]:
        rule = item.rule
        kind = rule.get("type")
        if kind == "keyword":
            text = str(facts.get(rule["field"], ""))
            hits = [k for k in rule["contains"] if k in text]
            min_hits = rule.get("min_hits", 1)
            if len(hits) >= min_hits:
                return True, f"字段 {rule['field']} 命中关键词：{'/'.join(hits)}"
            return False, f"字段 {rule['field']} 缺少关键词：{'/'.join(rule['contains'])}"

        if kind == "evidence":
            evidence_id = rule["evidence_id"]
            ev = self.store.get(evidence_id)
            if ev is None:
                return False, f"缺少证据材料 {evidence_id}"
            if ev.status == "expired" or not ev.is_valid(self.today):
                return False, f"证据 {evidence_id} 未核验或已过期（当前：{STATUS_CN[ev.status]}）"
            if ev.status != "verified":
                return False, f"证据 {evidence_id} 尚未核验（当前：{STATUS_CN[ev.status]}）"
            return True, f"证据 {evidence_id} 已核验且在有效期内"

        return False, f"未知规则类型: {kind}"

    @staticmethod
    def _manual(item: CheckItem, decisions: dict) -> tuple[bool, str]:
        decision = decisions.get(item.item_id)
        if decision is True or decision in {"pass", "通过", "yes"}:
            return True, "人工确认通过"
        if decision is False or decision in {"fail", "不通过", "no"}:
            return False, "人工确认不通过"
        return False, "需人工确认，但未提供确认结果"

    def _evidence_status(self, item: CheckItem) -> str:
        evidence_id = item.rule.get("evidence_id")
        if evidence_id:
            ev = self.store.get(evidence_id)
            return STATUS_CN[ev.status] if ev else "未登记"
        related = self.store.for_item(item.item_id)
        return STATUS_CN[related[0].status] if related else "-"
