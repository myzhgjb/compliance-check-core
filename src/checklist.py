"""清单生成：按框架产出检查项列表，支持必检/选检过滤与统计。"""

from __future__ import annotations

from .framework import CheckItem, ComplianceFramework


class ChecklistEngine:
    """把框架定义转成一次检查任务使用的清单。"""

    def __init__(self, framework: ComplianceFramework):
        self.framework = framework

    def generate(
        self,
        include_optional: bool = True,
        category: str | None = None,
    ) -> list[CheckItem]:
        """生成清单；include_optional=False 时只保留必检项。"""
        items = self.framework.items
        if not include_optional:
            items = self.framework.mandatory_items()
        if category:
            items = [item for item in items if item.category == category]
        return list(items)

    @staticmethod
    def summary(items: list[CheckItem]) -> dict:
        """统计清单规模与规则类型分布。"""
        mandatory = sum(1 for item in items if item.mandatory)
        by_type: dict[str, int] = {}
        for item in items:
            kind = item.rule.get("type", "unknown")
            by_type[kind] = by_type.get(kind, 0) + 1
        return {
            "framework": "",
            "total": len(items),
            "mandatory": mandatory,
            "optional": len(items) - mandatory,
            "by_type": by_type,
        }

    def summary_for(self, items: list[CheckItem]) -> dict:
        data = self.summary(items)
        data["framework"] = self.framework.name
        return data

    def to_lines(self, items: list[CheckItem]) -> list[str]:
        """生成可打印的清单文本。"""
        lines = []
        for item in items:
            tag = "必检" if item.mandatory else "选检"
            lines.append(f"  [{tag}] {item.item_id} {item.title}（{item.category}）")
            lines.append(f"         要求：{item.requirement}")
        return lines
