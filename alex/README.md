# Alex 工作流库

> 职场自动化工作流集合。覆盖浏览器、钉钉、WPS、MobaXterm 等桌面应用。

## 快速导航
- 📋 **查看所有助手** → [ASSISTANTS.md](ASSISTANTS.md)
- 🧠 **Alex 行为准则** → [framework/ALEX.md](framework/ALEX.md)
- 🏗️ **MCP 架构设计** → [framework/MCP-ARCHITECTURE.md](framework/MCP-ARCHITECTURE.md)

## 工作流索引

| # | 工作流 | 操控应用 | 用途 | 状态 |
|---|--------|----------|------|------|
| 1 | [jenkins-ems-deploy](workflows/jenkins-ems-deploy/) | Chrome (CDP) | EMS 环境参数化部署 | ✅ 稳定 |

## 目录结构

```
alex/
├── ASSISTANTS.md              ← ⭐ 所有助手的注册表
├── README.md                  ← Alex 工作流索引
├── framework/
│   ├── ALEX.md               ← Alex 行为准则
│   └── MCP-ARCHITECTURE.md   ← MCP 全局架构设计
└── workflows/
    └── <工作流名>/
        ├── SKILL.md           ← 变量定义 + 执行步骤 + 踩坑记录
        └── examples/          ← 历史执行记录（可选）
```

## 约定
- 变量定义在 SKILL.md 最前面 — 执行前先看变量
- 工作流覆盖多应用：CDP(浏览器), native-devtools(桌面应用), Bash(系统命令)
- 每次踩坑 → 追加到"踩坑记录"
- 新增工作流 → 更新本文档的索引表
