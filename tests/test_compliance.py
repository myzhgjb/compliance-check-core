"""合规检查引擎单元测试：框架、清单、证据、检查、缺口与整改。

运行：python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis import GapAnalyzer, RemediationPlan  # noqa: E402
from src.checklist import ChecklistEngine  # noqa: E402
from src.evidence import Evidence, EvidenceStore, days_from_today  # noqa: E402
from src.framework import FRAMEWORK_SPECS, build_framework  # noqa: E402
from src.runner import CheckResult, CheckRunner  # noqa: E402


class TestFramework(unittest.TestCase):
    def test_builtin_frameworks(self):
        self.assertEqual(set(FRAMEWORK_SPECS), {"数据合规", "劳动合规", "财务合规"})
        framework = build_framework("数据合规")
        self.assertEqual(framework.size(), 9)
        self.assertEqual(len(framework.mandatory_items()), 6)
        self.assertEqual(len(framework.optional_items()), 3)

    def test_lookup(self):
        framework = build_framework("数据合规")
        self.assertEqual(framework.get("DC-06").title, "留存期限管理")
        with self.assertRaises(KeyError):
            framework.get("NO-SUCH")

    def test_unknown_framework(self):
        with self.assertRaises(ValueError):
            build_framework("不存在")

    def test_independent_instances(self):
        first = build_framework("数据合规")
        second = build_framework("数据合规")
        self.assertIsNot(first.items, second.items)


class TestChecklist(unittest.TestCase):
    def setUp(self):
        self.engine = ChecklistEngine(build_framework("数据合规"))

    def test_generate_all(self):
        self.assertEqual(len(self.engine.generate()), 9)

    def test_mandatory_only(self):
        items = self.engine.generate(include_optional=False)
        self.assertEqual(len(items), 6)
        self.assertTrue(all(item.mandatory for item in items))

    def test_category_filter(self):
        items = self.engine.generate(category="劳动")
        self.assertEqual(items, [])

    def test_summary_and_lines(self):
        items = self.engine.generate()
        summary = self.engine.summary_for(items)
        self.assertEqual(summary["framework"], "数据合规")
        self.assertEqual(summary["by_type"], {"keyword": 5, "evidence": 3, "manual": 1})
        lines = self.engine.to_lines(items)
        self.assertIn("[必检] DC-01", lines[0])


class TestEvidence(unittest.TestCase):
    def setUp(self):
        self.store = EvidenceStore()

    def test_status_flow(self):
        ev = self.store.register("E1", "DC-01", "同意记录")
        self.assertEqual(ev.status, "pending")
        self.store.submit("E1")
        self.assertEqual(ev.status, "submitted")
        self.store.verify("E1")
        self.assertTrue(ev.is_valid())
        with self.assertRaises(ValueError):
            self.store.submit("E1")

    def test_validity(self):
        ev = Evidence("E2", "DC-02", "说明", "verified", "2026-01-01")
        self.assertFalse(ev.is_valid(date(2026, 2, 1)))
        self.assertTrue(ev.is_valid(date(2025, 12, 1)))
        self.assertFalse(Evidence("E3", "DC-02", "说明", "submitted").is_valid())

    def test_expiry_scan(self):
        self.store.register("E4", "DC-01", "旧证据", expires_on="2026-01-01")
        self.store.verify("E4")
        self.store.register("E5", "DC-01", "新证据", expires_on=days_from_today(60, date(2026, 1, 1)))
        self.store.verify("E5")
        changed = self.store.refresh_expired(date(2026, 2, 1))
        self.assertEqual(changed, ["E4"])
        self.assertEqual(self.store.status_summary(), {"pending": 0, "submitted": 0, "verified": 1, "expired": 1})

    def test_errors(self):
        self.store.register("E6", "DC-01", "证据")
        with self.assertRaises(ValueError):
            self.store.register("E6", "DC-01", "证据")
        with self.assertRaises(KeyError):
            self.store.verify("NO-SUCH")


class TestRunner(unittest.TestCase):
    def setUp(self):
        self.framework = build_framework("数据合规")
        self.store = EvidenceStore()
        self.runner = CheckRunner(self.store)

    def test_keyword_pass_and_fail(self):
        passed = self.runner.run(self.framework.get("DC-01"), {"legal_basis": "已取得同意"})
        self.assertTrue(passed.passed)
        self.assertEqual(passed.mode, "auto")
        failed = self.runner.run(self.framework.get("DC-02"), {"privacy_notice": "仅告知处理目的"})
        self.assertFalse(failed.passed)
        self.assertIn("缺少关键词", failed.reason)

    def test_evidence_rule(self):
        item = self.framework.get("DC-06")
        self.assertFalse(self.runner.run(item, {}).passed)
        self.store.register("EV-RETENTION", "DC-06", "留存表")
        self.store.submit("EV-RETENTION")
        self.assertFalse(self.runner.run(item, {}).passed)
        self.store.verify("EV-RETENTION")
        self.assertTrue(self.runner.run(item, {}).passed)

    def test_manual_modes(self):
        item = self.framework.get("DC-09")
        self.assertFalse(self.runner.run(item, {}).passed)
        self.assertTrue(self.runner.run(item, {}, {"DC-09": "通过"}).passed)
        keyword_item = self.framework.get("DC-01")
        forced = self.runner.run(keyword_item, {}, {"DC-01": True}, mode="manual")
        self.assertTrue(forced.passed)
        self.assertEqual(forced.mode, "manual")
        with self.assertRaises(ValueError):
            self.runner.run(item, {}, mode="unknown")

    def test_run_all(self):
        facts = {
            "legal_basis": "同意",
            "privacy_notice": "处理目的 保存期限",
            "data_inventory": "分类 分级",
            "access_control": "最小权限 审批",
        }
        results = self.runner.run_all(self.framework.mandatory_items(), facts)
        self.assertEqual(len(results), 6)
        self.assertTrue(all(isinstance(r, CheckResult) for r in results))


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.results = [
            CheckResult("A1", "制度缺失", False, "auto", "缺少关键词", "-", True, "数据"),
            CheckResult("A2", "证据过期", False, "auto", "证据过期", "过期", True, "数据"),
            CheckResult("A3", "可选培训", False, "manual", "未确认", "-", False, "劳动"),
            CheckResult("A4", "已通过", True, "auto", "命中", "-", True, "数据"),
        ]

    def test_gap_sorting(self):
        gaps = GapAnalyzer.analyze(self.results)
        self.assertEqual([g.item_id for g in gaps], ["A1", "A2", "A3"])
        self.assertEqual([g.risk for g in gaps], ["high", "high", "low"])
        self.assertEqual(GapAnalyzer.summary(gaps), {"total": 3, "high": 2, "medium": 0, "low": 1, "mandatory": 2})

    def test_missing_evidence_flag(self):
        gaps = GapAnalyzer.analyze(self.results)
        self.assertFalse(gaps[0].missing_evidence)
        self.assertTrue(gaps[1].missing_evidence)

    def test_plan(self):
        gaps = GapAnalyzer.analyze(self.results)
        plan = RemediationPlan(reference_date=date(2026, 1, 1))
        actions = plan.build(gaps)
        self.assertEqual(actions[0]["priority"], "P0")
        self.assertEqual(actions[0]["due_date"], "2026-01-08")
        self.assertEqual(actions[0]["owner"], "数据保护官")
        self.assertEqual(actions[2]["owner"], "人力资源部")
        self.assertEqual(actions[2]["priority"], "P2")
        self.assertIn("P0", RemediationPlan.to_text(actions))

    def test_empty_plan(self):
        self.assertEqual(RemediationPlan().build([]), [])
        self.assertIn("无待整改项", RemediationPlan.to_text([]))


if __name__ == "__main__":
    unittest.main()
