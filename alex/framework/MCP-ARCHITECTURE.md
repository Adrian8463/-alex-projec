# MCP 全局架构设计

## 架构分层

```
┌─────────────────────────────────────────────────┐
│  Layer 4: 助手层                                 │
│  Alex, CodeBuddy(未来), DocMaster(未来)...       │
│  每个助手是面向特定领域的能力组合                    │
├─────────────────────────────────────────────────┤
│  Layer 3: 工作流/技能层                           │
│  可复用的操作序列，变量驱动                         │
│  jenkins-ems-deploy, windows-screenshot...       │
├─────────────────────────────────────────────────┤
│  Layer 2: MCP 工具层                             │
│  CDP, native-devtools, IDE, Bash, File...       │
│  原子操作：点击、填表、截图、执行命令...             │
├─────────────────────────────────────────────────┤
│  Layer 1: OS & 应用层                            │
│  Windows, Chrome, 钉钉, WPS, MobaXterm...       │
└─────────────────────────────────────────────────┘
```

## MCP 工具矩阵

### native-devtools（桌面自动化核心）

| 能力 | 工具 | 适用应用 |
|------|------|----------|
| 窗口发现 | `list_windows`, `list_apps`, `probe_app` | 所有桌面应用 |
| 截图 | `take_screenshot` (window/region/screen) | 所有桌面应用 |
| 文本定位 | `find_text` (Accessibility API + OCR) | 钉钉、WPS、MobaXterm... |
| 图像定位 | `find_image`, `load_image` | 图标、按钮等非文本元素 |
| 点击 | `click` (坐标/元素) | 所有桌面应用 |
| 键盘输入 | `type_text`, `press_key` | 所有桌面应用 |
| 无障碍树 | `take_ax_snapshot` | 原生控件应用 |
| 应用管理 | `launch_app`, `quit_app`, `focus_window` | 所有应用 |

**⚠️ 红线：禁止修改第三方窗口的 z-order / 位置 / 可见性**

### CDP（浏览器自动化核心）

| 能力 | 工具 | 场景 |
|------|------|------|
| 页面导航 | `cdp_navigate`, `cdp_list_pages`, `cdp_select_page` | Web 操作 |
| DOM 发现 | `cdp_take_dom_snapshot`, `cdp_find_elements` | 表单定位 |
| 交互 | `cdp_click`, `cdp_fill`, `cdp_press_key` | 填表提交 |
| 等待 | `cdp_wait_for`, `cdp_wait_for_page_change` | 状态监控 |
| JS 执行 | `cdp_evaluate_script` | 复杂操作(推荐用于批量填表) |

### IDE（代码编辑核心）

| 能力 | 工具 | 场景 |
|------|------|------|
| 诊断 | `getDiagnostics` | 代码错误检查 |
| 执行 | `executeCode` | Jupyter/Python 代码运行 |

### Bash（系统命令核心）

| 能力 | 典型用法 | 场景 |
|------|----------|------|
| PowerShell | `CopyFromScreen` 截图保存 | 桌面截图落盘 |
| 文件操作 | `cp`, `mv`, `rm`, `ls`, `mkdir` | 项目管理 |
| 进程管理 | `Get-Process`, `Stop-Process` | 应用控制 |

### File 工具（文件读写核心）

| 能力 | 工具 | 场景 |
|------|------|------|
| 读取 | `Read` | 阅读代码/配置 |
| 写入 | `Write` | 创建/更新文件 |
| 编辑 | `Edit` (精确替换) | 修改文件局部 |
| 搜索 | `Grep`, `Glob` | 代码搜索 |

## 跨工具组合模式

### 模式 1：浏览器表单自动化
```
CDP(navigate) → CDP(snapshot) → CDP(evaluate_script: 填表+提交) → CDP(wait_for: 结果)
```
**经验**：用 `evaluate_script` 一次性完成填表和提交，避免逐个 `cdp_fill` 导致快照失效。

### 模式 2：桌面应用截图
```
native-devtools(list_windows: 获取坐标) → Bash(PowerShell CopyFromScreen) → File(Write: 保存PNG)
```
**经验**：只读坐标，不碰窗口状态。native-devtools 的 `take_screenshot` 也能直接截图但不能落盘。

### 模式 3：跨应用数据流（未来）
```
CDP(从 Web 获取数据) → Bash(处理/转换) → native-devtools(填入桌面应用)
```

### 模式 4：终端操作（未来）
```
Bash(执行SSH命令) → native-devtools(截图确认结果) → File(记录日志)
```

## 助手 → 工具映射

| 助手 | CDP | native-devtools | IDE | Bash | File |
|------|:---:|:---------------:|:---:|:----:|:----:|
| **Alex** (职场辅助) | ✅ | ✅ | - | ✅ | ✅ |
| **CodeBuddy** (代码助手, 未来) | - | - | ✅ | ✅ | ✅ |
| **DocMaster** (文档助手, 未来) | - | ✅ | ✅ | ✅ | ✅ |
| **DevOpsBot** (运维助手, 未来) | ✅ | ✅ | - | ✅ | ✅ |

## 扩展规划

### 短期（已有基础）
- [x] CDP 浏览器自动化
- [x] 桌面应用截图
- [x] 工作流录制与执行
- [ ] 钉钉消息监控
- [ ] WPS 文档操作

### 中期（需探索）
- [ ] MobaXterm SSH 终端自动化
- [ ] 跨应用数据管道
- [ ] 定时任务（Cron MCP）

### 长期（愿景）
- [ ] 多个助手并行协作
- [ ] 工作流市场（团队共享）
- [ ] 自然语言驱动复杂操作链

## 架构原则

1. **每个 MCP 工具只做一件事，做好** — CDP 管浏览器，native-devtools 管桌面，边界清晰
2. **助手是工具的组合者** — 助手不实现底层能力，只编排已有工具
3. **工作流是助手的能力单元** — 工作流 = 变量 + 操作序列 + 踩坑经验
4. **红线是架构的护栏** — 每个工具/助手明确定义"能做什么"和"绝不能做什么"
