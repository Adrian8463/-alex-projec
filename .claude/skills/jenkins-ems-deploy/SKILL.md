# Jenkins EMS 环境部署技能

## 概述
通过 CDP 操控浏览器，在 Jenkins 上对指定设备触发 EMS 参数化构建部署，等待完成并报告结果。

## 变量定义

执行前明确以下变量，所有操作基于这些变量展开：

```yaml
# === 目标设备 ===
JENKINS_URL: "http://192.168.5.165:7777"
TARGET_IP: "192.168.5.116"          # 设备IP
DEVICE_TIER: "低配"                  # 高配 | 低配
OWNER: "郑晓伟"                      # 负责人姓名

# === 构建参数 ===
EXECUTION_MODE: "仅部署"             # 完整流程 | 仅部署 | 仅测试
RUN_EXPORT_EMS: false               # true = 勾选, false = 取消勾选
RUN_IMPORT_DEVICES: false           # true = 勾选, false = 取消勾选
RUN_SMOKE_TEST: false               # true = 勾选, false = 取消勾选
SYSTEM_TYPE: "SEMS"                 # EMS | SEMS
REMOTE_TOOLS_PATH: "1.0.6.1"        # ⚠️ 只填版本号子目录，不是全路径
VERSION_INDEX: "2"                  # 0=最新, -1=次新, -2=更早...
INSTALL_TYPE: "安装"                # 安装 | 更新
```

### Jenkins Job 名称规则
```
test_【{TARGET_IP}  】_【{DEVICE_TIER}】_【{OWNER}】
```
注意 IP 后有**两个空格**再跟 `】`。

### Job URL 规则
```
{JENKINS_URL}/job/test_【{TARGET_IP}%20%20】_【{DEVICE_TIER}】_【{OWNER}】/
```

## 优化后的执行流程

### Step 1: 连接 + 直达 Build 页面（1 步）
跳过首页，直接导航到 Build with Parameters：

```
cdp_connect(port=9222)
cdp_navigate(url="{JOB_URL}/build?delay=0sec")
cdp_take_dom_snapshot()   # 确认表单加载
```

### Step 2: 一键填表 + 提交（核心）
⚠️ **关键教训**：逐个 `cdp_fill`/`cdp_click` 会导致快照失效和页面跳转。
**正确做法**：用 `cdp_evaluate_script` 一次性设置所有值并点击 Build。

```javascript
() => {
  const form = document.querySelector('form');
  const selects = form.querySelectorAll('select');
  const checkboxes = form.querySelectorAll('input[type="checkbox"]');
  const visInputs = Array.from(form.querySelectorAll('input[type="text"], input:not([type])'))
    .filter(inp => inp.offsetParent !== null && inp.type !== 'checkbox' && inp.type !== 'submit');

  // 执行模式
  selects[0].value = '${EXECUTION_MODE}';           // "仅部署"

  // 三个勾选框
  checkboxes.forEach(cb => { cb.checked = ${RUN_EXPORT_EMS}; });  // 全部 false = 取消

  // 系统类型（找到包含 SEMS 选项的 select）
  for (const s of selects) {
    if (Array.from(s.options).map(o=>o.value).includes('SEMS')) { s.value = '${SYSTEM_TYPE}'; break; }
  }

  // 路径（只填版本号，如 1.0.6.1）
  visInputs[0].value = '${REMOTE_TOOLS_PATH}';

  // 版本索引
  visInputs[1].value = '${VERSION_INDEX}';

  // 安装模式
  for (const s of selects) {
    if (Array.from(s.options).map(o=>o.value).includes('安装')) { s.value = '${INSTALL_TYPE}'; break; }
  }

  // 提交
  const buildBtn = Array.from(document.querySelectorAll('button'))
    .find(b => b.textContent.trim() === 'Build');
  if (buildBtn) setTimeout(() => buildBtn.click(), 100);
  return 'submitted';
}
```

### Step 3: 确认构建已触发
```
sleep 3
cdp_take_dom_snapshot()
# 检查最新构建号状态是否为 "执行中"
```

### Step 4: 等待构建完成
轮询检查（建议间隔 15-30 秒）：

```
cdp_take_dom_snapshot()
# 检查状态：
#   "执行中" → 继续等待
#   "成功"   → ✅ 完成
#   "失败"   → ❌ 报告失败
```

也可用 `cdp_wait_for(text=["成功", "失败"], timeout=600000)` 等待。

### Step 5: 报告结果
```
构建: #{N}
时间: {开始时间}
状态: 成功 / 失败
耗时: {持续时间}
```

## 完整执行记录

### 2026-05-30 #5 构建（本次会话自动执行）
| 变量 | 值 |
|------|-----|
| TARGET_IP | 192.168.5.116 |
| DEVICE_TIER | 低配 |
| OWNER | 郑晓伟 |
| EXECUTION_MODE | 仅部署 |
| RUN_EXPORT_EMS | false |
| RUN_IMPORT_DEVICES | false |
| RUN_SMOKE_TEST | false |
| SYSTEM_TYPE | SEMS |
| REMOTE_TOOLS_PATH | **1.0.6.1** |
| VERSION_INDEX | 2 |
| INSTALL_TYPE | 安装 |

### 2026-05-30 #3 构建（用户手动录制）
| 变量 | 值 |
|------|-----|
| 同上 | |
| REMOTE_TOOLS_PATH | 1.0.6.1 |
| 结果 | 成功 (约7分钟) |

## 踩坑记录

| 坑 | 原因 | 教训 |
|----|------|------|
| 逐个 cdp_fill 导致快照失效 | 每次 DOM 变更后 UID 过期 | 用 JS 一次性完成所有操作 |
| cdp_click checkbox 不生效 | Jenkins 自定义样式覆盖 | 用 JS `cb.checked = false` |
| REMOTE_TOOLS_PATH 填了全路径 | 误解参数语义 | 只填版本子目录名 |
| 修改 select 触发页面跳转 | Jenkins JS 监听 change 事件 | 在同一个 JS 调用中设置值并点击提交 |
| 取消构建时 Cancel 按钮 detach | 页面动态刷新 | 用 JS `link.click()` 代替 cdp_click |
