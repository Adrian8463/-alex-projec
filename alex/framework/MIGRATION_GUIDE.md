# 云服务器迁移分析

> 2026-05-30 | 分析当前工作体系迁移到云服务器的可行性和步骤

---

## 一、当前体系资产清单

### 纯文件资产（100% 可迁移）
```
alex/                           ← Alex 团队框架
├── ASSISTANTS.md
├── README.md
├── framework/
│   ├── CONDUCTOR_THINKING.md
│   ├── MCP-ARCHITECTURE.md
│   └── MIGRATION_GUIDE.md      ← 你在这里
└── team/                       ← 9 人团队完整定义

.claude/                        ← Claude Code 配置
├── CLAUDE.md                   ← 全局指令
├── skills/                     ← 技能库
├── projects/                   ← 项目会话
└── memory/                     ← 记忆系统
```

**结论**：所有 `.md` 文件是纯文本，`git push` → `git pull` 即可迁移。

### 环境依赖资产

| 资产 | 当前环境 | 依赖 | 云迁移难度 |
|------|----------|------|------------|
| native-devtools MCP | Windows `.exe` | Windows/macOS GUI | 🔴 不能迁到无 GUI 的 Linux |
| CDP (浏览器自动化) | Chrome Windows | Chrome + GUI | 🟡 可迁到有 Chrome 的服务器 |
| IDE MCP | VS Code Windows | VS Code | 🟡 服务器一般不用 IDE |
| Bash | Git Bash (Windows) | 任意 Shell | 🟢 Linux 原生更强 |
| WebSearch/WebFetch | 内置 | 无 | 🟢 |

---

## 二、分层迁移方案

### 方案 A：纯 Linux 云服务器（如阿里云 ECS）

**可迁移**：✅ 所有文件资产 + Bash 工作流 + Web 调研能力
**不可迁移**：❌ 桌面自动化 (native-devtools)、❌ 浏览器自动化 (CDP)

```
云服务器适合的角色：
├── Alex (大总管)              ✅ 思维框架和调度逻辑
├── Alex_PMO (项目管理)        ✅ 看板/风险/日报周报
├── Alex_Dev (代码开发)        ✅ Bash + File + Git
├── Alex_Research (深度研究)   ✅ WebSearch + WebFetch
└── Alex_AutoTest (测试开发)   ✅ Bash + Test 框架
```

**部署步骤**：
```bash
# 1. 安装 Claude Code CLI
npm install -g @anthropic-ai/claude-code

# 2. 克隆项目
git clone <your-repo> /opt/alex-workspace

# 3. 配置 MCP（仅保留云端可用的）
# .mcp.json → 去掉 native-devtools，添加 headless 方案
```

### 方案 B：有桌面环境的 Windows/Linux 云服务器（如 Azure VM / AWS WorkSpaces）

**可迁移**：✅ 全部资产
**前提**：服务器需要有 GUI 桌面环境

```
完整能力：
├── 全部 9 个 Alex 团队成员        ✅
├── native-devtools (桌面自动化)   ✅ 需安装对应平台的二进制
├── CDP (浏览器自动化)             ✅ 需安装 Chrome
├── IDE                            ✅ 需安装 VS Code
└── Bash                           ✅
```

**依赖安装清单**：
```bash
# Linux GUI 环境
sudo apt install xdotool x11-utils    # native-devtools 依赖

# macOS 环境
# (macOS 自带 Accessibility API，native-devtools 原生支持)

# Chrome (CDP)
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
sudo apt install google-chrome-stable
```

### 方案 C：混合架构（推荐）

**核心思路**：云服务器做"大脑"，本地 PC 做"手脚"。

```
┌─────────────────────────┐
│  云服务器 (大脑)         │
│  - Alex 大总管           │
│  - Alex_PMO 项目管理     │
│  - Alex_Dev 代码开发     │
│  - Alex_Research 调研    │
│  - Git 仓库 (唯一真相源)  │
└───────────┬─────────────┘
            │ git push/pull
            ▼
┌─────────────────────────┐
│  本地 PC (手脚)          │
│  - Alex_Ops 桌面操作     │
│  - 钉钉/WPS/浏览器操控    │
│  - native-devtools MCP   │
└─────────────────────────┘
```

**优势**：
- 云服务器 7×24 运行，处理调研、开发、追踪
- 本地 PC 处理需要 GUI 的操作
- 同一个 Git 仓库同步，PMO 看板全局一致
- 用户可以在任何地方通过 Claude Code CLI 连接到云上的 Alex

---

## 三、MCP 配置适配

### 当前 `.mcp.json`（Windows Only）
```json
{
  "mcpServers": {
    "native-devtools": {
      "command": "D:/software/.../native-devtools-mcp-win32-x64/bin/...exe",
      "args": [],
      "transport": "stdio"
    }
  }
}
```

### 云端 `.mcp.json`（Linux）
```json
{
  "mcpServers": {
    "native-devtools": {
      "command": "/opt/native-devtools-mcp/bin/native-devtools-mcp-linux-x64",
      "args": [],
      "transport": "stdio"
    }
  }
}
```

**建议**：创建 `.mcp.cloud.json` 和 `.mcp.local.json` 两套配置，通过环境变量切换。

---

## 四、工作流迁移适配表

| 工作流 | 本地 PC | Linux 云 | 方案C 混合 |
|--------|:-------:|:--------:|:----------:|
| jenkins-ems-deploy (CDP) | ✅ | ❌ (无GUI) | ✅ 本地执行 |
| 钉钉截图 (native-devtools) | ✅ | ❌ | ✅ 本地执行 |
| 代码开发 (Bash+File) | ✅ | ✅ | ✅ 云端执行 |
| 深度研究 (WebSearch) | ✅ | ✅ | ✅ 云端执行 |
| PMO 看板管理 | ✅ | ✅ | ✅ 云端执行 |
| WPS 文档操作 | ✅ | ❌ | ✅ 本地执行 |
| MobaXterm (native-devtools) | ✅ | ❌ | ✅ 本地执行 |

---

## 五、推荐路径

### 近期（当前）
保持本地 PC 运行全部能力，不做迁移。

### 中期（1-2 周内）
1. 将 `alex/` 初始化为 Git 仓库
2. 推送到云服务器（GitHub/Gitee 私有仓库 或 自建 Git）
3. 在云服务器上安装 Claude Code CLI，clone 仓库
4. 验证云端可以加载 Alex 框架和 PMO 看板

### 远期（按需）
- 如果用户需要移动办公 → 方案C 混合架构
- 如果用户有 Windows 云桌面 → 方案B 完整迁移
- 如果只是想备份 → 直接 Git push

---

> **关键结论**：文件体系 100% 可迁移。桌面自动化的部分必须在有 GUI 的机器上运行。最优解是 Git 同步 + 云端跑逻辑 + 本地跑操作。
