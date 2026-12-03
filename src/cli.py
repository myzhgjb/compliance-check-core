"""CLI 演示入口：选框架 -> 生成清单 -> 登记证据 -> 检查 -> 缺口 -> 整改。

用法：
  python -m src.cli demo            # 数据合规框架完整演示
  python -m src.cli frameworks      # 打印内置框架清单
"""

from __future__ import annotations

import sys

from .analysis import GapAnalyzer, RemediationPlan
from .checklist import ChecklistEngine
from .evidence import EvidenceStore, STATUS_CN, days_from_today
from .framework import FRAMEWORK_SPECS, build_framework
from .runner import CheckRunner


FACTS = {
    "legal_basis": "已取得个人同意，并为履行合同所必需",
    "privacy_notice": "隐私政策已告知处理目的、方式与保存期限",
    "data_inventory": "完成数据资产分类分级",
    "access_control": "落实最小权限与审批流程",
    "third_party_share": "仅有口头约定，尚未签署任何书面文件",
}

MANUAL_DECISIONS = {"DC-09": "通过"}


def demo() -> None:
    print("=" * 60)
    print("企业合规检查清单引擎 - 核心流程演示")
    print("=" * 60)

    # 1) 选择框架
    print("\n[1] 选择合规框架：ComplianceFramework")
    framework = build_framework("数据合规")
    print(f"  框架名称：{framework.name}")
    print(f"  框架说明：{framework.description}")
    print(f"  检查项总数：{framework.size()}（必检 {len(framework.mandatory_items())} / 选检 {len(framework.optional_items())}）")

    # 2) 生成清单
    print("\n[2] 生成检查清单：ChecklistEngine")
    engine = ChecklistEngine(framework)
    items = engine.generate(include_optional=True)
    summary = engine.summary_for(items)
    print(f"  清单统计：{summary['total']} 项，必检 {summary['mandatory']} / 选检 {summary['optional']}，规则分布 {summary['by_type']}")
    for line in engine.to_lines(items)[:6]:
        print("  " + line)
    print(f"  ... 其余 {len(items) - 6} 项省略")

    # 3) 登记证据
    print("\n[3] 登记证据材料：EvidenceStore")
    store = EvidenceStore()
    store.register("EV-RETENTION", "DC-06", "数据留存期限表", expires_on=days_from_today(180))
    store.verify("EV-RETENTION")
    store.register("EV-INCIDENT", "DC-07", "应急预案及演练记录")
    store.submit("EV-INCIDENT")
    store.register("EV-OUTBOUND", "DC-04", "数据出境评估表", expires_on=days_from_today(-10))
    store.verify("EV-OUTBOUND")
    expired = store.refresh_expired()
    print(f"  已登记 {len(store.items)} 份证据，状态分布：{store.status_summary()}")
    print(f"  过期扫描标记：{expired}（{STATUS_CN['expired']}）")

    # 4) 执行检查
    print("\n[4] 执行检查：CheckRunner（规则校验 + 人工确认）")
    runner = CheckRunner(store)
    results = runner.run_all(items, FACTS, MANUAL_DECISIONS)
    passed = sum(1 for r in results if r.passed)
    print(f"  通过 {passed}/{len(results)}：")
    for result in results:
        flag = "通过" if result.passed else "未通过"
        print(f"  [{flag}] {result.item_id} {result.title}（{result.mode}）：{result.reason}")

    # 5) 缺口分析
    print("\n[5] 缺口分析：GapAnalyzer")
    gaps = GapAnalyzer.analyze(results)
    print(f"  共发现 {len(gaps)} 个缺口，排序：{GapAnalyzer.summary(gaps)}")
    for gap in gaps:
        print(f"  {gap.item_id} {gap.title} 风险={gap.risk} 得分={gap.score} 证据={gap.evidence_status}")

    # 6) 整改计划
    print("\n[6] 生成整改计划：RemediationPlan")
    actions = RemediationPlan().build(gaps)
    print(RemediationPlan.to_text(actions))
    print("\n演示完成。")


def show_frameworks() -> None:
    print("内置合规框架：")
    for name, spec in FRAMEWORK_SPECS.items():
        framework = build_framework(name)
        print(f"  {name}：{len(framework.items)} 项（必检 {len(framework.mandatory_items())}）")
        print(f"    {spec['description']}")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if cmd == "demo":
        demo()
    elif cmd == "frameworks":
        show_frameworks()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
