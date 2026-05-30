# Windows 截图技能

## 适用场景
对第三方应用（钉钉、微信、浏览器等）的指定窗口截图并保存 PNG 到本地。

## 核心原则
**只读不写** — 绝不修改目标窗口的任何属性（位置、大小、z-order、可见性）。

## 标准流程

### Step 1: 定位窗口（只读）
```
# 用 native-devtools 查看窗口列表，获取 bounds
list_windows(app_name="目标应用名")
```
如果窗口在屏幕外（坐标 -32000 等）→ 说明最小化到托盘，用 `launch_app` 正常唤起。

### Step 2: 截图（只读 + 坐标捕获）
用 PowerShell 脚本，**只做两件事**：
1. `GetWindowRect` — 读取窗口位置（只读）
2. `CopyFromScreen` — 按屏幕坐标截取像素

```powershell
# 关键：不调用 SetWindowPos / ShowWindow / SetForegroundWindow / BringWindowToTop
$rect = New-Object RECT
[Win32]::GetWindowRect($hwnd, [ref]$rect)
# 只有窗口在屏幕可见范围内才截图
if ($rect.Left -gt -1000 -and $w -gt 0) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $bmp.Save($path)
}
```

### Step 3: 清理
截图脚本执行完立即删除，不留临时文件。

## 禁止事项（红线）
- ❌ `SetWindowPos` + `TOPMOST` → 产生灰色蒙版
- ❌ `BringWindowToTop` / `SetForegroundWindow` → 抢焦点
- ❌ `ShowWindow(SW_RESTORE/SW_MINIMIZE)` → 改变窗口状态
- ❌ `MoveWindow` → 改变窗口位置
- ❌ 枚举第三方应用内部子窗口（`EnumWindows` 遍历内部 `Form` 等）→ 隐藏窗口被弹出
- ❌ 强杀进程 (`Stop-Process -Force`) → 用户数据丢失
- ❌ **操作目录前不 ls** → 可能删除用户原有文件（2026-05-30）

## 失败处理
- 窗口被遮挡 → 告诉用户手动切换到前台，不要用代码抢焦点
- 窗口最小化 → 用 `launch_app` 正常唤起，不要用 `ShowWindow`
- 截图不全 → 检查 DPI 缩放，用 `GetWindowRect` 的实际值

## 已掌握的应用
| 应用 | 进程名 | 备注 |
|------|--------|------|
| 钉钉 | DingTalk | 窗口名可能是"钉钉"或文档标题 |
| VS Code | Code | 项目窗口标题含项目名 |

## 版本历史
- v1.0 (2026-05-30): 初始版本，包含钉钉截图踩坑经验
