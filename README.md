# VoiceInput for macOS · 按住说话，松手出字

一个住在你 Mac 后台的语音输入工具。按一下快捷键说话，说完文字自动出现在光标处——而且是**整理过的文字**，不是那种带着"嗯、啊、那个"的原始转写。

不需要打开任何窗口，不需要切换 App，在任何输入框里都能用。

<p align="center">
  <img src="docs/listening.png" width="220" alt="聆听中">
  <img src="docs/thinking.png" width="220" alt="整理中">
  <img src="docs/done.png" width="220" alt="已插入">
</p>

---

## 它解决什么问题

系统自带的听写和大部分语音输入工具，转出来的是"你说了什么"，包括所有口癖、重复、说到一半的改口。

这个工具的定位是：**你说人话，它给你能直接发出去的书面话。**

两种档位：

| 档位 | 怎么触发 | 它做什么 |
| --- | --- | --- |
| 轻度整理 | 点一下开始，再点一下结束 | 只删语气词、重复、半截话，补标点改错字。**其余每个词原样保留**，不改写你的表达 |
| 深度整理 | 按住不放，说完松手 | 重排结构、合并重复、按逻辑重新组织，可分段。只用你原话里的信息，不添加任何内容 |

---

## 它是怎么跑起来的

整条链路是五步，全部在本地完成调度（只有音频和文字会经过 API）：

```
右 Command 按下
   ↓
① 监听按键        Quartz 事件监听，捕获右 Command 的按下/松开
   ↓
② 录音            麦克风采集 16kHz 单声道，内存里存，不落盘
   ↓
③ 语音识别        音频转 base64 发给阿里云 qwen3-asr-flash，拿回原始文字
   ↓
④ 文本整理        原始文字发给 DeepSeek，按轻度/深度提示词改写
   ↓
⑤ 落字            写入剪贴板 → 模拟 Cmd+V 粘贴 → 校验是否真的进去了
```

界面上那个会跳动的声纹浮窗，就是这五步的可视化：白条随音量起伏 = 正在录；灰条流动 = 正在识别整理；绿色 = 已插入；橙色 = 文字在剪贴板里等你 Cmd+V。

**为什么快**：识别通常 0.3–1.0 秒，整理 0.5–1.1 秒，从松手到出字端到端 1.2–1.9 秒。用的是流式识别模型 + 非推理型对话模型（`deepseek-chat`，不是 `deepseek-flash` 那类会先"思考"再回答的模型，后者在这种短任务上反而慢 4 倍，还会因为推理占满 token 预算返回空结果）。

---

## 环境要求

- macOS（在 macOS 14 / 15 上测试）
- Python 3.9 及以上（系统自带的 `python3` 就够）
- 一把能联网的麦克风
- 两个 API Key（下面讲怎么拿）

---

## 安装

### 1. 拿到代码

```bash
git clone <本仓库地址> voice-input-mac
cd voice-input-mac
```

### 2. 建立工作目录

程序默认在 `~/.voiceinput/` 下读配置、写日志，先把这个目录建好：

```bash
mkdir -p ~/.voiceinput
cp voice_input.py ~/.voiceinput/
cp config.example.json ~/.voiceinput/config.json
chmod 600 ~/.voiceinput/config.json
```

### 3. 装依赖

```bash
cd ~/.voiceinput
python3 -m venv venv
./venv/bin/pip install -r <仓库路径>/requirements.txt
```

`pyobjc` 系列包编译时需要 Xcode Command Line Tools，没有的话先跑 `xcode-select --install`。

### 4. 填 Key

编辑 `~/.voiceinput/config.json`：

```json
{
  "aliyun_key": "你的阿里云百炼 API Key",
  "deepseek_key": "你的 DeepSeek API Key",
  "deepseek_model": "deepseek-chat",
  "hotkey_keycode": 54,
  "hotkey_name": "右 Command",
  "sound": true
}
```

### 5. 给权限

第一次运行会被系统拦，需要手动放行三项。打开「系统设置 → 隐私与安全性」：

| 权限 | 给谁 | 为什么 |
| --- | --- | --- |
| 辅助功能 | 运行它的终端，或 `python3` | 监听按键 + 模拟 Cmd+V |
| 输入监控 | 同上 | 捕获全局快捷键 |
| 麦克风 | 同上 | 录音 |

改完权限要**退出重开**运行它的终端，权限才生效。

### 6. 启动

```bash
cd ~/.voiceinput && ./venv/bin/python voice_input.py
```

看到日志里出现「服务启动」，就可以按右 Command 试了。

也可以直接用仓库里的 `启动语音输入.command`（双击运行，会自动结束旧进程再起新的）。

---

## 需要配哪些 API

两个，都是按量计费，正常个人使用每月成本在几块钱量级。

### ① 阿里云百炼 · 语音识别（必需）

- 地址：<https://bailian.console.aliyun.com/>
- 路径：控制台右上角「API-KEY」→ 创建我的 API-KEY
- 用到的模型：`qwen3-asr-flash`
- 填到：`aliyun_key`

> 注意要开通「百炼大模型服务」并确认 `qwen3-asr-flash` 在你的模型列表里可用，否则接口会返回权限错误。

### ② DeepSeek · 文本整理（必需）

- 地址：<https://platform.deepseek.com/api_keys>
- 路径：登录后「API keys」→ 创建
- 用到的模型：`deepseek-chat`
- 填到：`deepseek_key`

### 想换成别家的模型？

`voice_input.py` 里有三处可以直接换：

- `asr()` —— 识别接口。只要对方接受 base64 音频、返回纯文本，改 URL、headers、请求体三处即可
- `polish()` —— 整理接口。用的是 OpenAI 兼容格式（`/v1/chat/completions`），把 URL 和 `cfg["deepseek_model"]` 换成任何兼容服务（Moonshot、智谱、本地 Ollama 都行）
- `SYS_LIGHT` / `SYS_DEEP` —— 两个档位的提示词。想让它只做转写不改写，把 `SYS_LIGHT` 简化成"只加标点"即可

---

## 怎么用

**轻度整理**：点一下右 Command（按下立刻松开），浮窗出现开始录；说完再点一下，松手出字。

**深度整理**：按住右 Command 不放，说完整段话再松手。按住超过 0.5 秒就自动切到深度模式，浮窗文案会变成「深度整理 · 松手结束」。

**中断**：录音最长 180 秒自动停。

浮窗的四种状态：

| 颜色 | 文案 | 含义 |
| --- | --- | --- |
| 白色跳动 | 聆听中 · 再按一下结束 | 正在录，竖条跟着你的音量动 |
| 灰色流动 | 整理中… | 音频已发出，等识别和整理结果 |
| 绿色 | 已插入 42 字 | 文字已经打进光标处 |
| 橙色 | 已复制 · 点输入框后 Cmd+V | 当前没有可输入的输入框，文字留在剪贴板 |
| 红色 | 没听清，再说一次 / 没听到声音，检查麦克风 | 出错了，看具体文案 |

### 关于"落字"这件事

工具会尽量保证**你说的字不会白说**。落字前它会看一眼当前焦点在哪个元素上：

1. **前台是桌面/访达** —— 显然没地方接字，直接把文字放进剪贴板，显示橙色，你点开任意输入框按 Cmd+V 就行
2. **焦点是标准文本框，且粘贴后校验通过** —— 显示绿色，同时把剪贴板还原成你原来复制的内容，不污染你的剪贴板
3. **焦点读不到**（豆包、部分 Electron 应用不开放无障碍树）—— 照常粘贴，显示绿色，但**剪贴板里保留一份文字**。万一你忘了点输入框，按 Cmd+V 还能捞回来

第 3 种是已知的取舍：读不到焦点就没法区分"有输入框"和"没输入框"，只能选择乐观处理 + 剪贴板兜底，而不是每次都吓你一跳报橙色。

---

## 换快捷键

改 `config.json` 的 `hotkey_keycode`，同时改代码里的 `FLAGMAP`（键码 → 修饰键掩码）：

```python
FLAGMAP = {54: Quartz.kCGEventFlagMaskCommand}   # 54 = 右 Command
```

常见键码：

| 键 | keycode | FLAGMAP 值 |
| --- | --- | --- |
| 右 Command | 54 | `kCGEventFlagMaskCommand` |
| 右 Option | 61 | `kCGEventFlagMaskAlternate` |
| 右 Control | 62 | `kCGEventFlagMaskControl` |
| 右 Shift | 60 | `kCGEventFlagMaskShift` |

不要把左 Command 设成热键，会和系统快捷键打架。微信里右 Option 是它自己的语音快捷键，会冲突，所以默认用右 Command。

---

## 配置项说明

| 字段 | 默认 | 说明 |
| --- | --- | --- |
| `aliyun_key` | 无 | 阿里云百炼 API Key，必填 |
| `deepseek_key` | 无 | DeepSeek API Key，必填 |
| `deepseek_model` | `deepseek-chat` | 整理用的模型，别用推理型（见上文"为什么快"） |
| `hotkey_keycode` | `54` | 触发热键的键码 |
| `hotkey_name` | `右 Command` | 仅用于日志和提示文案 |
| `sound` | `true` | 是否播放提示音。开会、图书馆这类场景设成 `false`，只看浮窗 |

`提示音开关.command` 可以一键切换 `sound` 并重启服务。

---

## 开机自启

仓库里的 `启动语音输入.command` 只是手动启动。想开机自动跑，用 launchd：

```bash
cp com.ane.voiceinput.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.ane.voiceinput.plist
```

plist 里的路径要改成你自己的用户名。这一步会触发系统授权弹窗，需要本人在场点一下「允许」。

---

## 常见问题

**按了没反应？**
看 `~/.voiceinput/voiceinput.log`。如果日志里是「无法创建按键监听，请检查输入监控权限」，就是权限没给全，去系统设置里补上再重启。

**文字进了剪贴板但没进输入框？**
说明焦点不在可编辑区域。点一下输入框，Cmd+V。

**提示"只听到语气词，再说一次"？**
程序判断识别结果去掉语气词后不足 2 个字，会主动丢弃，避免往你的文档里插一堆"嗯嗯好的"。

**说很长的段落，最后几个字丢了？**
录音有静音裁剪（开头和结尾的空白会被切掉）。如果确实丢字，把 `process()` 里的增益和裁剪阈值调保守一点。

**在微信里冲突？**
微信把右 Option 占为自己的语音快捷键。改工具的热键，别去改微信。

**日志在哪？**
`~/.voiceinput/voiceinput.log`，每次录音都会记：模式、时长、识别原文、整理耗时与结果、粘贴前的焦点状态、总耗时。排查问题先看它。

---

## 隐私说明

- 音频**不落盘**，只存在内存里，转成 base64 后直接发给阿里云做识别，识别完就丢
- 识别出来的文字会发给 DeepSeek 做整理
- 除此之外没有任何上报、统计、账号体系
- API Key 只存在本地 `~/.voiceinput/config.json`（建议 `chmod 600`），不会写进日志

---

## 目录结构

```
.
├── voice_input.py              # 主程序，单文件
├── config.example.json         # 配置模板
├── requirements.txt
├── 启动语音输入.command         # 双击启动 / 重启
├── 提示音开关.command           # 一键开关提示音
├── com.ane.voiceinput.plist    # 开机自启模板
└── docs/                       # 浮窗截图
```

---

## 已知限制

- 只支持 macOS。Windows 和 Linux 需要换掉按键监听、浮窗和落字三块
- 豆包、部分 Electron 应用不开放无障碍树，无法判断焦点是否在输入框，只能靠剪贴板兜底（见上文）
- 不做流式边说边出字，是"说完出整段"。流式需要长连接，稳定性会下降
- 单实例运行，第二次启动会被 `run.lock` 挡住

---

MIT License
