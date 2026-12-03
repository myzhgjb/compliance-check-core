"""证据材料登记与状态跟踪。

状态机：pending（待提交） -> submitted（已提交） -> verified（已核验）；
另外 expired（过期）用于标记核验后超过有效期的材料。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

VALID_STATUSES = {"pending", "submitted", "verified", "expired"}
STATUS_CN = {"pending": "待提交", "submitted": "已提交", "verified": "已核验", "expired": "过期"}


@dataclass
class Evidence:
    """一份证据材料。expires_on 使用 YYYY-MM-DD 字符串。"""

    evidence_id: str
    item_id: str
    name: str
    status: str = "pending"
    expires_on: str | None = None
    note: str = ""

    def is_valid(self, today: date | None = None) -> bool:
        """只有已核验且未过期的证据才算有效。"""
        if self.status != "verified":
            return False
        if not self.expires_on:
            return True
        return date.fromisoformat(self.expires_on) >= (today or date.today())

    def to_dict(self) -> dict:
        return {
            "evidence_id": self.evidence_id,
            "item_id": self.item_id,
            "name": self.name,
            "status": self.status,
            "status_cn": STATUS_CN[self.status],
            "expires_on": self.expires_on,
            "note": self.note,
        }


class EvidenceStore:
    """内存证据库，支持状态流转与过期扫描。"""

    def __init__(self) -> None:
        self.items: dict[str, Evidence] = {}

    def register(
        self,
        evidence_id: str,
        item_id: str,
        name: str,
        expires_on: str | None = None,
        note: str = "",
    ) -> Evidence:
        if evidence_id in self.items:
            raise ValueError(f"证据 ID 重复: {evidence_id}")
        evidence = Evidence(evidence_id, item_id, name, "pending", expires_on, note)
        self.items[evidence_id] = evidence
        return evidence

    def get(self, evidence_id: str) -> Evidence | None:
        return self.items.get(evidence_id)

    def submit(self, evidence_id: str) -> None:
        ev = self._require(evidence_id)
        if ev.status == "verified":
            raise ValueError("已核验的证据不能退回已提交状态")
        ev.status = "submitted"

    def verify(self, evidence_id: str) -> None:
        self._require(evidence_id).status = "verified"

    def expire(self, evidence_id: str) -> None:
        self._require(evidence_id).status = "expired"

    def for_item(self, item_id: str) -> list[Evidence]:
        return [ev for ev in self.items.values() if ev.item_id == item_id]

    def refresh_expired(self, today: date | None = None) -> list[str]:
        """扫描到期日，把过期材料标为 expired，返回被标记的 ID。"""
        today = today or date.today()
        changed = []
        for ev in self.items.values():
            if ev.expires_on and ev.status in {"submitted", "verified"}:
                if date.fromisoformat(ev.expires_on) < today:
                    ev.status = "expired"
                    changed.append(ev.evidence_id)
        return changed

    def status_summary(self) -> dict:
        counts = {status: 0 for status in VALID_STATUSES}
        for ev in self.items.values():
            counts[ev.status] += 1
        return counts

    def _require(self, evidence_id: str) -> Evidence:
        ev = self.get(evidence_id)
        if ev is None:
            raise KeyError(f"证据不存在: {evidence_id}")
        return ev


def days_from_today(days: int, today: date | None = None) -> str:
    """生成相对今天的有效期字符串，便于演示与测试。"""
    return ((today or date.today()) + timedelta(days=days)).isoformat()
