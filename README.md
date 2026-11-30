# TypePulse

<img src="assets/icon.png" width="96" align="left" hspace="16" vspace="4">

**按住说话，松手出字。** 一个常驻 macOS 的语音输入工具：你说人话，它给你能直接发出去的书面中文。

装好后它就是一个带图标的普通 App，开机自启，按右 Command 就能用。

<br clear="left">

![TypePulse 演示](docs/demo.gif)

> 上面这段是真实录屏，没有剪辑加速：按下键 → 白条跟随音量跳动 → 灰条整理 → 绿色「已插入 79 字」，文字同时出现在文档里。

---

## 为什么叫 TypePulse

`Type` 承接这一类工具的共同前缀（Typeless、Typefree、Typeflux 都是这么取名的），`Pulse` 是那排随着你说话上下跳动的声纹竖条——它就是这个工具唯一的界面，也是你唯一需要看的东西。

"脉冲"还对应它真正的卖点：**你说完最后一句，1~2 秒内文字已经在光标处了**。

---

## 它解决什么问题

系统听写和多数语音输入工具，转出来的是"你说了什么"，包括所有口癖、重复、说到一半又改口的半句。

TypePulse 的定位是：**你说人话，它给你能直接发出去的书面话。**

它有两个档位，靠你按键的方式区分：

| 操作 | 档位 | 它做什么 |
| --- | --- | --- |
| **轻按**右 Command（按下即松，不到 0.5 秒）→ 说 → **再轻按一下**结束 | 轻度整理 | 只删语气词、重复、半截话，补标点改错字。**其余每个词原样保留**，不改写你的表达 |
| **按住**右 Command 不放 → 说 → **松手**结束 | 深度整理 | 重排结构、合并重复、按逻辑重新组织，必要时分段。只用你原话里的信息，不添加任何内容 |

一句话记：**点一下 = 修毛边；按住 = 重搭骨架。** 两种都只用你自己的话，区别只在动的幅度。

- 修毛边：剪掉"嗯、那个、就是"这类口头禅，补标点、改错字，你原来怎么说的，基本还怎么留着
- 重搭骨架：把啰嗦的地方合并，按逻辑重新排一遍，必要时分段——但每一句都来自你说过的内容，不会替你加观点

---

## 五种状态

浮窗就四种颜色，看颜色就知道现在能不能松手：

| 状态 | 浮窗长什么样 | 意思 |
| --- | --- | --- |
| 聆听中·轻度 | 白条跟着你的音量跳，文案「聆听中 · 轻度 · 再按一下结束」 | 正在录，**再点一下**就结束 |
| 聆听中·深度 | 白条跳动，文案「聆听中 · 深度整理 · 松手结束」 | 正在录，**松手**就结束 |
| 整理中 | 灰条自己流动，文案「整理中…」 | 音频已发出，等识别和整理，**别再按** |
| 已插入·绿 | 绿条满格，文案「已插入 79 字」 | 文字已经打进光标处，成了 |
| 已复制·橙 | 橙条，文案「已复制 · 点输入框后 Cmd+V」 | 当前没地方接字，文字在剪贴板里，点开输入框按 Cmd+V |
| 出错·红 | 红条，文案「没听清，再说一次」「没听到声音，检查麦克风」 | 出问题了，看具体文案 |

<p>
  <img src="docs/listening.png" width="200">
  <img src="docs/thinking.png" width="200">
  <img src="docs/done.png" width="200">
</p>

**为什么要有声纹而不是只放个提示音**：静音场景（开会、图书馆、深夜）听不见提示音，但一眼能看见条子在动，就知道自己说的话被收进去了。

---

## 它到底做了什么

五步，只有音频和文字会离开你的电脑：

```
右 Command 按下
   ↓
① 监听按键    Quartz 全局事件监听，只旁听这一个键的按下/松开，不抢占
   ↓
② 录音       麦克风 16kHz 单声道，全程在内存里，不落盘
   ↓
③ 语音识别    音频 base64 发给阿里云 qwen3-asr-flash，拿回原始文字
   ↓
④ 文本整理    原始文字发给 DeepSeek，按轻度/深度两套提示词改写
   ↓
⑤ 落字       写剪贴板 → 模拟 Cmd+V → 回头验证是否真的进去了
```

实测耗时：识别 0.3–1.0 秒，整理 0.5–1.1 秒，松手到出字端到端 **1.2–1.9 秒**。

**为什么这么快**：识别用流式 ASR 模型；整理用 `deepseek-chat` 而不是 `deepseek-flash` 那类推理模型——后者在这种短任务上要先"思考"再回答，实测慢 4 倍，还会因为推理吃光 token 预算返回空内容（这个 bug 我们踩过，`max_tokens` 也一并放宽到 4000）。

### 关于"字不会白说"

落字前它会判断当前能不能接字，分三条路：

1. **前台是桌面 / 访达** —— 显然没地方写字，直接进剪贴板，显示橙色，你点开任意输入框 Cmd+V
2. **焦点是标准文本框，粘完校验通过** —— 显示绿色，同时把你原来复制的内容还回剪贴板，不污染
3. **焦点读不到**（豆包、部分 Electron 应用不开放无障碍树）—— 照常粘贴，显示绿色，但**剪贴板不还原**，万一忘了点输入框，Cmd+V 还能捞回来

第 3 条是已知取舍：读不到光标就没法区分"有没有输入框"，只能乐观处理 + 剪贴板兜底，而不是每次都亮橙色吓你。

---

## 平台支持

### macOS ✅ 当前唯一支持的平台

这份工具是为 macOS 写的，在 macOS 14 / 15 上测试通过。它依赖四项 macOS 专有能力：Quartz 全局按键监听、AppKit 浮窗、AppleScript 模拟 Cmd+V、Accessibility 接口判断光标位置。

### Windows / Linux ⏳ 暂不支持

不是"把 Command 换成 Ctrl"就能跑——这四块壳在 Windows 上全都要重写，Linux 同理。目前把精力集中在把 macOS 版打磨到足够稳，跨平台等这一版形态稳定之后再考虑。

底层三件事是通用的：录音（sounddevice）、调识别接口、调整理接口。真要移植，需要替换的只有四块：全局热键、浮窗、模拟粘贴、焦点判断。

---

## 安装（macOS）

三种装法，挑一种：

| 装法 | 适合谁 | 怎么做 |
| --- | --- | --- |
| **双击装（推荐）** | 不想碰命令行 | 下载仓库后双击 `安装 TypePulse.command`，一路点完 |
| **让 AI 装** | 有 Claude Code / Cursor 之类的助手 | 把 [AGENT_PROMPT.md](AGENT_PROMPT.md) 里那段话整段复制给它 |
| **手动装** | 想搞清楚每一步在干什么 | 往下看 |

填 Key 也有向导：双击 `设置 API Key.command`，两个输入框粘进去就行，不用打开任何文件。

### 1. 拿代码

```bash
git clone https://github.com/siwei-new/typepulse.git
cd typepulse
```

### 2. 建立工作目录

程序固定从 `~/.voiceinput/` 读配置、写日志：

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

`pyobjc` 系列需要 Xcode Command Line Tools，没有就先跑 `xcode-select --install`。

### 4. 填 Key（见下一节）

### 5. 给权限

打开「系统设置 → 隐私与安全性」，给**运行它的终端 / python3** 放行三项：

| 权限 | 作用 |
| --- | --- |
| 辅助功能 | 监听按键 + 模拟 Cmd+V |
| 输入监控 | 捕获全局快捷键 |
| 麦克风 | 录音 |

改完要退出重开终端，权限才生效。

### 6. 启动

双击 `启动语音输入.command`，或：

```bash
cd ~/.voiceinput && ./venv/bin/python voice_input.py
```

**启动成功的标志**：日志里出现这一行——

```
服务启动：右Command 点一下=轻度，按住=深度，声纹浮窗已就绪
```

紧接着还应该有一行 `辅助功能授权=True`。如果看到的是「无法创建按键监听，请检查输入监控权限」，说明第 5 步的权限没给全，回上一步补齐，然后退出终端重开。

### 7. 第一次用，按这个顺序试

不用急着配置，先确认它能听见、能落字：

1. 随便打开一个能打字的地方 —— 备忘录、TextEdit、浏览器的搜索框都行，**先点一下输入框，让光标在里面闪**
2. 按住右 Command 说一句话，比如"今天天气不错"，松手
3. 看到浮窗白条跟着你的声音跳 → 松手后变灰条「整理中…」→ 变绿条「已插入 N 字」
4. 同时输入框里出现文字，结束

如果第 3 步变红，看那行红字写的是什么：`没听清，再说一次` 是识别失败，`没听到声音，检查麦克风` 是麦克风权限没给。

### 8. 打包成 App 并设成开机自启（强烈建议）

不设的话，电脑一重启工具就没了，每次都得手动开一次。

双击 `安装 TypePulse.command`，它会自动完成：装依赖 → 打包成 `~/Applications/TypePulse.app` → 登记开机自启 → 打开授权面板。

你只需要手动点两下（系统规定，脚本代替不了）：

1. 「辅助功能」列表里点左下角 ＋，把 **TypePulse** 拖进去，开关打开
2. 左侧切到「输入监控」，把同一个 TypePulse 再拖进去，开关打开
3. 「麦克风」不用手动加 —— 第一次说话时系统会自己弹窗

做完回终端按回车，脚本会重启一次服务并告诉成没成。

**为什么一定要打包成 App**：macOS 的键盘监听权限记在「真正在跑的那个可执行文件」上。如果直接用 `python voice_input.py` 跑，系统设置里会出现一条叫 `python` 的授权项，用户看到会以为半成品；而且这样还依赖你本机那份 python 环境，别人电脑上路径不一样就跑不起来。打包成 `.app` 之后，权限记在 `TypePulse` 上，有名字有图标，运行环境也是自带的。

---

## 配置大模型

只需要两个 API Key，都填在 `~/.voiceinput/config.json` 里。

### ① 阿里云百炼 · 语音识别（必需）

用来"把声音变成字"。

1. 打开 <https://bailian.console.aliyun.com/>
2. 右上角「API-KEY」→ 创建我的 API-KEY
3. 复制，填到 `aliyun_key`
4. 确认你的账号已开通百炼服务，且模型列表里有 `qwen3-asr-flash`

计费：按音频时长计费，正常聊天强度一个月几块钱。

### ② DeepSeek · 文本整理（必需）

用来"把字变顺"。

1. 打开 <https://platform.deepseek.com/api_keys>
2. 「API keys」→ 创建
3. 复制，填到 `deepseek_key`
4. 模型用 `deepseek-chat`，填在 `deepseek_model`

### 配置示例

```json
{
  "aliyun_key": "sk-xxxxxxxxxxxxxxxx",
  "deepseek_key": "sk-xxxxxxxxxxxxxxxx",
  "deepseek_model": "deepseek-chat",
  "hotkey_keycode": 54,
  "hotkey_name": "右 Command",
  "sound": true
}
```

### 想换模型？

代码里三处，都标了名字：

| 想改什么 | 改哪个函数 / 变量 | 怎么改 |
| --- | --- | --- |
| 换识别服务 | `asr()` | 换 URL、headers、请求体。要求：接受 base64 音频，返回纯文本 |
| 换整理模型 | `polish()` + `deepseek_model` | 接口是 OpenAI 兼容格式，换 base_url 即可接 Moonshot、智谱、本地 Ollama |
| 改整理风格 | `SYS_LIGHT` / `SYS_DEEP` | 两个提示词常量。想只转写不改写，把 `SYS_LIGHT` 简化成"只加标点" |

---

## 换快捷键

改 `config.json` 的 `hotkey_keycode`，**同时**改代码里的 `FLAGMAP`：

```python
KEYMAP  = {HOTKEY: "cmd"}                        # 会自动跟着 config 走
FLAGMAP = {54: Quartz.kCGEventFlagMaskCommand}   # 这个要手改
```

| 键 | keycode | FLAGMAP |
| --- | --- | --- |
| 右 Command | 54 | `kCGEventFlagMaskCommand` |
| 右 Option | 61 | `kCGEventFlagMaskAlternate` |
| 右 Control | 62 | `kCGEventFlagMaskControl` |
| 右 Shift | 60 | `kCGEventFlagMaskShift` |

别用左 Command，会和系统快捷键打架。微信把右 Option 占了当自己的语音键，所以默认避开它。

---

## 配置项

| 字段 | 默认 | 说明 |
| --- | --- | --- |
| `aliyun_key` | 无 | 阿里云百炼 Key，必填 |
| `deepseek_key` | 无 | DeepSeek Key，必填 |
| `deepseek_model` | `deepseek-chat` | 整理模型，别用推理型 |
| `hotkey_keycode` | `54` | 触发热键键码（54 = 右 Command） |
| `hotkey_name` | `右 Command` | 只用于日志和提示文案 |
| `sound` | `true` | 提示音开关。静音场景设 `false`，只看浮窗 |

双击 `提示音开关.command` 可以一键切换 `sound` 并自动重启。

---

## 开机自启

双击 `安装 TypePulse.command` 走一遍即可，详见上面「第 8 步」。

它做的事，手动版本是这样：

```bash
# 脚本已把 plist 写到 ~/Library/LaunchAgents/com.typepulse.agent.plist
launchctl bootout gui/$(id -u)/com.typepulse.agent 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.typepulse.agent.plist
```

**验证是否真的起来了**：

```bash
launchctl list | grep typepulse      # 第二列是退出码，0 或 - 表示正常
tail -5 ~/.voiceinput/voiceinput.log # 应该看到「服务启动」和「辅助功能授权=True」
```

想临时关掉自启：

```bash
launchctl bootout gui/$(id -u)/com.typepulse.agent
```

⚠️ 注意：launchd 的 keep-alive 策略是「只有异常退出才重启」。所以如果你手动 kill 它，它会在 10 秒内自己回来；想彻底停就用上面的 `bootout`。

---

## 常见问题

**按了没反应？**
看 `~/.voiceinput/voiceinput.log`。如果写着「无法创建按键监听，请检查输入监控权限」，去系统设置补权限再重启。

**重启电脑之后不能用了？**
说明还没装开机自启，跑一次 `安装 TypePulse.command`。装好之后它会跟着系统一起起来。

**文字在剪贴板里，没进输入框？**
焦点不在可编辑区域。点一下输入框，Cmd+V。

**提示「只听到语气词，再说一次」？**
识别结果去掉语气词后不足 2 个字，主动丢弃，避免往文档里插一堆"嗯嗯好的"。

**说长段落最后几个字丢了？**
录音有首尾静音裁剪。确实丢字就把 `process()` 里的增益和裁剪阈值调保守。

**在豆包里显示绿色但输入框没字？**
豆包不开放无障碍树，读不到光标。按 Cmd+V，文字一直在剪贴板里。

**说很快的一句话，被当成"深度整理"了？**
按住超过 0.5 秒就升级深度。想改这个阈值，调 `HOLD_DEEP`。

---

## 隐私

- 音频**不落盘**，只在内存里，base64 后直发阿里云，识别完即丢
- 识别出的文字会发给 DeepSeek 做整理
- 没有任何账号体系、埋点、统计
- Key 只存在本地 `config.json`（建议 `chmod 600`），不写日志、不进仓库

---

## 目录结构

```
.
├── voice_input.py              # 主程序，单文件
├── 安装 TypePulse.command       # 一键装：环境 + 打包成 App + 开机自启
├── 设置 API Key.command         # 图形化填两个 Key，不用开文件
├── 启动语音输入.command          # 手动重启服务
├── 提示音开关.command            # 一键开关提示音
├── config.example.json         # 配置模板
├── requirements.txt
├── AGENT_PROMPT.md             # 给 AI 助手的安装提示词
├── assets/                     # 应用图标
└── docs/                       # 演示动图与状态截图
```

---

## 已知限制

- 只支持 macOS，Windows 与 Linux 暂未支持
- 豆包等不开放无障碍树的应用，无法识别"忘了点输入框"，只能剪贴板兜底
- 不做流式边说边出字，是"说完出整段"——流式要长连接，稳定性会掉
- 单实例运行，第二次启动会被 `run.lock` 挡住
- 只对中文调过提示词，英文需要自己改 `SYS_LIGHT` / `SYS_DEEP`

---

MIT License
