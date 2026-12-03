"""合规框架定义：检查项、依据、必检/选检标记与校验规则。

规则用 dict 描述，三种类型：
  keyword  —— 检查 facts 中某个字段是否包含指定关键词
  evidence —— 检查指定证据是否已核验且未过期
  manual   —— 交给人工确认
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CheckItem:
    """一个检查项。"""

    item_id: str
    title: str
    requirement: str
    basis: str
    category: str
    mandatory: bool = True
    evidence_required: bool = True
    rule: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "title": self.title,
            "requirement": self.requirement,
            "basis": self.basis,
            "category": self.category,
            "mandatory": self.mandatory,
            "evidence_required": self.evidence_required,
            "rule": self.rule,
        }


@dataclass
class ComplianceFramework:
    """一类合规框架，如数据合规、劳动合规、财务合规。"""

    name: str
    description: str
    items: list[CheckItem]

    def mandatory_items(self) -> list[CheckItem]:
        return [item for item in self.items if item.mandatory]

    def optional_items(self) -> list[CheckItem]:
        return [item for item in self.items if not item.mandatory]

    def get(self, item_id: str) -> CheckItem:
        for item in self.items:
            if item.item_id == item_id:
                return item
        raise KeyError(f"检查项不存在: {item_id}")

    def size(self) -> int:
        return len(self.items)


# 内置示例框架（依据为演示用描述，不是法律条文原文）。
FRAMEWORK_SPECS: dict[str, dict] = {
    "数据合规": {
        "description": "围绕个人信息处理、数据安全与留存的基础检查项",
        "items": [
            {
                "item_id": "DC-01", "title": "处理合法性基础", "category": "数据",
                "requirement": "处理个人信息应取得同意或具备其他合法性基础",
                "basis": "个人信息保护法 第十三条（示例描述）",
                "rule": {"type": "keyword", "field": "legal_basis", "contains": ["同意"], "min_hits": 1},
            },
            {
                "item_id": "DC-02", "title": "告知事项完整", "category": "数据",
                "requirement": "处理前告知处理目的、方式与保存期限",
                "basis": "个人信息保护法 第十七条（示例描述）",
                "rule": {"type": "keyword", "field": "privacy_notice", "contains": ["处理目的", "保存期限"], "min_hits": 2},
            },
            {
                "item_id": "DC-03", "title": "数据分类分级", "category": "数据",
                "requirement": "建立数据资产清单并完成分类分级",
                "basis": "数据安全法 第二十一条（示例描述）",
                "rule": {"type": "keyword", "field": "data_inventory", "contains": ["分类", "分级"], "min_hits": 2},
            },
            {
                "item_id": "DC-04", "title": "数据出境评估", "category": "数据",
                "requirement": "向境外提供个人信息应完成评估并留存证明",
                "basis": "个人信息保护法 第三十八条（示例描述）",
                "mandatory": False,
                "rule": {"type": "evidence", "evidence_id": "EV-OUTBOUND"},
            },
            {
                "item_id": "DC-05", "title": "访问权限控制", "category": "数据",
                "requirement": "按最小权限原则授权，离职及时回收",
                "basis": "网络数据安全管理条例（示例描述）",
                "rule": {"type": "keyword", "field": "access_control", "contains": ["最小权限", "审批"], "min_hits": 2},
            },
            {
                "item_id": "DC-06", "title": "留存期限管理", "category": "数据",
                "requirement": "按最小必要期限保存并到期删除",
                "basis": "个人信息保护法 第十九条（示例描述）",
                "rule": {"type": "evidence", "evidence_id": "EV-RETENTION"},
            },
            {
                "item_id": "DC-07", "title": "应急预案", "category": "数据",
                "requirement": "制定数据安全事件应急预案并演练",
                "basis": "数据安全法 第二十九条（示例描述）",
                "rule": {"type": "evidence", "evidence_id": "EV-INCIDENT"},
            },
            {
                "item_id": "DC-08", "title": "第三方共享协议", "category": "数据",
                "requirement": "与数据接收方签订书面协议明确责任",
                "basis": "个人信息保护法 第二十一条（示例描述）",
                "mandatory": False,
                "rule": {"type": "keyword", "field": "third_party_share", "contains": ["书面协议"], "min_hits": 1},
            },
            {
                "item_id": "DC-09", "title": "年度合规培训", "category": "数据",
                "requirement": "组织员工完成年度数据合规培训",
                "basis": "内部合规制度",
                "mandatory": False,
                "rule": {"type": "manual"},
            },
        ],
    },
    "劳动合规": {
        "description": "劳动合同、工时与社保的基础检查项",
        "items": [
            {
                "item_id": "LC-01", "title": "书面劳动合同", "category": "劳动",
                "requirement": "用工之日起一个月内签订书面劳动合同",
                "basis": "劳动合同法 第十条（示例描述）",
                "rule": {"type": "keyword", "field": "labor_contract", "contains": ["书面"], "min_hits": 1},
            },
            {
                "item_id": "LC-02", "title": "工时与加班费", "category": "劳动",
                "requirement": "安排加班应依法支付加班费",
                "basis": "劳动法 第四十四条（示例描述）",
                "rule": {"type": "evidence", "evidence_id": "EV-OVERTIME"},
            },
            {
                "item_id": "LC-03", "title": "社保缴纳", "category": "劳动",
                "requirement": "为员工办理社会保险登记并缴费",
                "basis": "社会保险法 第五十八条（示例描述）",
                "rule": {"type": "evidence", "evidence_id": "EV-SOCIAL"},
            },
        ],
    },
    "财务合规": {
        "description": "报销、发票与反舞弊的基础检查项",
        "items": [
            {
                "item_id": "FC-01", "title": "费用报销凭证", "category": "财务",
                "requirement": "报销须附真实完整的原始凭证",
                "basis": "会计法 第九条（示例描述）",
                "rule": {"type": "keyword", "field": "expense_docs", "contains": ["发票"], "min_hits": 1},
            },
            {
                "item_id": "FC-02", "title": "关联交易审批", "category": "财务",
                "requirement": "关联交易应履行披露与审批程序",
                "basis": "企业会计准则（示例描述）",
                "rule": {"type": "evidence", "evidence_id": "EV-RELATED"},
            },
        ],
    },
}


def build_framework(name: str) -> ComplianceFramework:
    """按名称构造框架，避免共享可变对象。"""
    if name not in FRAMEWORK_SPECS:
        raise ValueError(f"未知合规框架: {name}")
    spec = FRAMEWORK_SPECS[name]
    items = [
        CheckItem(
            item_id=raw["item_id"],
            title=raw["title"],
            requirement=raw["requirement"],
            basis=raw["basis"],
            category=raw["category"],
            mandatory=raw.get("mandatory", True),
            evidence_required=raw.get("evidence_required", True),
            rule=raw["rule"],
        )
        for raw in spec["items"]
    ]
    return ComplianceFramework(name=name, description=spec["description"], items=items)
