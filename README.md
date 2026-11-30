<p align="center"><img src="assets/icon.png" width="100"></p>

<h1 align="center">TypePulse</h1>

<p align="center">按住右 Command 说话，松手就变成干净的文字，直接填进光标处。</p>

<p align="center">macOS · 开机自启 · 全程本地快捷键 · 语音和文字处理走你自己的 API Key</p>

---

![演示](docs/demo.gif)

## 这是什么

一个常驻在 Mac 后台的小工具。你在任何输入框里——微信、飞书、邮件、浏览器、Word——按一下右 Command 说话，说完再按一下，文字就出现在光标位置。

不用切窗口，不用复制粘贴，不用等十几秒云端转写。

名字里的 **Pulse** 是它说话时那排跟着声音跳动的竖条。

## 两种说话方式

- **点一下** 右 Command → 嘀一声开始录音，说完 **再点一下** 结束。
  这是**轻度**模式：只删掉「嗯、啊、那个」这类口头语和重复，补上标点和改掉错别字，其余一个词都不动。适合随口记笔记、发消息。
- **按住** 右 Command 说话，**松手**结束。
  这是**深度**模式：把口语整理成通顺的书面表达，适合写邮件、写文档。

两种模式都不用管，你说话的方式它自己判断。

## 安装（3 分钟）

### 第 1 步：准备两把钥匙（API Key）

语音识别和文字整理各需要一个，网页上点几下就能拿到，都有免费额度，日常用一个月几块钱。

| 用来干什么 | 去哪里拿 |
|---|---|
| 把声音变成文字 | [阿里云百炼](https://bailian.console.aliyun.com) → 右上角头像 → **API-KEY** → 创建 |
| 把口语整理成书面语 | [DeepSeek 开放平台](https://platform.deepseek.com/api_keys) → **创建 API Key** |

拿到的两串字符（一般是 `sk-` 开头），先粘到备忘录里放着，等会儿安装时要填。

### 第 2 步：装 App

1. 打开 [Releases](https://github.com/siwei-new/typepulse/releases)，下载 `TypePulse.zip`。
2. 解压，把 **TypePulse.app** 拖进「应用程序」文件夹。
3. 双击 TypePulse。

如果提示「无法打开，因为无法验证开发者」：
打开 **系统设置 → 隐私与安全性**，往下拉到「安全性」，点 **仍要打开**，再确认一次。

如果提示「已损坏，应该移到废纸篓」（从网页下载的未公证 App 偶尔会这样），打开「终端」，粘这一行回车，然后再双击打开：

```bash
xattr -dr com.apple.quarantine /Applications/TypePulse.app
```

> Apple 芯片（M1/M2/M3）的 Mac 第一次打开会提示安装 Rosetta，点「安装」等一会儿就好。

### 第 3 步：给权限

App 会弹窗说要「控制这台电脑」。点 **好**。

然后打开 **系统设置 → 隐私与安全性 → 辅助功能**，把 **TypePulse** 后面的开关打开（如果列表里没有它，点下面的 `+` 号，从「应用程序」里选 TypePulse 添加）。

> 只需要「辅助功能」这一项。不用管「输入监控」。

### 第 4 步：填 Key

屏幕中间会弹出一个小窗口，把刚才两串 Key 分别粘进去，点 **保存并开始**。

### 第 5 步：试一句

随便打开一个输入框（比如备忘录），**点一下**让它有光标，按一下**右 Command**，说一句话，再按一下右 Command。

字出来了，就成了。

以后开机自动运行，不用再管它。图标不会出现在程序坞里，它就安静待在后台。

## 屏幕上的五种提示

| 你看到的 | 意思 |
|---|---|
| 白色竖条跳动 · 聆听中 | 正在录音，说话就行 |
| 灰色竖条流动 · 整理中 | 正在识别和整理，等一两秒 |
| 绿色 · 已插入 N 字 | 已经填进光标处了 |
| 橙色 · 已复制，点输入框后 Cmd+V | 没找到能落字的地方（比如你在桌面上），文字已放进剪贴板，按 Cmd+V 就能贴出来 |
| 红色 | 没听清 / 没声音 / 出错了，再说一次 |

## 常见问题

**按了右 Command 没反应？**
去 **系统设置 → 隐私与安全性 → 辅助功能**，确认 TypePulse 是勾上的。改完不用重启，等两秒就生效。如果屏幕上一直有红字提示「需要授权」，就是这一项没打开。

**为什么在豆包里显示绿色，字却没进去？**
豆包这类应用不对外暴露输入框信息，工具没法确认字有没有落进去，只能先按成功处理。这时候文字一定在剪贴板里，按 **Cmd+V** 就能贴出来。

**为什么在桌面上显示橙色？**
桌面上没有能接字的输入框，所以只复制、不粘贴。点进任意输入框再按 Cmd+V。

**说话没录进去 / 只录到一个字？**
检查系统设置 → 隐私与安全性 → **麦克风** 里 TypePulse 是否打开。另外话说得太短（半秒以内）会被丢弃。

**支持 Windows 吗？**
目前只有 macOS 版，Intel 芯片和 Apple 芯片都能跑。Windows 版还在做——Windows 没有 Command 键，快捷键要改成右 Ctrl，界面和权限流程也完全不同，做好了会单独发。

**会不会偷偷录音？**
不会。只有你按下右 Command 那一刻才开始录音，松手或再按一下就停止，音频直接发给阿里云做识别，不落盘、不上传到别处。Key 只存在本机 `~/.voiceinput/config.json`，文件权限 600，别人读不到。代码全部开源，可以自己审。

**花多少钱？**
两段 API 都很便宜：识别按音频秒数计费，整理按字数计费。正常一天说 200 句话，一个月通常不到 10 块。

## 换一个快捷键

默认是右 Command（键码 54）。想换的话，编辑 `~/.voiceinput/config.json`：

```json
{
  "hotkey_keycode": 54,
  "hotkey_name": "右 Command",
  "deepseek_model": "deepseek-chat",
  "sound": true
}
```

- `hotkey_keycode`：换成你想要的键的键码，比如右 Option 是 61、右 Shift 是 60、右 Ctrl 是 62。改完把 `hotkey_name` 顺手改成对应的名字（只影响日志显示）。
- `sound`：`false` 关掉开始/结束的提示音。

改完执行一次让设置生效：

```bash
launchctl kickstart -k gui/$(id -u)/com.typepulse.agent
```

## 卸载

```bash
launchctl bootout gui/$(id -u)/com.typepulse.agent
rm -rf ~/Applications/TypePulse.app ~/.voiceinput
rm -f ~/Library/LaunchAgents/com.typepulse.agent.plist
```

然后在「辅助功能」列表里把 TypePulse 移除。

## 它是怎么工作的

```
右 Command 按下
   ↓  录制麦克风（16kHz 单声道）
   ↓  阿里云 qwen3-asr-flash  →  原始文字
   ↓  DeepSeek deepseek-chat  →  整理后的文字
   ↓  写进剪贴板 + 模拟 Cmd+V  →  出现在光标处
```

参数大致是：识别 0.3–1.0 秒，整理 0.5–1.1 秒，从松手到看见字通常 1.2–2 秒。

## 从源码跑（开发者）

需要一个 Python 3.9+。

```bash
git clone https://github.com/siwei-new/typepulse.git
cd typepulse
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/python voice_input.py
```

第一次跑会弹设置窗口填 Key。想开机自启、打包成 App，直接双击 `安装 TypePulse.command`。

如果你想让 AI 编程助手帮你装，把 [`AGENT_PROMPT.md`](AGENT_PROMPT.md) 整个粘给它。

## 目录说明

| 路径 | 是什么 |
|---|---|
| `~/.voiceinput/voice_input.py` | 主程序 |
| `~/.voiceinput/config.json` | 你的 Key 和设置（权限 600） |
| `~/.voiceinput/voiceinput.log` | 运行日志，出问题先看这里 |
| `~/Applications/TypePulse.app` | 打包好的 App |
| `~/Library/LaunchAgents/com.typepulse.agent.plist` | 开机自启配置 |

## 已知限制

- 豆包、部分 Electron 应用不开放输入框信息，无法确认落字结果，所以会显示绿色并保留剪贴板。
- 全屏游戏、部分远程桌面场景可能收不到按键。
- 只在 macOS 15 上实测过，macOS 13/14 理论可用但未验证。

## License

MIT
