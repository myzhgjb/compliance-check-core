"""缺口分析与整改计划：把未通过项按风险排序并转成可执行的整改动作。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .runner import CheckResult

RISK_SCORE = {"high": 100, "medium": 60, "low": 30}
PRIORITY = {"high": "P0", "medium": "P1", "low": "P2"}
DUE_DAYS = {"high": 7, "medium": 15, "low": 30}
OWNER_BY_CATEGORY = {"数据": "数据保护官", "劳动": "人力资源部", "财务": "财务部"}


@dataclass
class Gap:
    """一个合规缺口。"""

    item_id: str
    title: str
    reason: str
    mandatory: bool
    category: str
    evidence_status: str
    missing_evidence: bool
    risk: str
    score: int

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "title": self.title,
            "reason": self.reason,
            "mandatory": self.mandatory,
            "category": self.category,
            "evidence_status": self.evidence_status,
            "missing_evidence": self.missing_evidence,
            "risk": self.risk,
            "score": self.score,
        }


class GapAnalyzer:
    """从未通过的结果中识别缺口，按风险从高到低排序。"""

    @staticmethod
    def analyze(results: list[CheckResult]) -> list[Gap]:
        gaps = []
        for result in results:
            if result.passed:
                continue
            evidence_problem = result.evidence_status in {"未登记", "待提交", "已提交", "过期"}
            if result.mandatory:
                risk = "high"
            elif evidence_problem:
                risk = "medium"
            else:
                risk = "low"
            gaps.append(
                Gap(
                    item_id=result.item_id,
                    title=result.title,
                    reason=result.reason,
                    mandatory=result.mandatory,
                    category=result.category,
                    evidence_status=result.evidence_status,
                    missing_evidence=evidence_problem,
                    risk=risk,
                    score=RISK_SCORE[risk],
                )
            )
        gaps.sort(key=lambda g: (-g.score, g.item_id))
        return gaps

    @staticmethod
    def summary(gaps: list[Gap]) -> dict:
        return {
            "total": len(gaps),
            "high": sum(1 for g in gaps if g.risk == "high"),
            "medium": sum(1 for g in gaps if g.risk == "medium"),
            "low": sum(1 for g in gaps if g.risk == "low"),
            "mandatory": sum(1 for g in gaps if g.mandatory),
        }


class RemediationPlan:
    """把缺口转成带责任人、期限和优先级的整改计划。"""

    def __init__(self, reference_date: date | None = None):
        self.reference_date = reference_date or date.today()

    def build(self, gaps: list[Gap]) -> list[dict]:
        actions = []
        for gap in gaps:
            due = self.reference_date + timedelta(days=DUE_DAYS[gap.risk])
            actions.append(
                {
                    "item_id": gap.item_id,
                    "title": gap.title,
                    "risk": gap.risk,
                    "priority": PRIORITY[gap.risk],
                    "owner": OWNER_BY_CATEGORY.get(gap.category, "合规部"),
                    "due_date": due.isoformat(),
                    "action": self._action_text(gap),
                    "reason": gap.reason,
                }
            )
        return actions

    @staticmethod
    def _action_text(gap: Gap) -> str:
        if gap.missing_evidence:
            return f"补齐并核验「{gap.title}」的证据材料，整改后重新执行检查"
        return f"修订「{gap.title}」的相关制度或记录，整改后重新执行检查"

    @staticmethod
    def to_text(actions: list[dict]) -> str:
        lines = []
        for action in actions:
            lines.append(
                f"  [{action['priority']}] {action['item_id']} {action['title']} "
                f"风险={action['risk']} 责任人={action['owner']} 期限={action['due_date']}"
            )
            lines.append(f"       动作：{action['action']}")
        return "\n".join(lines) if lines else "  无待整改项"
