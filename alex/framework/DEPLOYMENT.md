# Alex 团队混合部署配置

> 方案 C：云服务器（大脑）+ 本地 PC（手脚）

---

## 部署拓扑

```
┌─────────────────────────────────────┐
│         云服务器 (Ubuntu)            │
│         IP: (待配置)                 │
│                                     │
│  🧠 大脑层                          │
│  ├── Alex (大总管)                  │
│  ├── Alex_PMO (项目管理)            │
│  ├── Alex_Dev (代码开发)            │
│  ├── Alex_Research (深度研究)       │
│  ├── Alex_AutoTest (自动化测试)     │
│  └── Alex_QA (测试策略制定)         │
│                                     │
│  MCP: Bash, WebSearch, WebFetch     │
│  Git: 唯一真相源 (Origin)           │
└──────────────┬──────────────────────┘
               │  git push/pull
               │  (同一仓库，不同分支或同分支)
               ▼
┌─────────────────────────────────────┐
│         本地 PC (Windows)           │
│         D:\VSCodeProjects           │
│                                     │
│  🖐️ 手脚层                          │
│  ├── Alex_Ops (桌面操作)            │
│  │   ├── Jenkins CDP 部署           │
│  │   ├── 钉钉截图                   │
│  │   └── WPS/MobaXterm 操作        │
│  ├── Alex_Infra (本地运维)          │
│  └── Alex_OpsTest (本地部署验证)    │
│                                     │
│  MCP: native-devtools, CDP, Bash    │
└─────────────────────────────────────┘
```

---

## 助手分派表

| 助手 | 主要运行位置 | 需要本地协助时 | 同步方式 |
|------|:-----------:|---------------|----------|
| **Alex** (大总管) | ☁️ 云端 | — | Git |
| **Alex_PMO** (项目管理) | ☁️ 云端 | — | Git (看板文件) |
| **Alex_Dev** (代码开发) | ☁️ 云端 | 本地跑测试 | Git push/pull |
| **Alex_Research** (深度研究) | ☁️ 云端 | — | 无 |
| **Alex_QA** (功能测试) | ☁️ 云端 | 本地执行手工测试 | PMO 登记 → 本地执行 → 结果回写 |
| **Alex_AutoTest** (自动化测试) | ☁️ 云端 | 本地 CI 触发 | Git |
| **Alex_Ops** (运营操作) | 🖥️ 本地 | — | Git + PMO 看板 |
| **Alex_OpsTest** (运维测试) | 🖥️ 本地 | — | Git + PMO 看板 |
| **Alex_Infra** (系统运维) | 🖥️ 本地 | — | Git + PMO 看板 |

---

## 跨节点协作流程

### 场景 1：用户要求部署 EMS
```
用户 → 云端 Alex → 云端 PMO 登记 TASK
  → PMO 在看板标注 "等待本地 Alex_Ops 执行"
  → 用户在本地 PC 打开 Claude Code
  → 本地 Alex 读取 PMO 看板，发现有待办任务
  → 本地 Alex_Ops 执行 jenkins-ems-deploy
  → 完成后更新看板 Done
  → 云端 PMO 看到 Done，通知用户
```

### 场景 2：用户要求调研方案然后实现
```
用户 → 云端 Alex
  → 云端 Alex_Research 调研（全云端，即时）
  → 调研结果写入 alex/team/alex-research/workflows/
  → 云端 Alex_Dev 实现代码（全云端）
  → git push
  → 用户在本地 PC git pull 获取代码
```

### 场景 3：用户查看本周进度
```
用户 → 云端 Alex → PMO 读取看板 → 即时回复
（全云端，不需要本地 PC 开机）
```

---

## 同步机制

### Git 仓库角色
```
云服务器: Remote Origin (git@cloud-server:/opt/alex-workspace.git)
本地 PC:   Working Copy (D:\VSCodeProjects)
```

### 同步节奏
| 内容 | 频率 | 触发方 |
|------|------|--------|
| PMO 看板更新 | 每次任务状态变更 | 执行方 |
| 工作流文件 | 新建/优化时 | 云端/本地均可 |
| 框架文档 | 踩坑后 | 任意节点 |

### PMO 看板的跨节点语义
看板文件 `alex/team/alex-pmo/tracking/kanban.md` 是唯一真相源，无论从云端还是本地读取。

新增字段指示任务执行位置：
```markdown
| **执行位置** | ☁️ 云端 / 🖥️ 本地 |
```

---

## 待配置项

| 项目 | 当前状态 | 说明 |
|------|----------|------|
| 云服务器 IP | ⏳ 待提供 | 用户提供 SSH 连接信息 |
| Git Remote | ⏳ 待配置 | `git remote add origin <cloud-url>` |
| SSH Key | ⏳ 待生成 | `ssh-keygen` 后把公钥加到云端 |
| Claude Code CLI (云端) | ⏳ 待安装 | `npm install -g @anthropic-ai/claude-code` |
| 云端 `.mcp.cloud.json` | ✅ 已创建 | 仅 Bash + WebSearch |
| 本地 `.mcp.local.json` | ✅ 已创建 | native-devtools + CDP |

---

## 用户日常使用方式

**不变**：你只需要说"Alex，做 X"。Alex 会自动判断任务需要云端还是本地执行。

**唯一的变化**：有些操作（如 Jenkins 部署、钉钉截图）需要你的本地 PC 开机且 Chrome 以调试模式运行。Alex 会在 PMO 看板中标注，你下次打开本地 Claude Code 时自动执行。
