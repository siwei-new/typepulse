<p align="center"><img src="assets/icon.png" width="100"></p>

<h1 align="center">TypePulse</h1>

<p align="center">按右 Command 说话，松手就是干净的文字，直接落进光标处。</p>

<p align="center">macOS · 后台常驻 · 开机自启 · 用自己的 API Key，按量付费</p>

---

![演示](docs/demo.gif)

## typepulse是什么

TypePulse 是给 Mac 用的语音输入工具。在微信、飞书、邮件、浏览器、Word 这类有输入框的地方，按住右 Command 说话，松开，整理好的文字就直接落在光标处。在桌面或者没有输入框的地方也能用，文字会自动进入剪贴板，想贴到哪里就贴到哪里。整个过程不用切换窗口，一般一两秒就能出字。和一般语音输入不同的是，它在落字前会先把话整理一遍，把口头语、反复改口、说错重来的部分删掉；轻点一下是轻度清理，只去掉语气词等废话；长按是深度整理，会重新组织成有条理的书面表达。使用前需要填自己的 API Key，按量付费，日常使用一个月几块钱。

## 两种用法

- **轻点一下** 右 Command → 嘀一声开始，说完**再点一下**右 Command结束 = **轻度**：只去口头语、补标点、改错别字，其余一个字不动。适合发消息、记笔记。
- **长按** 右 Command 说话 → **松手**结束 = **深度**：把口语整理成通顺的书面表达。适合写邮件、写文档。

## 安装（3 分钟，5 步）

### 1. 拿两个 API Key

| 用途 | 去哪拿 |
|---|---|
| 语音转文字 | [阿里云百炼](https://bailian.console.aliyun.com) →  创建 API Key |
| 文字润色 | [DeepSeek 开放平台](https://platform.deepseek.com/api_keys) → 创建 API Key |

都是 `sk-` 开头的一串字符，先粘到备忘录里。两边都有免费额度，日常用一个月几块钱。

### 2. 装 App

1. 打开 [Releases](https://github.com/siwei-new/typepulse/releases/latest)，下载 `TypePulse-v1.0.0.zip`
2. 解压，把 **TypePulse.app** 拖进「应用程序」
3. 双击打开

打不开、提示「无法验证开发者」：**系统设置 → 隐私与安全性**，往下拉到「安全性」，点 **仍要打开**。

提示「已损坏」：打开「终端」，粘这一行回车，再双击打开。

```bash
xattr -dr com.apple.quarantine /Applications/TypePulse.app
```

> Apple 芯片的 Mac 第一次打开会问要不要装 Rosetta，点「安装」。

### 3. 填两个 Key

App 启动后中间弹一个小窗，把两个 Key 分别粘进对应格子，点 **保存并开始**。Key 只存在你这台电脑上。

### 4. 开三项权限

App 会自己弹出权限窗口，三项从上到下逐个点 **去开启…**，开完回到窗口，那一行会变成绿色 **已授权 ✓**，全部变绿就完事。

| 权限 | 干什么用的 | 怎么开 |
|---|---|---|
| 辅助功能 | 读光标位置，知道字该落哪儿 | 点「去开启…」→ 在列表里打开 TypePulse 开关（可能要输一次指纹/密码） |
| 麦克风 | 录下你说的话 | 点「去开启…」→ 打开 TypePulse 开关；或第一次说话时点「允许」 |
| 自动化 | 模拟按 ⌘V，把文字粘进去 | 点「去开启…」→ 打开开关 |

窗口每秒自己刷新，不用重启 App。忘了怎么进：点菜单栏那个波形图标 → **权限设置…**


### 5. 试一句

打开备忘录，激活光标，按一下右 Command，说一句话，再按一下。

字出来了就成功了。以后开机自动在后台运行，程序坞里看不到它。

## 菜单栏那个波形图标

| 菜单项 | 作用 |
|---|---|
| 状态 | 已就绪 / 需要授权，一眼看出能不能用 |
| 权限 | 一行显示还差几项，点开就是权限窗口 |
| **权限设置…** | 逐项列权限，点按钮跳系统设置，开完自动变绿 |
| **设置模型 API…** | 改 Key、换整理模型、开关提示音 |
| 提示音 | 勾上是开 |
| 打开运行日志 | 出问题看这里，能定位到具体哪一步 |
| 打开数据文件夹 | 配置和日志都在这 |
| 退出 TypePulse | 临时关掉 |

## 屏幕上的提示

| 看到什么 | 意思 |
|---|---|
| 白色竖条跳动 · 聆听中 | 正在录音 |
| 灰色竖条流动 · 整理中 | 正在识别和整理，等一两秒 |
| 绿色 · 已插入 N 字 | 已经**确认**落进输入框 |
| 橙色 · 已复制 · 按 ⌘V 粘贴 | 光标不在输入框里（停在桌面、网页空白处），文字已进剪贴板，点进输入框按 ⌘V |
| 红色 | 没听清、没声音或出错了，再说一次 |

## 常见问题

**更新版本后插不进字了？**
换版本等于换了个 App，旧授权作废。点菜单栏 → 权限设置…，把变橙的那几项重新点开就行（辅助功能、麦克风各要重开一次）。

**按右 Command 没反应？**
看菜单栏权限行。还差几项就点开补齐，红色提示「需要授权」就是辅助功能没开。

**为什么有时绿有时橙？**
绿色 = 回读输入框确认字真的进去了；橙色 = 光标不在输入框，只复制不粘贴。豆包、Chrome 里正常也是绿色。

**说话没录进去？**
检查麦克风权限；另外半秒以内的录音会直接丢弃。

**支持 Windows 吗？**
暂时只做 macOS（Intel / Apple 芯片都行）。Windows 没有 Command 键，权限流程也完全不同，以后再说。

**会不会偷偷录音？**
不会。按下右 Command 才开始，松手即停，音频直接发阿里云识别，不落盘。Key 只在 `~/.voiceinput/config.json`（权限 600）。代码全开源。

## 一个月花多少钱

不收订阅费，只付两段 API 的用量钱。

| 环节 | 模型 | 单价 |
|---|---|---|
| 语音转文字 | 阿里云 `qwen3-asr-flash` | 0.00022 元/秒（约 0.013 元/分钟） |
| 文字整理 | DeepSeek `deepseek-chat` | 输入 2 元/百万 token，输出 8 元/百万 token |

| 使用强度 | 每天说 | 语音识别/月 | 文字整理/月 | 合计/月 |
|---|---|---|---|---|
| 轻度 | 10 次 × 15 秒（每天 3 分钟） | 约 1.0 元 | 约 0.3 元 | **约 1.3 元** |
| 中度 | 30 次 × 20 秒（每天 10 分钟） | 约 4.0 元 | 约 0.9 元 | **约 4.9 元** |
| 重度 | 60 次 × 60 秒（每天 1 小时） | 约 23.8 元 | 约 3.1 元 | **约 27 元** |

识别这一项按 0.00022 元/秒算，说满一小时就是 0.79 元，这是成本的大头。文字整理一次不到两分钱。一天说满一小时的人很少，多数在轻度和中度之间。

按最贵口径估算：DeepSeek 取高峰时段、未命中缓存的价格，阿里云按华北2（北京）同区价。价格取自 2026 年 12 月两家官网定价页。

### 和 Typeless 比

| | TypePulse | Typeless |
|---|---|---|
| 计费 | 按量，不说就不花钱 | 订阅，用不用都扣 |
| 日常用（每天 10 分钟） | 约 5 元/月 | Pro $12/月（年付折后）≈ 85 元/月 |
| 重度用（每天 1 小时） | 约 27 元/月 | 同上 |
| 字数上限 | 没有 | 免费版有周限额，Pro 无限 |

日常用便宜十几倍；一天说满一小时，也便宜三分之二。Typeless 价格取自官网 2026 年 11 月定价页（Free / Pro $12/月年付、$30/月月付 / Ultra $200），汇率按 1 美元 ≈ 7.1 元。

## 换快捷键

默认右 Command（键码 54）。编辑 `~/.voiceinput/config.json`：

```json
{
  "hotkey_keycode": 54,
  "hotkey_name": "右 Command",
  "deepseek_model": "deepseek-chat",
  "sound": true
}
```

其他可选：右 Shift = 60、右 Ctrl = 62。改完顺手改 `hotkey_name`（只影响日志）。`sound: false` 关提示音。

改完生效：

```bash
launchctl kickstart -k gui/$(id -u)/com.typepulse.agent
```

## 卸载

```bash
launchctl bootout gui/$(id -u)/com.typepulse.agent
rm -rf ~/Applications/TypePulse.app ~/.voiceinput
rm -f ~/Library/LaunchAgents/com.typepulse.agent.plist
```

再去「辅助功能」列表里把 TypePulse 移除。

## 它是怎么工作的

```
右 Command 按下
   ↓  录麦克风（16kHz 单声道）
   ↓  阿里云 qwen3-asr-flash → 原始文字
   ↓  DeepSeek deepseek-chat → 整理后的文字
   ↓  写剪贴板 + 模拟 ⌘V → 落进光标处
```

识别 0.3–1.0 秒，整理 0.5–1.1 秒，从松手到看见字一般 1.2–2 秒。

## 你的数据去哪了

- 录音只在内存里，不写成文件，松手就开始识别
- 语音发到阿里云转文字、文字发到 DeepSeek 做整理，这是仅有的两个对外连接，没有别的地方
- API Key 只存在你自己电脑上（`~/.voiceinput/config.json`，权限 600 只有本人能读），不上传、不在代码里
- 日志只记时长和字数，不记你说了什么
- 代码全开源，每一行都能查

## 从源码跑（开发者）

需要 Python 3.9+。

```bash
git clone https://github.com/siwei-new/typepulse.git
cd typepulse
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/python voice_input.py
```

想打包成 App 并开机自启，双击 `安装 TypePulse.command`。

想让 AI 编程助手帮你装，把 [`AGENT_PROMPT.md`](AGENT_PROMPT.md) 整个粘给它。

## 目录说明

| 路径 | 是什么 |
|---|---|
| `~/.voiceinput/voice_input.py` | 主程序 |
| `~/.voiceinput/config.json` | Key 和设置（权限 600） |
| `~/.voiceinput/voiceinput.log` | 运行日志 |
| `~/Applications/TypePulse.app` | 打包好的 App |
| `~/Library/LaunchAgents/com.typepulse.agent.plist` | 开机自启 |

## 已知限制

- 全屏游戏、部分远程桌面场景可能收不到按键。
- 只在 macOS 15 上实测过，macOS 13/14 理论可用但未验证。

## License

MIT
