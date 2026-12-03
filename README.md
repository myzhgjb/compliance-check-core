# compliance-check-core — 企业合规检查清单引擎（核心功能精简实现）

> 用 Python 标准库实现合规检查的完整闭环：**框架定义 / 清单生成 / 证据跟踪 / 自动与人工双模式检查 / 缺口分析 / 整改计划**。零第三方依赖，开箱即跑。

本项目是「GitHub 简历贡献」系列法律领域的一个工程演示项目。它把 GRC（治理、风险与合规）产品中最值得学习的架构内核抽出来，做成一个人人能读懂、能运行、能改的完整实现。

## 一、它解决什么问题

| 痛点 | 本项目的解法 |
| --- | --- |
| 合规要求散落在各处 | `ComplianceFramework` 把检查项、依据、必检标记、校验规则收敛成一份定义 |
| 每次检查范围不一样 | `ChecklistEngine` 支持必检/选检、按类别过滤与统计 |
| 证据材料状态说不清 | `EvidenceStore` 跟踪待提交/已提交/已核验/过期，并自动扫描到期日 |
| 有些项能自动判定，有些必须人工 | `CheckRunner` 支持 keyword / evidence 自动规则与 manual 人工确认双模式 |
| 失败项一堆，不知道先改哪个 | `GapAnalyzer` 按风险等级排序，输出结构化缺口 |
| 整改没有责任人 | `RemediationPlan` 按类别分配责任人、期限与优先级 |

## 二、核心架构

```
框架定义 dict ──► ComplianceFramework ──► ChecklistEngine（清单 + 统计）
                                              │
   facts ─────────────────────────┐           │
   manual_decisions ──────────────┼──► CheckRunner ◄── EvidenceStore（状态机 + 过期扫描）
                                  │           │
                                  └───────────┘
                                              ▼
                                  GapAnalyzer（排序/分级）
                                              ▼
                                  RemediationPlan（责任人/期限/优先级）
```

关键设计：

- **规则即数据**：检查项的 `rule` 是普通 dict，`keyword` / `evidence` / `manual` 三种类型，新增检查项不需要写新代码。
- **证据有效性是复合判断**：必须 `status == verified` 且未过有效期；`refresh_expired()` 会把到期的已核验材料自动打回「过期」。
- **人工确认兜底**：规则类型为 `manual` 或调用时指定 `mode="manual"`，都必须提供人工决策，否则判为未通过，避免自动系统越权下结论。
- **风险分级**：必检项未通过 = 高风险；选检项证据问题 = 中风险；其他选检项 = 低风险。整改期限分别 7 / 15 / 30 天。

## 三、目录结构

```
compliance-check/
├── src/
│   ├── __init__.py
│   ├── framework.py  # CheckItem / ComplianceFramework / 3 套内置框架
│   ├── checklist.py  # ChecklistEngine 清单生成与统计
│   ├── evidence.py   # Evidence / EvidenceStore 状态机与过期扫描
│   ├── runner.py     # CheckResult / CheckRunner 双模式检查
│   ├── analysis.py   # Gap / GapAnalyzer / RemediationPlan
│   └── cli.py        # 命令行演示入口
├── tests/
│   ├── test_compliance.py  # 20 项单元测试
│   └── make_screenshots.py # 截图生成脚本
├── screenshots/
│   ├── 01-cli-demo.png
│   └── 02-unit-tests.png
└── README.md
```

## 四、运行过程（本人实测，Windows + Python 3.13）

### 环境要求

仅 Python 3.8+，无需 pip 安装任何包。生成截图时才需要 Pillow（可选）。

### 步骤 1：运行合规检查演示

```bash
cd compliance-check
python -m src.cli demo
```

实际输出见截图 `screenshots/01-cli-demo.png`：

![CLI 演示](screenshots/01-cli-demo.png)

演示依次验证六件事：

1. **选择框架**：数据合规框架，9 个检查项（必检 6 / 选检 3）
2. **生成清单**：规则分布 keyword 5 / evidence 3 / manual 1
3. **登记证据**：3 份材料，状态为已核验 / 已提交 / 过期，过期扫描自动标记 `EV-OUTBOUND`
4. **执行检查**：通过 6/9；`DC-01~03/05/06` 规则校验通过，`DC-09` 人工确认通过，`DC-04/07/08` 未通过
5. **缺口分析**：3 个缺口按风险排序 —— DC-07 高、DC-04 中、DC-08 低
6. **整改计划**：P0/P1/P2 三档，责任人数据保护官，期限 7/15/30 天

### 步骤 2：运行单元测试

```bash
python -m unittest discover -s tests -v
```

实际输出见截图 `screenshots/02-unit-tests.png`：

![单元测试](screenshots/02-unit-tests.png)

20 项测试覆盖框架定义与隔离、清单过滤与统计、证据状态流转与到期扫描、关键词/证据/人工三种规则、缺口分级排序、整改责任人/期限/优先级，全部通过。

### 步骤 3：查看内置框架

```bash
python -m src.cli frameworks
```

输出三套框架及检查项数量。新增框架只需往 `FRAMEWORK_SPECS` 追加一个 dict，其余模块无需改动。

### 步骤 4：重新生成截图（可选）

```bash
pip install pillow
python tests/make_screenshots.py
```

脚本用 `C:/Windows/Fonts/msyh.ttc` 渲染中文，并以 `stderr=subprocess.STDOUT` 捕获 unittest 输出，保证截图里的中文和测试结果与终端一致。

## 五、和真实 GRC 系统的差距

这是教学向精简实现，刻意省略了：真实法规规则库、证据文件存储与OCR、审批流与工作流引擎、人员/部门权限体系、审计日志、多框架同时评估与仪表盘。保留的是最核心的设计思想——**清单可配置 + 证据可追踪 + 双模式检查 + 整改可落地**。核心代码约 520 行，适合作为理解合规检查产品的入口。

## 六、免责声明

**本项目是工程演示，内置框架与「依据」为教学示例描述，不构成法律意见。** 真实合规判断需结合具体行业、地区与最新法规，并咨询具备资质的专业人士。

## 七、许可

MIT — 可自由使用、修改、商用。
