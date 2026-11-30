# TypePulse for Windows（实验性）

把 `typepulse_win.py` 拷到 Windows 上跑，思路和 macOS 版完全一致：
**按键录音 → 阿里云识别 → DeepSeek 整理 → 剪贴板 + Ctrl+V 落字**。

⚠️ 这份实现**没有在 Windows 实机充分验证**，属于"能跑通的最小参考版"。遇到问题看最后的排查。

## 快捷键

默认 **右 Ctrl**，和 macOS 版的右 Command 对应：

- **轻按一下**（不到 0.5 秒）开始录 → 说完**再轻按一下**结束 = 轻度整理
- **按住不放** → 说完**松手**结束 = 深度整理

想换键，改文件顶部：

```python
HOTKEY = "right ctrl"      # 也可以是 right alt、f9、ctrl+alt+space
```

用到的键名遵循 `keyboard` 库的写法。

## 安装

```bat
cd typepulse\windows
python -m venv venv
venv\Scripts\pip install -r requirements.txt
copy config.example.json config.json
notepad config.json
```

填好两个 Key 后：

```bat
venv\Scripts\python typepulse_win.py
```

## 必须要的两个 Key

和 macOS 版一样：

1. **阿里云百炼**（语音识别）→ <https://bailian.console.aliyun.com/> → API-KEY → 填 `aliyun_key`
2. **DeepSeek**（文本整理）→ <https://platform.deepseek.com/api_keys> → 填 `deepseek_key`

## 常见问题

**按了没反应 / 报权限错误**
`keyboard` 库在部分环境需要管理员权限。右键终端「以管理员身份运行」再启动。

**Ctrl+V 没粘贴进某些窗口**
以管理员身份运行的软件（如任务管理器、部分游戏的启动器）会拒绝普通程序的模拟按键。这是 Windows 的机制，不是脚本问题。

**录音是空的**
检查系统设置 → 隐私 → 麦克风，允许桌面应用访问。也可以在 Python 里先跑 `sounddevice.query_devices()` 确认设备。

**中文乱码**
用 Windows Terminal 或 PowerShell 跑，别用老版 cmd 的默认编码。

**浮窗直角、没有圆角**
Windows 版用 tkinter 画，圆角在部分系统上不生效，降级成直角矩形，不影响使用。

## 已知差异

| 能力 | macOS 版 | Windows 版 |
| --- | --- | --- |
| 热键 | Quartz 事件监听 | keyboard 库（部分环境需管理员） |
| 浮窗 | AppKit 圆角半透明面板 | tkinter 矩形浮窗 |
| 落字校验 | 粘贴后回读光标内容 | 不做校验，直接 Ctrl+V |
| 忘激活输入框 | 判桌面 → 橙色提示 | 依赖前台窗口，可能直接粘到别处 |

最后一条要注意：Windows 版的落字不如 macOS 版谨慎，粘之前请确认光标在输入框里。
