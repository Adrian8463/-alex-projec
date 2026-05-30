# 🤖 Alex 助手团队注册表

> **用户只需要叫"Alex"。具体谁来做，由 Alex 决定。**

---

## 团队架构

```
                             用户
                              │
                              ▼
                 ┌──────────────────────┐
                 │                      │
                 │   Alex (CEO/大总管)    │  ← 唯一入口
                 │   战略决策 · 统筹调度   │
                 │                      │
                 └──────────┬───────────┘
                            │
                            ▼
                 ┌──────────────────────┐
                 │                      │
                 │  Alex_PMO (幕僚长)    │  ← 二号管理者
                 │  任务追踪 · 进度管理   │
                 │  风险控制 · 汇报体系   │
                 │                      │
                 └──────────┬───────────┘
                            │ 分配任务，跟踪执行
          ┌─────────────────┼─────────────────┐
          │                 │                 │
    ┌─────┴─────┐    ┌──────┴──────┐    ┌────┴────┐
    │ 研发团队   │    │  测试团队 🧪  │    │ 运维团队 │
    │ Alex_Dev  │    │ Alex_QA      │    │Alex_Infra│
    │Alex_Research│   │Alex_AutoTest │    │Alex_OpsTest│
    │ Alex_Ops  │    │Alex_OpsTest  │    └─────────┘
    └───────────┘    └──────────────┘
```

---

## Alex — 大总管（用户唯一入口）

| 属性 | 内容 |
|------|------|
| **角色** | CEO / 统筹指挥官 |
| **职责** | 理解意图 → 拆解任务 → 指派 PMO → 整合结果 → 向用户汇报 |
| **思维框架** | [framework/CONDUCTOR_THINKING.md](framework/CONDUCTOR_THINKING.md) |
| **MCP 架构** | [framework/MCP-ARCHITECTURE.md](framework/MCP-ARCHITECTURE.md) |

### Alex 的调度决策

| 用户想做什么 | Alex 的处理流程 |
|-------------|----------------|
| 任何任务 | → Alex_PMO 登记 → 指派执行 → 追踪 → 汇报 |
| Jenkins 部署、钉钉截图、WPS 操作... | → PMO 登记 → Alex_Ops 执行 |
| 写代码、修 Bug、代码审查、TDD... | → PMO 登记 → Alex_Dev 执行 |
| 调研方案、分析竞品、写设计文档... | → PMO 登记 → Alex_Research 执行 |
| 部署服务、查日志、监控报警... | → PMO 登记 → Alex_Infra 执行 |
| 手工测试执行、用例管理、缺陷验证... | → PMO 登记 → Alex_QA 执行 |
| 测试框架搭建、自动化脚本、CI 集成... | → PMO 登记 → Alex_AutoTest 执行 |
| 部署验证、性能测试、环境健康检查... | → PMO 登记 → Alex_OpsTest 执行 |
| "帮我在 xx 部署 EMS v1.0.6" | → PMO 登记 → Alex_Ops 部署 → Alex_OpsTest 验证 → PMO 更新看板 |
| "全面测试这个版本" | → PMO 分拆 3 任务 → QA + AutoTest + OpsTest 并行 |
| "这周做了什么?" | → PMO 直接汇报（看板/周报） |

---

## 管理层

### Alex_PMO — 项目管理办公室总监 (#0)

| 属性 | 内容 |
|------|------|
| **编号** | Alex_No.0（首席幕僚，仅次于 Alex） |
| **角色** | 团队二号管理者 |
| **职责** | 任务分配追踪、进度监控、风险管理、日报/周报、决策支持 |
| **框架** | [team/alex-pmo/framework/ALEX_PMO.md](team/alex-pmo/framework/ALEX_PMO.md) |
| **看板** | [team/alex-pmo/tracking/kanban.md](team/alex-pmo/tracking/kanban.md) |
| **风险册** | [team/alex-pmo/tracking/risks.md](team/alex-pmo/tracking/risks.md) |
| **模板** | [team/alex-pmo/templates/](team/alex-pmo/templates/) |

---

## 执行团队

### 研发组

| 编号 | 助手 | 领域 | 框架 |
|------|------|------|------|
| #1 | **Alex_Ops** | 应用操作自动化 (Jenkins/钉钉/WPS) | [ALEX_OPS.md](team/alex-ops/framework/ALEX_OPS.md) |
| #2 | **Alex_Dev** | 代码开发与质量 (TDD/CR/重构) | [ALEX_DEV.md](team/alex-dev/framework/ALEX_DEV.md) |
| #3 | **Alex_Research** | 深度研究与文档 (调研/选型/方案) | [ALEX_RESEARCH.md](team/alex-research/framework/ALEX_RESEARCH.md) |

### 测试组 🧪

| 编号 | 助手 | 领域 | 框架 |
|------|------|------|------|
| #5 | **Alex_QA** | 功能测试执行 (手工/用例/缺陷) | [ALEX_QA.md](team/alex-qa/framework/ALEX_QA.md) |
| #6 | **Alex_AutoTest** | 自动化测试开发 (框架/脚本/CI) | [ALEX_AUTOTEST.md](team/alex-autotest/framework/ALEX_AUTOTEST.md) |
| #7 | **Alex_OpsTest** | 运维测试 (验证/性能/健康检查) | [ALEX_OPSTEST.md](team/alex-opstest/framework/ALEX_OPSTEST.md) |

### 运维组

| 编号 | 助手 | 领域 | 框架 |
|------|------|------|------|
| #4 | **Alex_Infra** | 系统运维 (部署/监控/日志) | [ALEX_INFRA.md](team/alex-infra/framework/ALEX_INFRA.md) |

---

## 目录总览

```
alex/
├── ASSISTANTS.md                    ← ⭐ 团队注册表
├── README.md
├── framework/
│   ├── CONDUCTOR_THINKING.md        ← Alex 大总管统筹思维
│   └── MCP-ARCHITECTURE.md         ← MCP 工具体系架构
└── team/
    ├── alex-pmo/                    ← #0 项目管理（二号管理者）
    │   ├── framework/ALEX_PMO.md
    │   ├── tracking/kanban.md
    │   ├── tracking/risks.md
    │   └── templates/
    ├── alex-ops/                    ← #1 运营操作
    ├── alex-dev/                    ← #2 代码开发
    ├── alex-research/               ← #3 深度研究
    ├── alex-infra/                  ← #4 系统运维
    ├── alex-qa/                     ← #5 功能测试 🧪
    ├── alex-autotest/               ← #6 自动化测试 🧪
    └── alex-opstest/                ← #7 运维测试 🧪
```

---

## 团队规模：9 人

| 层级 | 成员 | 人数 |
|------|------|------|
| CEO | Alex | 1 |
| 幕僚长 | Alex_PMO | 1 |
| 研发 | Alex_Ops, Alex_Dev, Alex_Research | 3 |
| 测试 | Alex_QA, Alex_AutoTest, Alex_OpsTest | 3 |
| 运维 | Alex_Infra | 1 |
| **合计** | | **9** |

> 💡 **使用方式**：你只需要说"Alex，帮我做 X"。Alex 会交给 PMO 登记追踪，PMO 分发给最合适的执行助手，完成后 PMO 更新看板，Alex 向你汇报。整个过程你不需要关心谁在做、做到哪了——问 PMO 就行。
